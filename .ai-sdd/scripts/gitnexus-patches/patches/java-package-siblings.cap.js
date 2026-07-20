/**
 * GitNexus 本地补丁（策略：可调 package-siblings 上限）
 *
 * 版本:     1.0.0
 * 作者:     Canping Yan
 * 日期:     2026-07-10
 *
 * 作用:
 *   替换已安装包中的
 *     <gitnexus>/dist/core/ingestion/languages/java/package-siblings.js
 *   上游把「同包隐式可见性」注入的封顶写死为 500：超过 500 文件的包直接
 *   跳过（O(M²) 保护）。本补丁把该阈值改为可通过环境变量调节，默认仍 500，
 *   与上游行为完全一致。
 *
 * 变更:
 *   const MAX_PACKAGE_FILES = 500;   →   读取 GITNEXUS_JAVA_MAX_PACKAGE_FILES
 *   其余逻辑（分桶 / 注入 / typeBindings 镜像）与上游逐行一致，未改。
 *
 * 环境变量（可选）:
 *   GITNEXUS_JAVA_MAX_PACKAGE_FILES  同包隐式可见性生效的最大包文件数。
 *                                    默认 500（= 上游）。调小 → 更多大包被跳过、
 *                                    Resolving types 更快，代价是这些大包内
 *                                    「同包免 import」的调用/类型边解析不到。
 *                                    非正整数 / 非法值 → 回退默认并告警一次。
 *
 * 影响面（调小时）:
 *   - 只影响被跳过的大包内、彼此不写 import 的同包引用边；
 *   - 不删任何文件/符号，跨包 import 边、cap 以下的包全部不受影响。
 *   - 推荐 300~400：跳掉最贵的 O(M²) 大包，同时保住大多数业务包。
 * ---------------------------------------------------------------------------
 */
import { isClassLike } from '../../scope-resolution/scope/walkers.js';
import { getJavaParser } from './query.js';
import { parseSourceSafe, ParseTimeoutError } from '../../../tree-sitter/safe-parse.js';
import { logger } from '../../../logger.js';

/** Patch marker — apply 脚本 / status 用此识别是否已打补丁 */
export const GITNEXUS_JAVA_PKGSIB_CAP_PATCH_VERSION = '1.0.0';
export const GITNEXUS_JAVA_PKGSIB_CAP_PATCH_AUTHOR = 'Canping Yan';

/** 上游写死的默认封顶，保持一致 */
const DEFAULT_MAX_PACKAGE_FILES = 500;
let capWarned = false;

/**
 * 解析 GITNEXUS_JAVA_MAX_PACKAGE_FILES（正整数，单位=文件数）。
 * 未设置 / 非法 → 回退 500（与上游一致），非法时告警一次。
 */
function resolveMaxPackageFiles() {
    const raw = process.env.GITNEXUS_JAVA_MAX_PACKAGE_FILES;
    if (raw === undefined || raw === '') {
        return DEFAULT_MAX_PACKAGE_FILES;
    }
    const parsed = Number(raw);
    if (!Number.isFinite(parsed) || parsed <= 0 || !Number.isInteger(parsed)) {
        if (!capWarned) {
            capWarned = true;
            logger.warn(`  GITNEXUS_JAVA_MAX_PACKAGE_FILES must be a positive integer, got "${raw}" — using default ${DEFAULT_MAX_PACKAGE_FILES}`);
        }
        return DEFAULT_MAX_PACKAGE_FILES;
    }
    return parsed;
}

function extractPackageName(content, filePath, cachedTree) {
    let tree = cachedTree;
    if (tree === undefined) {
        try {
            tree = parseSourceSafe(getJavaParser(), content);
        }
        catch (err) {
            if (err instanceof ParseTimeoutError) {
                // Degrade to "no package" so a single pathological file doesn't abort
                // same-package sibling injection for the whole run.
                logger.warn({ file: filePath }, 'java package-siblings: parse timed out, treating as no package');
                return '';
            }
            throw err;
        }
    }
    for (const child of tree.rootNode.namedChildren) {
        if (child.type === 'package_declaration') {
            const scoped = child.namedChildren.find((c) => c.type === 'scoped_identifier' || c.type === 'identifier');
            return scoped?.text ?? '';
        }
    }
    return '';
}
export function populateJavaPackageSiblings(parsedFiles, indexes, ctx) {
    const buckets = new Map();
    for (const parsed of parsedFiles) {
        const content = ctx.fileContents.get(parsed.filePath);
        if (content === undefined)
            continue;
        const pkg = extractPackageName(content, parsed.filePath, ctx.treeCache?.get(parsed.filePath));
        let bucket = buckets.get(pkg);
        if (bucket === undefined) {
            bucket = { parsed: [], moduleScopes: [] };
            buckets.set(pkg, bucket);
        }
        bucket.parsed.push(parsed);
        const ms = parsed.scopes.find((s) => s.kind === 'Module');
        if (ms !== undefined) {
            bucket.moduleScopes.push({ filePath: parsed.filePath, scope: ms });
        }
    }
    const augmentations = indexes.bindingAugmentations;
    // GitNexus patch: 可调封顶（默认 500 = 上游）
    const MAX_PACKAGE_FILES = resolveMaxPackageFiles();
    for (const bucket of buckets.values()) {
        if (bucket.moduleScopes.length < 2)
            continue;
        if (bucket.moduleScopes.length > MAX_PACKAGE_FILES) {
            logger.warn(`[java-package-siblings] skipping package with ${bucket.moduleScopes.length} files (cap=${MAX_PACKAGE_FILES}); same-package implicit visibility disabled for this package`);
            continue;
        }
        const classDefs = [];
        for (const parsed of bucket.parsed) {
            const moduleScope = parsed.scopes.find((s) => s.kind === 'Module');
            const moduleScopeId = moduleScope?.id;
            for (const scope of parsed.scopes) {
                if (scope.kind !== 'Class')
                    continue;
                if (scope.parent !== moduleScopeId)
                    continue;
                for (const def of scope.ownedDefs) {
                    if (isClassLike(def.type)) {
                        classDefs.push({ def, filePath: parsed.filePath });
                        break;
                    }
                }
            }
        }
        for (const { filePath, scope } of bucket.moduleScopes) {
            let scopeAug = augmentations.get(scope.id);
            if (scopeAug === undefined) {
                scopeAug = new Map();
                augmentations.set(scope.id, scopeAug);
            }
            const candidates = classDefs.filter((d) => d.filePath !== filePath);
            const proximityCache = new Map();
            for (const c of candidates) {
                if (!proximityCache.has(c.filePath)) {
                    proximityCache.set(c.filePath, sharedSegmentCount(c.filePath, filePath));
                }
            }
            const sorted = candidates.sort((a, b) => (proximityCache.get(b.filePath) ?? 0) - (proximityCache.get(a.filePath) ?? 0));
            const injectedIds = new Set();
            for (const { def } of sorted) {
                if (injectedIds.has(def.nodeId))
                    continue;
                const qn = def.qualifiedName;
                if (qn === undefined)
                    continue;
                injectedIds.add(def.nodeId);
                const simpleName = qn.includes('.') ? qn.slice(qn.lastIndexOf('.') + 1) : qn;
                let list = scopeAug.get(simpleName);
                if (list === undefined) {
                    list = [];
                    scopeAug.set(simpleName, list);
                }
                list.push({ def, origin: 'namespace' });
            }
            const tb = scope.typeBindings;
            for (const sibling of bucket.moduleScopes) {
                if (sibling.filePath === filePath)
                    continue;
                for (const [name, ref] of sibling.scope.typeBindings) {
                    if (tb.has(name))
                        continue;
                    tb.set(name, ref);
                }
            }
            for (const sibParsed of bucket.parsed) {
                if (sibParsed.filePath === filePath)
                    continue;
                for (const sibScope of sibParsed.scopes) {
                    if (sibScope.kind !== 'Class')
                        continue;
                    for (const [name, ref] of sibScope.typeBindings) {
                        if (ref.source === 'self')
                            continue;
                        if (tb.has(name))
                            continue;
                        tb.set(name, ref);
                    }
                }
            }
        }
    }
}
function sharedSegmentCount(a, b) {
    const sa = a.replace(/\\/g, '/').split('/');
    const sb = b.replace(/\\/g, '/').split('/');
    let i = 0;
    while (i < sa.length && i < sb.length && sa[i] === sb[i])
        i++;
    return i;
}
