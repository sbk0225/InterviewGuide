/**
 * GitNexus Java import 解析补丁（策略 D：SuffixIndex）
 *
 * 版本:     1.0.1
 * 作者:     Canping Yan
 * 日期:     2026-07-10
 *
 * 作用:
 *   替换已安装包中的
 *     <gitnexus>/dist/core/ingestion/languages/java/import-target.js
 *   对外 API 与上游一致（resolveJavaImportTarget），但在每个
 *   allFilePaths Set 上只构建一次 SuffixIndex（对齐 C# #1881），
 *   避免每条 import 对全库做 O(files) 线性扫描。
 *
 * 算法:
 *   复用 GitNexus 自带的 buildSuffixIndex
 *   （dist/core/ingestion/import-resolvers/utils.js）
 *
 * 说明:
 *   - 索引在 analyze 进程内内存构建，不读取任何离线 JSON
 *   - 升级 / 重装 gitnexus 后需重新执行 apply 脚本
 *   - 仅加速 Java import 解析；不影响 parse / 其它 scope 子阶段
 */
import { buildSuffixIndex } from '../../import-resolvers/utils.js';

/** 补丁版本号（apply 脚本 / status 会读取） */
export const GITNEXUS_JAVA_SUFFIX_PATCH_VERSION = '1.0.1';
/** 补丁作者 */
export const GITNEXUS_JAVA_SUFFIX_PATCH_AUTHOR = 'Canping Yan';

/** @type {WeakMap<ReadonlySet<string>, { index: ReturnType<typeof buildSuffixIndex> }>} */
const workspaceFileIndexCache = new WeakMap();

/**
 * 按 allFilePaths 的 Set 身份缓存索引；同一次 scope-resolution 内
 * 所有 import 共享同一份 SuffixIndex。
 */
function getWorkspaceFileIndex(allFilePaths) {
  const cached = workspaceFileIndexCache.get(allFilePaths);
  if (cached) return cached;

  const all = [...allFilePaths];
  const javaAll = [];
  const javaNorm = [];
  for (let i = 0; i < all.length; i++) {
    const norm = String(all[i]).replace(/\\/g, '/');
    if (norm.endsWith('.java')) {
      javaNorm.push(norm);
      javaAll.push(all[i]);
    }
  }

  const built = { index: buildSuffixIndex(javaNorm, javaAll) };
  workspaceFileIndexCache.set(allFilePaths, built);
  return built;
}

/**
 * 用 SuffixIndex 解析包路径 → 仓库内 .java 文件。
 * 语义对齐上游线性扫描：精确/后缀文件命中 → 包目录子文件 → 逐段剥前缀。
 *
 * @param {ReturnType<typeof buildSuffixIndex>} index
 * @param {string} pathLike  点号已换成斜杠，且不含 .java
 * @returns {string | null}
 */
function resolveWithIndex(index, pathLike) {
  // 严格大小写敏感，与上游线性扫描完全一致（不做 getInsensitive 兜底，
  // 否则会把 java.sql.* → Sql.java 之类解析成上游没有的假阳性边）。
  // index.get(suffix) 天然合并了上游的「精确全路径」与「后缀匹配」两级。
  const fileKey = `${pathLike}.java`;
  const exact = index.get(fileKey);
  if (exact) return exact;

  // 上游对非通配 import 也会尝试「包目录下任一直接子 .java」
  const children = index.getFilesInDir(pathLike, '.java');
  if (children.length > 0) return children[0];

  const segments = pathLike.split('/').filter(Boolean);
  for (let skip = 1; skip < segments.length; skip++) {
    const tail = segments.slice(skip).join('/');
    if (!tail) continue;
    const tailFile = `${tail}.java`;
    const hit = index.get(tailFile);
    if (hit) return hit;
    const dirChildren = index.getFilesInDir(tail, '.java');
    if (dirChildren.length > 0) return dirChildren[0];
  }
  return null;
}

/**
 * 将 ParsedImport 解析为仓库内文件路径；无法解析（含 JDK）时返回 null。
 * 签名与上游保持一致。
 */
export function resolveJavaImportTarget(parsedImport, workspaceIndex) {
  const ctx = workspaceIndex;
  if (
    ctx === undefined ||
    typeof ctx.fromFile !== 'string' ||
    !(ctx.allFilePaths instanceof Set)
  ) {
    return null;
  }
  if (parsedImport.kind === 'dynamic-unresolved') return null;
  if (parsedImport.targetRaw === null || parsedImport.targetRaw === '') return null;

  let target = parsedImport.targetRaw;
  if (target.endsWith('.*')) {
    target = target.slice(0, -2);
  }

  const pathLike = target.replace(/\./g, '/');
  const { index } = getWorkspaceFileIndex(ctx.allFilePaths);
  return resolveWithIndex(index, pathLike);
}
