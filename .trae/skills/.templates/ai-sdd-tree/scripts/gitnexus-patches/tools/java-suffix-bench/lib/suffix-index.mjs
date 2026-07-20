/**
 * Port of GitNexus `buildSuffixIndex` / `SuffixIndex`.
 *
 * Source of truth:
 *   .research/gitnexus/gitnexus/src/core/ingestion/import-resolvers/utils.ts
 *
 * Keep this file algorithmically identical so results match upstream.
 */

/**
 * @typedef {object} SuffixIndex
 * @property {(suffix: string) => string | undefined} get
 * @property {(suffix: string) => string | undefined} getInsensitive
 * @property {(dirSuffix: string, extension: string) => string[]} getFilesInDir
 */

/**
 * Build a suffix index for O(1) endsWith lookups.
 * Maps every possible path suffix to its original file path.
 *
 * @param {string[]} normalizedFileList  paths with `/` separators
 * @param {string[]} allFileList         original paths (parallel array)
 * @returns {SuffixIndex}
 */
export function buildSuffixIndex(normalizedFileList, allFileList) {
  const exactMap = new Map();
  const lowerMap = new Map();
  const dirMap = new Map();

  for (let i = 0; i < normalizedFileList.length; i++) {
    const normalized = normalizedFileList[i];
    const original = allFileList[i];
    const parts = normalized.split('/');

    for (let j = parts.length - 1; j >= 0; j--) {
      const suffix = parts.slice(j).join('/');
      if (!exactMap.has(suffix)) {
        exactMap.set(suffix, original);
      }
      const lower = suffix.toLowerCase();
      if (!lowerMap.has(lower)) {
        lowerMap.set(lower, original);
      }
    }

    const lastSlash = normalized.lastIndexOf('/');
    if (lastSlash >= 0) {
      const dirParts = parts.slice(0, -1);
      const fileName = parts[parts.length - 1];
      const ext = fileName.substring(fileName.lastIndexOf('.'));

      for (let j = dirParts.length - 1; j >= 0; j--) {
        const dirSuffix = dirParts.slice(j).join('/');
        const key = `${dirSuffix}:${ext}`;
        let list = dirMap.get(key);
        if (!list) {
          list = [];
          dirMap.set(key, list);
        }
        list.push(original);
      }
    }
  }

  return {
    get: (suffix) => exactMap.get(suffix),
    getInsensitive: (suffix) => lowerMap.get(suffix.toLowerCase()),
    getFilesInDir: (dirSuffix, extension) => dirMap.get(`${dirSuffix}:${extension}`) || [],
  };
}

/**
 * Serialize in-memory maps for disk. Reconstruct with {@link loadSuffixIndex}.
 *
 * @param {string[]} normalizedFileList
 * @param {string[]} allFileList
 */
export function buildSuffixIndexSerializable(normalizedFileList, allFileList) {
  const exact = {};
  const lower = {};
  const dirs = {};

  for (let i = 0; i < normalizedFileList.length; i++) {
    const normalized = normalizedFileList[i];
    const original = allFileList[i];
    const parts = normalized.split('/');

    for (let j = parts.length - 1; j >= 0; j--) {
      const suffix = parts.slice(j).join('/');
      if (exact[suffix] === undefined) exact[suffix] = original;
      const low = suffix.toLowerCase();
      if (lower[low] === undefined) lower[low] = original;
    }

    if (normalized.includes('/')) {
      const dirParts = parts.slice(0, -1);
      const fileName = parts[parts.length - 1];
      const ext = fileName.substring(fileName.lastIndexOf('.'));
      for (let j = dirParts.length - 1; j >= 0; j--) {
        const dirSuffix = dirParts.slice(j).join('/');
        const key = `${dirSuffix}:${ext}`;
        if (!dirs[key]) dirs[key] = [];
        dirs[key].push(original);
      }
    }
  }

  return { exact, lower, dirs };
}

/**
 * @param {{ exact: Record<string,string>, lower: Record<string,string>, dirs: Record<string,string[]> }} data
 * @returns {SuffixIndex}
 */
export function loadSuffixIndex(data) {
  const exactMap = new Map(Object.entries(data.exact));
  const lowerMap = new Map(Object.entries(data.lower));
  const dirMap = new Map(Object.entries(data.dirs));
  return {
    get: (suffix) => exactMap.get(suffix),
    getInsensitive: (suffix) => lowerMap.get(suffix.toLowerCase()),
    getFilesInDir: (dirSuffix, extension) => dirMap.get(`${dirSuffix}:${extension}`) || [],
  };
}
