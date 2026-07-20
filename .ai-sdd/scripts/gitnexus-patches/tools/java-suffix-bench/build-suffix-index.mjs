#!/usr/bin/env node
/**
 * Build a Java path suffix index for a repository (策略 D).
 *
 * Uses the same algorithm as GitNexus `buildSuffixIndex`
 * (import-resolvers/utils.ts). Output can be reused for:
 *   - lookup / bench (this tool)
 *   - future patch of gitnexus Java import-target
 *
 * Usage:
 *   ./build-suffix-index.mjs build  [--repo <path>] [--out <file>] [--ext .java]
 *   ./build-suffix-index.mjs lookup [--index <file>] <fqcn-or-import>
 *   ./build-suffix-index.mjs bench  [--repo <path>] [--index <file>] [--sample N]
 *   ./build-suffix-index.mjs stats  [--index <file>]
 */

import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import {
  buildSuffixIndexSerializable,
  loadSuffixIndex,
} from './lib/suffix-index.mjs';
import {
  resolveJavaImportWithIndex,
  resolveJavaImportLinear,
} from './lib/java-resolve.mjs';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_REPO = path.resolve(__dirname, '../../personer-server');
const DEFAULT_OUT = path.resolve(__dirname, 'out/java-suffix-index.json');

const SKIP_DIR_NAMES = new Set([
  '.git',
  '.gitnexus',
  '.gitnexus-worktrees',
  'target',
  'out',
  'build',
  'node_modules',
  '.idea',
  '.claude',
]);

// ── CLI parsing ────────────────────────────────────────────────────────

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (next && !next.startsWith('--')) {
        args[key] = next;
        i++;
      } else {
        args[key] = true;
      }
    } else {
      args._.push(a);
    }
  }
  return args;
}

function usage(code = 0) {
  console.log(`Usage:
  build-suffix-index.mjs build  [--repo <path>] [--out <file>] [--ext .java]
  build-suffix-index.mjs lookup [--index <file>] <import-or-fqcn>
  build-suffix-index.mjs bench  [--repo <path>] [--index <file>] [--sample 200]
  build-suffix-index.mjs stats  [--index <file>]

Examples:
  ./build-suffix-index.mjs build --repo ../../personer-server
  ./build-suffix-index.mjs lookup com.asiainfo.boss.ams.common.bo.BOPaymentBean
  ./build-suffix-index.mjs bench --sample 300
`);
  process.exit(code);
}

// ── filesystem walk ────────────────────────────────────────────────────

/**
 * @param {string} root
 * @param {string} ext  e.g. ".java"
 * @returns {string[]} repo-relative POSIX paths
 */
function walkFiles(root, ext) {
  const out = [];
  const stack = [root];
  while (stack.length) {
    const dir = stack.pop();
    let entries;
    try {
      entries = fs.readdirSync(dir, { withFileTypes: true });
    } catch {
      continue;
    }
    for (const ent of entries) {
      if (ent.name.startsWith('.') && ent.name !== '.') {
        if (SKIP_DIR_NAMES.has(ent.name)) continue;
      }
      if (ent.isDirectory()) {
        if (SKIP_DIR_NAMES.has(ent.name)) continue;
        stack.push(path.join(dir, ent.name));
      } else if (ent.isFile() && ent.name.endsWith(ext)) {
        const abs = path.join(dir, ent.name);
        const rel = path.relative(root, abs).split(path.sep).join('/');
        out.push(rel);
      }
    }
  }
  out.sort();
  return out;
}

// ── commands ───────────────────────────────────────────────────────────

async function cmdBuild(args) {
  const repo = path.resolve(args.repo || DEFAULT_REPO);
  const outFile = path.resolve(args.out || DEFAULT_OUT);
  const ext = args.ext || '.java';

  if (!fs.existsSync(repo)) {
    console.error(`repo not found: ${repo}`);
    process.exit(1);
  }

  console.log(`Scanning ${repo} for *${ext} ...`);
  const t0 = performance.now();
  const files = walkFiles(repo, ext);
  const tScan = performance.now();
  console.log(`  files: ${files.length}  (scan ${(tScan - t0).toFixed(0)}ms)`);

  const normalized = files.map((f) => f.replace(/\\/g, '/'));
  const serial = buildSuffixIndexSerializable(normalized, files);
  const tBuild = performance.now();
  console.log(
    `  suffix keys: ${Object.keys(serial.exact).length}  ` +
      `dir keys: ${Object.keys(serial.dirs).length}  ` +
      `(build ${(tBuild - tScan).toFixed(0)}ms)`,
  );

  const payload = {
    version: 1,
    algorithm: 'gitnexus-buildSuffixIndex',
    source: 'gitnexus/src/core/ingestion/import-resolvers/utils.ts',
    createdAt: new Date().toISOString(),
    repo,
    extension: ext,
    fileCount: files.length,
    exactKeyCount: Object.keys(serial.exact).length,
    dirKeyCount: Object.keys(serial.dirs).length,
    files,
    index: serial,
  };

  await fsp.mkdir(path.dirname(outFile), { recursive: true });
  // Stream-friendly: write JSON; for 47k java this is typically tens of MB
  const json = JSON.stringify(payload);
  await fsp.writeFile(outFile, json, 'utf8');
  const tWrite = performance.now();
  const mb = (Buffer.byteLength(json) / 1024 / 1024).toFixed(2);
  console.log(`  wrote ${outFile}  (${mb} MB, write ${(tWrite - tBuild).toFixed(0)}ms)`);
  console.log(`  total ${(tWrite - t0).toFixed(0)}ms`);
}

async function loadIndexFile(indexPath) {
  const p = path.resolve(indexPath || DEFAULT_OUT);
  if (!fs.existsSync(p)) {
    console.error(`index not found: ${p}\nRun: ./build-suffix-index.mjs build`);
    process.exit(1);
  }
  const raw = JSON.parse(await fsp.readFile(p, 'utf8'));
  const index = loadSuffixIndex(raw.index);
  return { path: p, raw, index };
}

async function cmdLookup(args) {
  // after main() shifts, _[0] is the FQCN / import string
  const fqcn = args.target || args._[0];
  if (!fqcn) {
    console.error('missing import / FQCN argument');
    usage(1);
  }
  let cleaned = String(fqcn).trim();
  cleaned = cleaned.replace(/^import\s+/, '').replace(/;\s*$/, '');

  const { path: idxPath, raw, index } = await loadIndexFile(args.index);
  const hit = resolveJavaImportWithIndex(index, cleaned);
  console.log(`index:  ${idxPath}`);
  console.log(`repo:   ${raw.repo}`);
  console.log(`query:  ${cleaned}`);
  console.log(`result: ${hit ?? '(null — not in repo / JDK / unresolved)'}`);
}

async function cmdStats(args) {
  const { path: idxPath, raw } = await loadIndexFile(args.index);
  console.log(`index:     ${idxPath}`);
  console.log(`repo:      ${raw.repo}`);
  console.log(`created:   ${raw.createdAt}`);
  console.log(`files:     ${raw.fileCount}`);
  console.log(`exactKeys: ${raw.exactKeyCount}`);
  console.log(`dirKeys:   ${raw.dirKeyCount}`);
  console.log(`algorithm: ${raw.algorithm}`);
}

async function cmdBench(args) {
  const sampleN = Number(args.sample || 200);
  const { path: idxPath, raw, index } = await loadIndexFile(args.index);
  const repo = path.resolve(args.repo || raw.repo || DEFAULT_REPO);
  const files = raw.files;
  if (!files?.length) {
    console.error('index has no files[] — rebuild with current tool');
    process.exit(1);
  }

  // Collect real imports from a sample of source files
  const importRe = /^\s*import\s+([\w.]+(?:\.\*)?)\s*;/gm;
  const imports = [];
  const step = Math.max(1, Math.floor(files.length / Math.max(sampleN * 2, 1)));
  for (let i = 0; i < files.length && imports.length < sampleN; i += step) {
    const abs = path.join(repo, files[i]);
    let text;
    try {
      text = fs.readFileSync(abs, 'utf8');
    } catch {
      continue;
    }
    for (const m of text.matchAll(importRe)) {
      // skip obvious JDK
      if (m[1].startsWith('java.') || m[1].startsWith('javax.')) continue;
      imports.push(m[1]);
      if (imports.length >= sampleN) break;
    }
  }
  console.log(`index: ${idxPath}`);
  console.log(`bench imports: ${imports.length} (from ${repo})`);

  // Warm
  for (let i = 0; i < Math.min(20, imports.length); i++) {
    resolveJavaImportWithIndex(index, imports[i]);
  }

  const t0 = performance.now();
  let hits = 0;
  for (const imp of imports) {
    if (resolveJavaImportWithIndex(index, imp)) hits++;
  }
  const tIdx = performance.now();

  const t1 = performance.now();
  let hitsL = 0;
  for (const imp of imports) {
    if (resolveJavaImportLinear(files, imp)) hitsL++;
  }
  const tLin = performance.now();

  const idxMs = tIdx - t0;
  const linMs = tLin - t1;
  console.log(
    `suffix-index: ${idxMs.toFixed(1)}ms  (${(idxMs / imports.length).toFixed(3)}ms/import)  hits=${hits}`,
  );
  console.log(
    `linear-scan:  ${linMs.toFixed(1)}ms  (${(linMs / imports.length).toFixed(3)}ms/import)  hits=${hitsL}`,
  );
  if (linMs > 0) {
    console.log(`speedup:      ${(linMs / Math.max(idxMs, 0.001)).toFixed(0)}x`);
  }

  // Extrapolate to full-repo import volume (~13 imports/file average from prior research)
  const estImports = Math.round(files.length * 13.3);
  const estIdxH = ((idxMs / imports.length) * estImports) / 3_600_000;
  const estLinH = ((linMs / imports.length) * estImports) / 3_600_000;
  console.log(
    `extrapolate ~${estImports} imports: index≈${(estIdxH * 3600).toFixed(1)}s  linear≈${estLinH.toFixed(2)}h`,
  );
}

// ── main ───────────────────────────────────────────────────────────────

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const cmd = args._[0];
  if (!cmd || args.help || args.h) usage(cmd ? 0 : 1);

  // shift so subcommands see remaining positionals in _[0]...
  args._ = args._.slice(1);

  switch (cmd) {
    case 'build':
      await cmdBuild(args);
      break;
    case 'lookup':
      await cmdLookup(args);
      break;
    case 'bench':
      await cmdBench(args);
      break;
    case 'stats':
      await cmdStats(args);
      break;
    default:
      console.error(`unknown command: ${cmd}`);
      usage(1);
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
