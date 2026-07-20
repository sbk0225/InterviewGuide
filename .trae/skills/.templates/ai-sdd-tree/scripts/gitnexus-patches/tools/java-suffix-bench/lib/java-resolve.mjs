/**
 * Java import resolution using SuffixIndex — same semantics as
 * GitNexus `languages/java/import-target.ts`, but O(1) lookups instead of
 * scanning allFilePaths for every import.
 */

/**
 * @param {import('./suffix-index.mjs').SuffixIndex} index
 * @param {string} targetRaw  e.g. "com.asiainfo.boss.ams.common.bo.BOPaymentBean" or "...*"
 * @returns {string | null}
 */
export function resolveJavaImportWithIndex(index, targetRaw) {
  if (!targetRaw) return null;

  let target = targetRaw;
  const isWildcard = target.endsWith('.*');
  if (isWildcard) target = target.slice(0, -2);

  const pathLike = target.replace(/\./g, '/');

  // 1) Exact / suffix file match: com/example/User → …/com/example/User.java
  const fileKey = `${pathLike}.java`;
  const exact = index.get(fileKey) || index.getInsensitive(fileKey);
  if (exact) return exact;

  // 2) Wildcard / package dir: pick a direct child .java under that package path
  if (isWildcard) {
    const children = index.getFilesInDir(pathLike, '.java');
    if (children.length > 0) return children[0];
  } else {
    // Non-wildcard directory-child fallback (mirrors original import-target.ts)
    const children = index.getFilesInDir(pathLike, '.java');
    if (children.length > 0) return children[0];
  }

  // 3) Progressive prefix stripping (non-standard layouts)
  const segments = pathLike.split('/').filter(Boolean);
  for (let skip = 1; skip < segments.length; skip++) {
    const tail = segments.slice(skip).join('/');
    if (!tail) continue;
    const tailFile = `${tail}.java`;
    const hit = index.get(tailFile) || index.getInsensitive(tailFile);
    if (hit) return hit;
    const dirChildren = index.getFilesInDir(tail, '.java');
    if (dirChildren.length > 0) return dirChildren[0];
  }

  return null;
}

/**
 * Linear scan — original GitNexus Java algorithm (for bench / parity checks).
 * @param {Iterable<string>} allFilePaths
 * @param {string} targetRaw
 */
export function resolveJavaImportLinear(allFilePaths, targetRaw) {
  if (!targetRaw) return null;
  let target = targetRaw;
  if (target.endsWith('.*')) target = target.slice(0, -2);

  const pathLike = target.replace(/\./g, '/');
  const suffix = `/${pathLike}`;
  let exactFile = null;
  let suffixFile = null;
  let directoryChild = null;
  const dirPrefix = `${pathLike}/`;
  const suffixDirPrefix = `/${dirPrefix}`;

  for (const raw of allFilePaths) {
    const f = raw.replace(/\\/g, '/');
    if (!f.endsWith('.java')) continue;
    if (f === `${pathLike}.java`) {
      exactFile = raw;
      break;
    }
    if (suffixFile === null && f.endsWith(`${suffix}.java`)) {
      suffixFile = raw;
    }
    if (directoryChild === null) {
      const atRoot = f.startsWith(dirPrefix);
      const atNested = f.includes(suffixDirPrefix);
      if (atRoot || atNested) {
        const idx = atRoot ? 0 : f.indexOf(suffixDirPrefix) + 1;
        const after = f.slice(idx + dirPrefix.length);
        if (after.length > 0 && !after.includes('/')) {
          directoryChild = raw;
        }
      }
    }
  }

  if (exactFile !== null) return exactFile;
  if (suffixFile !== null) return suffixFile;
  if (directoryChild !== null) return directoryChild;

  const segments = pathLike.split('/').filter(Boolean);
  for (let skip = 1; skip < segments.length; skip++) {
    const tail = segments.slice(skip).join('/');
    if (tail === '') continue;
    const tailFile = `${tail}.java`;
    const tailSuffix = `/${tailFile}`;
    const tailDir = `${tail}/`;
    const tailSuffixDir = `/${tailDir}`;
    let tailDirectChild = null;
    for (const raw of allFilePaths) {
      const f = raw.replace(/\\/g, '/');
      if (!f.endsWith('.java')) continue;
      if (f === tailFile) return raw;
      if (f.endsWith(tailSuffix)) return raw;
      if (tailDirectChild === null) {
        const atRoot = f.startsWith(tailDir);
        const atNested = f.includes(tailSuffixDir);
        if (atRoot || atNested) {
          const idx = atRoot ? 0 : f.indexOf(tailSuffixDir) + 1;
          const after = f.slice(idx + tailDir.length);
          if (after.length > 0 && !after.includes('/')) tailDirectChild = raw;
        }
      }
    }
    if (tailDirectChild !== null) return tailDirectChild;
  }
  return null;
}
