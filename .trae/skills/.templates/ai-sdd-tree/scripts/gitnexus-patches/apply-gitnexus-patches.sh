#!/usr/bin/env bash
# =============================================================================
# GitNexus 性能补丁合集 · 统一安装脚本
#
# 版本:     1.0.0
# 作者:     Canping Yan
# 日期:     2026-07-10
#
# 一次性安装 / 恢复以下四处补丁（要么一起上，要么一起恢复）:
#   1) dist/core/ingestion/languages/java/import-target.js
#        → Java import 解析用 SuffixIndex（查表，替代全库线性扫描）
#   2) vendor/leiden/index.cjs
#        → Leiden 真正尊重 maxIterations（上游忽略该参数）
#   3) dist/core/ingestion/community-processor.js
#        → 社区检测过滤阈值 / 迭代 / resolution 可用环境变量调节
#   4) dist/core/ingestion/languages/java/package-siblings.js
#        → 同包隐式可见性封顶可用环境变量调节（默认 500 = 上游）
#
# 用法:
#   ./apply-gitnexus-patches.sh apply     # 四个补丁一起安装 / 升级
#   ./apply-gitnexus-patches.sh restore   # 四个补丁一起恢复上游原版
#   ./apply-gitnexus-patches.sh status    # 查看状态与环境变量
#
# 说明:
#   - 首次 apply 会把上游原文件备份为 <file>.gnpatch-orig
#   - npm update / 重装 gitnexus 后需重新 apply
#   - apply 采用「先全部校验、备份，再一次性写入」，中途失败不会半安装
# =============================================================================
set -euo pipefail

SCRIPT_VERSION="1.0.0"
SCRIPT_AUTHOR="Canping Yan"
BACKUP_SUFFIX=".gnpatch-orig"
# 本合集基于该 gitnexus minor 版本的文件布局/源码构建；
# 四个补丁均为整文件替换，装到其它版本可能破坏 analyze。
SUPPORTED_MINOR="1.6"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
JAVA_SRC="$SCRIPT_DIR/patches/java-import-target.suffix.js"
LEIDEN_SRC="$SCRIPT_DIR/patches/leiden-index.maxiter.cjs"
COMM_SRC="$SCRIPT_DIR/patches/community-processor.tunable.js"
PKGSIB_SRC="$SCRIPT_DIR/patches/java-package-siblings.cap.js"

# ── 补丁识别标记：仅用本合集唯一常量，避免误判上游文件 ──────────────
java_marker()   { grep -q 'GITNEXUS_JAVA_SUFFIX_PATCH_VERSION' "$1" 2>/dev/null; }
leiden_marker() { grep -q 'GITNEXUS_LEIDEN_MAXITER_PATCH_VERSION' "$1" 2>/dev/null; }
comm_marker()   { grep -q 'GITNEXUS_LEIDEN_TUNE_PATCH_VERSION' "$1" 2>/dev/null; }
pkgsib_marker() { grep -q 'GITNEXUS_JAVA_PKGSIB_CAP_PATCH_VERSION' "$1" 2>/dev/null; }

# 校验已安装 gitnexus 的 minor 版本是否受支持。
# 不匹配时拒绝 apply（可用 GNPATCH_ALLOW_VERSION_MISMATCH=1 强制）。
check_version() {
  local raw minor
  raw="$(gitnexus --version 2>/dev/null | head -1 | tr -dc '0-9.')"
  minor="$(printf '%s' "$raw" | cut -d. -f1-2)"
  if [[ -z "$minor" ]]; then
    echo "警告: 无法读取 gitnexus 版本，跳过版本校验。" >&2
    return 0
  fi
  if [[ "$minor" != "$SUPPORTED_MINOR" ]]; then
    echo "错误: 本补丁合集面向 gitnexus ${SUPPORTED_MINOR}.x，当前为 ${raw}。" >&2
    echo "      四个补丁均为整文件替换，装到其它版本可能破坏 analyze。" >&2
    if [[ "${GNPATCH_ALLOW_VERSION_MISMATCH:-}" == "1" ]]; then
      echo "      已设置 GNPATCH_ALLOW_VERSION_MISMATCH=1，强制继续。" >&2
      return 0
    fi
    echo "      如确认兼容，可 GNPATCH_ALLOW_VERSION_MISMATCH=1 ./apply-gitnexus-patches.sh apply" >&2
    exit 1
  fi
}

resolve_pkg_root() {
  local gn
  gn="$(command -v gitnexus || true)"
  if [[ -z "$gn" ]]; then
    echo "错误: PATH 上未找到 gitnexus，请先安装: npm install -g gitnexus" >&2
    exit 1
  fi
  if ! command -v node >/dev/null 2>&1; then
    echo "错误: 需要 node 才能定位 gitnexus 安装目录" >&2
    exit 1
  fi
  local real
  real="$(node -e "console.log(require('fs').realpathSync(process.argv[1]))" "$gn")"
  local pkg
  if ! pkg="$(node -e "
const path=require('path'); const fs=require('fs');
let p=process.argv[1];
while (p !== path.dirname(p)) {
  const pj=path.join(p,'package.json');
  if (fs.existsSync(pj)) {
    try {
      const j=JSON.parse(fs.readFileSync(pj,'utf8'));
      if (j.name==='gitnexus') { console.log(p); process.exit(0); }
    } catch (_) {}
  }
  p=path.dirname(p);
}
process.exit(1);
" "$real")"; then
    echo "错误: 无法从 $gn 解析到 name=gitnexus 的 package 根目录" >&2
    exit 1
  fi
  echo "$pkg"
}

# 判断某目标文件是否已被本合集任一补丁打过
any_marker() {
  local target="$1"
  java_marker "$target" || leiden_marker "$target" || comm_marker "$target" || pkgsib_marker "$target"
}

# 备份上游原版：优先复用旧脚本留下的合法上游备份（.orig-linear / .orig-upstream）
# 以便从旧版分离脚本平滑迁移；否则直接备份未打补丁的目标文件。
ensure_backup() {
  local target="$1"
  local backup="${target}${BACKUP_SUFFIX}"
  if [[ -f "$backup" ]]; then
    return 0
  fi
  local legacy
  for legacy in "${target}.orig-linear" "${target}.orig-upstream"; do
    if [[ -f "$legacy" ]] && ! any_marker "$legacy"; then
      cp "$legacy" "$backup"
      echo "  采用旧备份为上游原版 → $backup"
      return 0
    fi
  done
  if any_marker "$target"; then
    echo "警告: $target 已是补丁版且无干净上游备份；" >&2
    echo "      将直接覆盖，restore 可能无法回到真正上游。" >&2
    return 1
  fi
  cp "$target" "$backup"
  echo "  已备份上游原版 → $backup"
  return 0
}

cmd="${1:-status}"

case "$cmd" in
  apply)
    for f in "$JAVA_SRC" "$LEIDEN_SRC" "$COMM_SRC" "$PKGSIB_SRC"; do
      [[ -f "$f" ]] || { echo "错误: 找不到补丁源文件: $f" >&2; exit 1; }
    done
    check_version
    PKG="$(resolve_pkg_root)"
    JAVA_T="$PKG/dist/core/ingestion/languages/java/import-target.js"
    LEIDEN_T="$PKG/vendor/leiden/index.cjs"
    COMM_T="$PKG/dist/core/ingestion/community-processor.js"
    PKGSIB_T="$PKG/dist/core/ingestion/languages/java/package-siblings.js"

    # 阶段 1：全部存在且可写才继续（避免半安装）
    for t in "$JAVA_T" "$LEIDEN_T" "$COMM_T" "$PKGSIB_T"; do
      [[ -f "$t" ]] || { echo "错误: 目标文件不存在: $t" >&2; echo "      当前 gitnexus 布局可能与 1.6.x 不同。" >&2; exit 1; }
      [[ -w "$t" ]] || { echo "错误: 目标文件不可写: $t" >&2; exit 1; }
    done

    # 阶段 2：统一备份
    echo "备份上游原版:"
    ensure_backup "$JAVA_T" || true
    ensure_backup "$LEIDEN_T" || true
    ensure_backup "$COMM_T" || true
    ensure_backup "$PKGSIB_T" || true

    # 阶段 3：一次性写入
    cp "$JAVA_SRC" "$JAVA_T"
    cp "$LEIDEN_SRC" "$LEIDEN_T"
    cp "$COMM_SRC" "$COMM_T"
    cp "$PKGSIB_SRC" "$PKGSIB_T"

    echo
    echo "已安装 4 个补丁 (合集 v${SCRIPT_VERSION}, 作者 ${SCRIPT_AUTHOR}):"
    echo "  [Java import]     $JAVA_T"
    echo "  [Leiden iter]     $LEIDEN_T"
    echo "  [Community]       $COMM_T"
    echo "  [PkgSiblings cap] $PKGSIB_T"
    echo
    echo "校验:"
    java_marker "$JAVA_T"       && echo "  Java import     : OK" || echo "  Java import     : FAILED"
    leiden_marker "$LEIDEN_T"   && echo "  Leiden iter     : OK" || echo "  Leiden iter     : FAILED"
    comm_marker "$COMM_T"       && echo "  Community       : OK" || echo "  Community       : FAILED"
    pkgsib_marker "$PKGSIB_T"   && echo "  PkgSiblings cap : OK" || echo "  PkgSiblings cap : FAILED"
    echo
    echo "接下来（正在运行的 analyze 不会热加载，需重跑）:"
    echo "  cd <java-repo> && gitnexus analyze --force --index-only -v"
    ;;

  restore)
    PKG="$(resolve_pkg_root)"
    JAVA_T="$PKG/dist/core/ingestion/languages/java/import-target.js"
    LEIDEN_T="$PKG/vendor/leiden/index.cjs"
    COMM_T="$PKG/dist/core/ingestion/community-processor.js"
    PKGSIB_T="$PKG/dist/core/ingestion/languages/java/package-siblings.js"

    # 阶段 1：四个备份都在且都不是补丁版，才允许恢复（保证一起恢复）
    for t in "$JAVA_T" "$LEIDEN_T" "$COMM_T" "$PKGSIB_T"; do
      b="${t}${BACKUP_SUFFIX}"
      [[ -f "$b" ]] || { echo "错误: 缺少备份 $b，拒绝恢复（避免半恢复）。" >&2; exit 1; }
      if any_marker "$b"; then
        echo "错误: 备份 $b 本身是补丁版，拒绝恢复。" >&2; exit 1
      fi
    done

    # 阶段 2：一次性恢复
    cp "${JAVA_T}${BACKUP_SUFFIX}" "$JAVA_T"
    cp "${LEIDEN_T}${BACKUP_SUFFIX}" "$LEIDEN_T"
    cp "${COMM_T}${BACKUP_SUFFIX}" "$COMM_T"
    cp "${PKGSIB_T}${BACKUP_SUFFIX}" "$PKGSIB_T"
    echo "已恢复上游原版:"
    echo "  $JAVA_T"
    echo "  $LEIDEN_T"
    echo "  $COMM_T"
    echo "  $PKGSIB_T"
    ;;

  status)
    echo "合集版本:  ${SCRIPT_VERSION}  (作者: ${SCRIPT_AUTHOR})  面向 gitnexus ${SUPPORTED_MINOR}.x"
    if ! PKG="$(resolve_pkg_root)"; then exit 1; fi
    JAVA_T="$PKG/dist/core/ingestion/languages/java/import-target.js"
    LEIDEN_T="$PKG/vendor/leiden/index.cjs"
    COMM_T="$PKG/dist/core/ingestion/community-processor.js"
    PKGSIB_T="$PKG/dist/core/ingestion/languages/java/package-siblings.js"
    echo "安装状态:"
    java_marker "$JAVA_T"       && echo "  [Java import]     已打补丁" || echo "  [Java import]     原版"
    leiden_marker "$LEIDEN_T"   && echo "  [Leiden iter]     已打补丁" || echo "  [Leiden iter]     原版"
    comm_marker "$COMM_T"       && echo "  [Community]       已打补丁" || echo "  [Community]       原版"
    pkgsib_marker "$PKGSIB_T"   && echo "  [PkgSiblings cap] 已打补丁" || echo "  [PkgSiblings cap] 原版"
    echo "备份:"
    for t in "$JAVA_T" "$LEIDEN_T" "$COMM_T" "$PKGSIB_T"; do
      [[ -f "${t}${BACKUP_SUFFIX}" ]] && echo "  有: ${t}${BACKUP_SUFFIX}" || echo "  无: ${t}${BACKUP_SUFFIX}"
    done
    if command -v gitnexus >/dev/null 2>&1; then
      echo -n "gitnexus:  "; gitnexus --version 2>/dev/null || echo "(无法读取版本)"
    fi
    echo
    echo "调优环境变量（未设置则用括号内默认）:"
    echo "  [社区检测]"
    echo "  GITNEXUS_LEIDEN_MIN_CONFIDENCE  (0.5)   大图: 边最低置信度, 0~1"
    echo "  GITNEXUS_LEIDEN_MIN_DEGREE      (2)     大图: 节点最低度数, 整数"
    echo "  GITNEXUS_LEIDEN_EDGE_TYPES      (CALLS,EXTENDS,IMPLEMENTS)  参与聚类的边"
    echo "  GITNEXUS_LEIDEN_MAX_ITERATIONS  (大图3/小图0)  Leiden 外层迭代上限, 0=不限"
    echo "  GITNEXUS_LEIDEN_RESOLUTION      (大图2/小图1)  分辨率"
    echo "  GITNEXUS_LEIDEN_LARGE_SYMBOLS   (10000)  超过此符号数启用大图过滤"
    echo "  [Java 同包可见性]"
    echo "  GITNEXUS_JAVA_MAX_PACKAGE_FILES (500)   同包隐式可见性生效的最大包文件数; 调小(300~400)提速"
    echo "  当前值:"
    for v in GITNEXUS_LEIDEN_MIN_CONFIDENCE GITNEXUS_LEIDEN_MIN_DEGREE GITNEXUS_LEIDEN_EDGE_TYPES GITNEXUS_LEIDEN_MAX_ITERATIONS GITNEXUS_LEIDEN_RESOLUTION GITNEXUS_LEIDEN_LARGE_SYMBOLS GITNEXUS_JAVA_MAX_PACKAGE_FILES; do
      [[ -n "${!v:-}" ]] && echo "    $v=${!v}" || echo "    $v=(unset)"
    done
    ;;

  *)
    echo "用法: $0 {apply|restore|status}"
    echo "  apply    四个补丁一起安装/升级 (v${SCRIPT_VERSION})"
    echo "  restore  四个补丁一起恢复上游"
    echo "  status   查看补丁与环境变量状态"
    exit 1
    ;;
esac
