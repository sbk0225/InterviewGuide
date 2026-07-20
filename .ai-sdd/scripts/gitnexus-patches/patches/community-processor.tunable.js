/**
 * Community Detection Processor
 *
 * Uses the Leiden algorithm (via graphology-communities-leiden) to detect
 * communities/clusters in the code graph based on CALLS relationships.
 *
 * Communities represent groups of code that work together frequently,
 * helping agents navigate the codebase by functional area rather than file structure.
 *
 * ---------------------------------------------------------------------------
 * GitNexus 本地补丁（策略：可调过滤阈值 + 真正生效的 maxIterations）
 *
 * 版本:     1.0.0
 * 作者:     Canping Yan
 * 日期:     2026-07-10
 *
 * 变更:
 *   1. 大图投影过滤阈值可通过环境变量调节（默认与上游一致）
 *   2. Leiden maxIterations 可通过环境变量覆盖（需配合 leiden maxiter 补丁）
 *   3. 进度日志打印实际使用的过滤参数与投影规模
 *
 * 环境变量（均可选；未设置时保持上游默认）:
 *   GITNEXUS_LEIDEN_LARGE_SYMBOLS   进入大图模式的符号数阈值，默认 10000
 *   GITNEXUS_LEIDEN_MIN_CONFIDENCE  大图模式下边最低置信度，默认 0.5
 *   GITNEXUS_LEIDEN_MIN_DEGREE      大图模式下节点最低度数，默认 2
 *   GITNEXUS_LEIDEN_EDGE_TYPES      参与聚类的边类型，逗号分隔，
 *                                   默认 CALLS,EXTENDS,IMPLEMENTS
 *                                   （可设为 CALLS 进一步缩小图）
 *   GITNEXUS_LEIDEN_MAX_ITERATIONS  传给 leiden.detailed 的 maxIterations；
 *                                   默认：大图 3 / 小图 0（与上游一致）
 *   GITNEXUS_LEIDEN_RESOLUTION      Leiden resolution；默认：大图 2 / 小图 1
 *
 * 说明:
 *   - 不做 Worker 超时；上游 Promise.race 60s 超时逻辑保留（同步 Leiden 下仍可能无效）
 *   - 需同时 apply leiden-index.maxiter.cjs，否则 maxIterations 仍是死参数
 * ---------------------------------------------------------------------------
 */
// NOTE: The Leiden algorithm source is vendored from graphology's repo
// (src/communities-leiden) because it was never published to npm.
// We use createRequire to load the CommonJS vendored files in ESM context.
import Graph from 'graphology';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
// Navigate to package root (works from both src/ and dist/)
const leidenPath = resolve(__dirname, '..', '..', '..', 'vendor', 'leiden', 'index.cjs');
const _require = createRequire(import.meta.url);
const leiden = _require(leidenPath);

/** 补丁版本号（apply 脚本 / status 会读取） */
export const GITNEXUS_LEIDEN_TUNE_PATCH_VERSION = '1.0.0';
/** 补丁作者 */
export const GITNEXUS_LEIDEN_TUNE_PATCH_AUTHOR = 'Canping Yan';

/**
 * Deterministic PRNG (mulberry32) seed for the vendored Leiden algorithm.
 * Vendored Leiden defaults `rng: Math.random`, which makes community
 * assignment non-deterministic across runs. Passing a seeded RNG gives us
 * reproducible community/modularity output, which is required for the
 * incremental-indexing equivalence test (incremental ≡ full rebuild).
 */
const LEIDEN_SEED = 0xc0de;
function createSeededRng(seed) {
    let s = seed >>> 0;
    return () => {
        s = (s + 0x6d2b79f5) >>> 0;
        let t = Math.imul(s ^ (s >>> 15), 1 | s);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}

/**
 * 读取数值型环境变量；非法 / 空 → 返回 fallback。
 * @param {string} name
 * @param {number} fallback
 * @param {{ min?: number, max?: number, int?: boolean }} [opts]
 */
function envNumber(name, fallback, opts = {}) {
    const raw = process.env[name];
    if (raw === undefined || raw === '') return fallback;
    const n = opts.int ? Number.parseInt(raw, 10) : Number.parseFloat(raw);
    if (!Number.isFinite(n)) return fallback;
    if (opts.min !== undefined && n < opts.min) return opts.min;
    if (opts.max !== undefined && n > opts.max) return opts.max;
    return n;
}

/**
 * 解析本次 analyze 使用的 Leiden / 过滤参数。
 * 默认值对齐上游 community-processor（未打补丁时的行为）。
 */
export function resolveLeidenTuneOptions() {
    const largeSymbolThreshold = envNumber('GITNEXUS_LEIDEN_LARGE_SYMBOLS', 10_000, {
        min: 1,
        int: true,
    });
    const minConfidence = envNumber('GITNEXUS_LEIDEN_MIN_CONFIDENCE', 0.5, {
        min: 0,
        max: 1,
    });
    const minDegree = envNumber('GITNEXUS_LEIDEN_MIN_DEGREE', 2, {
        min: 1,
        int: true,
    });
    const edgeTypesRaw = process.env.GITNEXUS_LEIDEN_EDGE_TYPES;
    // rel.type 在图中恒为大写（CALLS/EXTENDS/IMPLEMENTS），这里统一 toUpperCase，
    // 避免用户传 "calls" 之类小写导致投影空图、社区全丢。
    const edgeTypes = (edgeTypesRaw && edgeTypesRaw.trim()
        ? edgeTypesRaw.split(',')
        : ['CALLS', 'EXTENDS', 'IMPLEMENTS']
    )
        .map((s) => s.trim().toUpperCase())
        .filter(Boolean);
    const maxIterationsEnv = process.env.GITNEXUS_LEIDEN_MAX_ITERATIONS;
    const resolutionEnv = process.env.GITNEXUS_LEIDEN_RESOLUTION;
    return {
        largeSymbolThreshold,
        minConfidence,
        minDegree,
        edgeTypes: edgeTypes.length > 0 ? edgeTypes : ['CALLS', 'EXTENDS', 'IMPLEMENTS'],
        // null = 沿用上游「大图 3 / 小图 0」
        maxIterationsOverride:
            maxIterationsEnv !== undefined && maxIterationsEnv !== ''
                ? envNumber('GITNEXUS_LEIDEN_MAX_ITERATIONS', 3, { min: 0, int: true })
                : null,
        resolutionOverride:
            resolutionEnv !== undefined && resolutionEnv !== ''
                ? envNumber('GITNEXUS_LEIDEN_RESOLUTION', 2.0, { min: 0.01 })
                : null,
    };
}

// ============================================================================
// COMMUNITY COLORS (for visualization)
// ============================================================================
export const COMMUNITY_COLORS = [
    '#ef4444', // red
    '#f97316', // orange
    '#eab308', // yellow
    '#22c55e', // green
    '#06b6d4', // cyan
    '#3b82f6', // blue
    '#8b5cf6', // violet
    '#d946ef', // fuchsia
    '#ec4899', // pink
    '#f43f5e', // rose
    '#14b8a6', // teal
    '#84cc16', // lime
];
export const getCommunityColor = (communityIndex) => {
    return COMMUNITY_COLORS[communityIndex % COMMUNITY_COLORS.length];
};
// ============================================================================
// MAIN PROCESSOR
// ============================================================================
/**
 * Detect communities in the knowledge graph using Leiden algorithm
 *
 * This runs AFTER all relationships (CALLS, IMPORTS, etc.) have been built.
 * It uses primarily CALLS edges to cluster code that works together.
 */
export const processCommunities = async (knowledgeGraph, onProgress) => {
    const tune = resolveLeidenTuneOptions();
    onProgress?.('Building graph for community detection...', 0);
    // Pre-check total symbol count to determine large-graph mode before building
    let symbolCount = 0;
    knowledgeGraph.forEachNode((node) => {
        if (node.label === 'Function' ||
            node.label === 'Class' ||
            node.label === 'Method' ||
            node.label === 'Interface') {
            symbolCount++;
        }
    });
    const isLarge = symbolCount > tune.largeSymbolThreshold;
    const graph = buildGraphologyGraph(knowledgeGraph, isLarge, tune);
    if (graph.order === 0) {
        return {
            communities: [],
            memberships: [],
            stats: { totalCommunities: 0, modularity: 0, nodesProcessed: 0 },
        };
    }
    const nodeCount = graph.order;
    const edgeCount = graph.size;
    const maxIterations =
        tune.maxIterationsOverride !== null
            ? tune.maxIterationsOverride
            : isLarge
              ? 3
              : 0;
    const resolution =
        tune.resolutionOverride !== null
            ? tune.resolutionOverride
            : isLarge
              ? 2.0
              : 1.0;
    const filterHint = isLarge
        ? ` (filtered from ${symbolCount} symbols; minConf=${tune.minConfidence}, minDeg=${tune.minDegree}, edges=${tune.edgeTypes.join('|')}, maxIter=${maxIterations})`
        : ` (maxIter=${maxIterations})`;
    onProgress?.(
        `Running Leiden on ${nodeCount} nodes, ${edgeCount} edges${filterHint}...`,
        30,
    );
    // Large graphs: higher resolution + capped iterations (matching Python leidenalg default of 2).
    // The first 2 iterations capture ~95%+ of modularity; additional iterations have diminishing returns.
    // Timeout: abort after 60s for pathological graph structures.
    // NOTE: leiden.detailed is synchronous; this Promise.race timeout is ineffective while it runs.
    // This patch intentionally does NOT add Worker-based timeout.
    // 卫生改进（非行为变更）：给超时定时器 .unref()，避免上游未 clearTimeout 造成
    // Leiden 同步返回后仍有一个 60s 定时器挂住事件循环（原版会让进程空等到定时器到点）。
    const LEIDEN_TIMEOUT_MS = 60_000;
    let details;
    let leidenTimer;
    try {
        details = await Promise.race([
            Promise.resolve(leiden.detailed(graph, {
                resolution,
                maxIterations,
                rng: createSeededRng(LEIDEN_SEED),
            })),
            new Promise((_, reject) => {
                leidenTimer = setTimeout(() => reject(new Error('Leiden timeout')), LEIDEN_TIMEOUT_MS);
                if (typeof leidenTimer.unref === 'function') leidenTimer.unref();
            }),
        ]);
    }
    catch (e) {
        if (e.message === 'Leiden timeout') {
            onProgress?.('Community detection timed out, using fallback...', 60);
            // Fallback: assign all nodes to community 0
            const communities = {};
            graph.forEachNode((node) => {
                communities[node] = 0;
            });
            details = { communities, count: 1, modularity: 0 };
        }
        else {
            throw e;
        }
    }
    finally {
        if (leidenTimer !== undefined) clearTimeout(leidenTimer);
    }
    onProgress?.(`Found ${details.count} communities...`, 60);
    // Step 3: Create community nodes with heuristic labels
    const communityNodes = createCommunityNodes(details.communities, details.count, graph, knowledgeGraph);
    onProgress?.('Creating membership edges...', 80);
    // Step 4: Create membership mappings
    const memberships = [];
    Object.entries(details.communities).forEach(([nodeId, communityNum]) => {
        memberships.push({
            nodeId,
            communityId: `comm_${communityNum}`,
        });
    });
    onProgress?.('Community detection complete!', 100);
    return {
        communities: communityNodes,
        memberships,
        stats: {
            totalCommunities: details.count,
            modularity: details.modularity,
            nodesProcessed: graph.order,
        },
    };
};
// ============================================================================
// HELPER: Build graphology graph from knowledge graph
// ============================================================================
/**
 * Build a graphology graph containing only symbol nodes and clustering edges.
 * For large graphs, filter out low-confidence edges and low-degree nodes
 * that add noise and massively increase Leiden runtime.
 *
 * @param {import('../graph/types.js').KnowledgeGraph} knowledgeGraph
 * @param {boolean} isLarge
 * @param {ReturnType<typeof resolveLeidenTuneOptions>} tune
 */
const buildGraphologyGraph = (knowledgeGraph, isLarge, tune) => {
    const GraphCtor = Graph;
    const graph = new GraphCtor({ type: 'undirected', allowSelfLoops: false });
    const symbolTypes = new Set(['Function', 'Class', 'Method', 'Interface']);
    const clusteringRelTypes = new Set(tune.edgeTypes);
    const minConfidence = tune.minConfidence;
    const minDegree = tune.minDegree;
    const connectedNodes = new Set();
    const nodeDegree = new Map();
    knowledgeGraph.forEachRelationship((rel) => {
        if (!clusteringRelTypes.has(rel.type) || rel.sourceId === rel.targetId)
            return;
        if (isLarge && rel.confidence < minConfidence)
            return;
        connectedNodes.add(rel.sourceId);
        connectedNodes.add(rel.targetId);
        nodeDegree.set(rel.sourceId, (nodeDegree.get(rel.sourceId) || 0) + 1);
        nodeDegree.set(rel.targetId, (nodeDegree.get(rel.targetId) || 0) + 1);
    });
    knowledgeGraph.forEachNode((node) => {
        if (!symbolTypes.has(node.label) || !connectedNodes.has(node.id))
            return;
        // For large graphs, skip low-degree nodes — they just become singletons or
        // get absorbed into their single neighbor's community, but cost iteration time.
        if (isLarge && (nodeDegree.get(node.id) || 0) < minDegree)
            return;
        graph.addNode(node.id, {
            name: node.properties.name,
            filePath: node.properties.filePath,
            type: node.label,
        });
    });
    knowledgeGraph.forEachRelationship((rel) => {
        if (!clusteringRelTypes.has(rel.type))
            return;
        if (isLarge && rel.confidence < minConfidence)
            return;
        if (graph.hasNode(rel.sourceId) &&
            graph.hasNode(rel.targetId) &&
            rel.sourceId !== rel.targetId) {
            if (!graph.hasEdge(rel.sourceId, rel.targetId)) {
                graph.addEdge(rel.sourceId, rel.targetId);
            }
        }
    });
    return graph;
};
// ============================================================================
// HELPER: Create community nodes with heuristic labels
// ============================================================================
/**
 * Create Community nodes with auto-generated labels based on member file paths
 */
const createCommunityNodes = (communities, communityCount, graph, knowledgeGraph) => {
    // Group node IDs by community
    const communityMembers = new Map();
    Object.entries(communities).forEach(([nodeId, commNum]) => {
        if (!communityMembers.has(commNum)) {
            communityMembers.set(commNum, []);
        }
        communityMembers.get(commNum).push(nodeId);
    });
    // Build node lookup for file paths
    const nodePathMap = new Map();
    for (const node of knowledgeGraph.iterNodes()) {
        if (node.properties.filePath) {
            nodePathMap.set(node.id, node.properties.filePath);
        }
    }
    // Create community nodes - SKIP SINGLETONS (isolated nodes)
    const communityNodes = [];
    communityMembers.forEach((memberIds, commNum) => {
        // Skip singleton communities - they're just isolated nodes
        if (memberIds.length < 2)
            return;
        const heuristicLabel = generateHeuristicLabel(memberIds, nodePathMap, graph, commNum);
        communityNodes.push({
            id: `comm_${commNum}`,
            label: heuristicLabel,
            heuristicLabel,
            cohesion: calculateCohesion(memberIds, graph),
            symbolCount: memberIds.length,
        });
    });
    // Sort by size descending
    communityNodes.sort((a, b) => b.symbolCount - a.symbolCount);
    return communityNodes;
};
// ============================================================================
// HELPER: Generate heuristic label from folder patterns
// ============================================================================
/**
 * Generate a human-readable label from the most common folder name in the community
 */
const generateHeuristicLabel = (memberIds, nodePathMap, graph, commNum) => {
    // Collect folder names from file paths
    const folderCounts = new Map();
    memberIds.forEach((nodeId) => {
        const filePath = nodePathMap.get(nodeId) || '';
        const parts = filePath.split('/').filter(Boolean);
        // Get the most specific folder (parent directory)
        if (parts.length >= 2) {
            const folder = parts[parts.length - 2];
            // Skip generic folder names
            if (!['src', 'lib', 'core', 'utils', 'common', 'shared', 'helpers'].includes(folder.toLowerCase())) {
                folderCounts.set(folder, (folderCounts.get(folder) || 0) + 1);
            }
        }
    });
    // Find most common folder
    let maxCount = 0;
    let bestFolder = '';
    folderCounts.forEach((count, folder) => {
        if (count > maxCount) {
            maxCount = count;
            bestFolder = folder;
        }
    });
    if (bestFolder) {
        // Capitalize first letter
        return bestFolder.charAt(0).toUpperCase() + bestFolder.slice(1);
    }
    // Fallback: use function names to detect patterns
    const names = [];
    memberIds.forEach((nodeId) => {
        const name = graph.getNodeAttribute(nodeId, 'name');
        if (name)
            names.push(name);
    });
    // Look for common prefixes
    if (names.length > 2) {
        const commonPrefix = findCommonPrefix(names);
        if (commonPrefix.length > 2) {
            return commonPrefix.charAt(0).toUpperCase() + commonPrefix.slice(1);
        }
    }
    // Last resort: generic name with community ID for uniqueness
    return `Cluster_${commNum}`;
};
/**
 * Find common prefix among strings
 */
const findCommonPrefix = (strings) => {
    if (strings.length === 0)
        return '';
    const sorted = strings.slice().sort();
    const first = sorted[0];
    const last = sorted[sorted.length - 1];
    let i = 0;
    while (i < first.length && first[i] === last[i]) {
        i++;
    }
    return first.substring(0, i);
};
// ============================================================================
// HELPER: Calculate community cohesion
// ============================================================================
/**
 * Estimate cohesion score (0-1) based on internal edge density.
 * Uses sampling for large communities to avoid O(N^2) cost.
 */
const calculateCohesion = (memberIds, graph) => {
    if (memberIds.length <= 1)
        return 1.0;
    const memberSet = new Set(memberIds);
    // Sample up to 50 members for large communities
    const SAMPLE_SIZE = 50;
    const sample = memberIds.length <= SAMPLE_SIZE ? memberIds : memberIds.slice(0, SAMPLE_SIZE);
    let internalEdges = 0;
    let totalEdges = 0;
    for (const nodeId of sample) {
        if (!graph.hasNode(nodeId))
            continue;
        graph.forEachNeighbor(nodeId, (neighbor) => {
            totalEdges++;
            if (memberSet.has(neighbor)) {
                internalEdges++;
            }
        });
    }
    // Cohesion = fraction of edges that stay internal
    if (totalEdges === 0)
        return 1.0;
    return Math.min(1.0, internalEdges / totalEdges);
};
