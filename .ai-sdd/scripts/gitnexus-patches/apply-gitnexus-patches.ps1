#Requires -Version 5.1
<#
=============================================================================
 GitNexus 性能补丁合集 · Windows 安装脚本 (PowerShell)

 版本:     1.0.0
 作者:     Canping Yan
 日期:     2026-07-10

 与 apply-gitnexus-patches.sh 行为一致，用于 Windows（PowerShell 5.1 / 7+）。
 一次性安装 / 恢复以下四处补丁（要么一起上，要么一起恢复）:
   1) dist/core/ingestion/languages/java/import-target.js
        -> Java import 解析用 SuffixIndex（查表，替代全库线性扫描）
   2) vendor/leiden/index.cjs
        -> Leiden 真正尊重 maxIterations（上游忽略该参数）
   3) dist/core/ingestion/community-processor.js
        -> 社区检测过滤阈值 / 迭代 / resolution 可用环境变量调节
   4) dist/core/ingestion/languages/java/package-siblings.js
        -> 同包隐式可见性封顶可用环境变量调节（默认 500 = 上游）

 用法:
   powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 apply
   powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 restore
   powershell -ExecutionPolicy Bypass -File .\apply-gitnexus-patches.ps1 status
   # 若自动定位失败，可显式指定 gitnexus 包目录:
   ...\apply-gitnexus-patches.ps1 apply -PkgRoot "C:\Users\me\AppData\Roaming\npm\node_modules\gitnexus"

 说明:
   - 首次 apply 会把上游原文件备份为 <file>.gnpatch-orig
   - npm update / 重装 gitnexus 后需重新 apply
   - apply 采用「先全部校验、备份，再一次性写入」，中途失败不会半安装
   - Windows 全局包一般在 %APPDATA%\npm\node_modules（用户可写，无需管理员）；
     若装在受保护目录，请以管理员身份运行 PowerShell。
=============================================================================
#>

[CmdletBinding()]
param(
  [Parameter(Position = 0)]
  [ValidateSet('apply', 'restore', 'status')]
  [string]$Command = 'status',

  # 手动指定 gitnexus 包根目录（含 package.json 且 name=gitnexus）
  [string]$PkgRoot
)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch {}

$ScriptVersion = '1.0.0'
$ScriptAuthor  = 'Canping Yan'
$BackupSuffix  = '.gnpatch-orig'
# 本合集基于该 gitnexus minor 版本的文件布局/源码构建；
# 四个补丁均为整文件替换，装到其它版本可能破坏 analyze。
$SupportedMinor = '1.6'

$ScriptDir = $PSScriptRoot
$JavaSrc   = Join-Path $ScriptDir 'patches\java-import-target.suffix.js'
$LeidenSrc = Join-Path $ScriptDir 'patches\leiden-index.maxiter.cjs'
$CommSrc   = Join-Path $ScriptDir 'patches\community-processor.tunable.js'
$PkgSibSrc = Join-Path $ScriptDir 'patches\java-package-siblings.cap.js'

function Fail([string]$msg) {
  Write-Host "错误: $msg" -ForegroundColor Red
  exit 1
}

# ── 补丁识别标记：仅用本合集唯一常量，避免误判上游文件 ──────────────
$JavaMarker   = 'GITNEXUS_JAVA_SUFFIX_PATCH_VERSION'
$LeidenMarker = 'GITNEXUS_LEIDEN_MAXITER_PATCH_VERSION'
$CommMarker   = 'GITNEXUS_LEIDEN_TUNE_PATCH_VERSION'
$PkgSibMarker = 'GITNEXUS_JAVA_PKGSIB_CAP_PATCH_VERSION'

function Test-Marker([string]$file, [string]$marker) {
  if (-not (Test-Path -LiteralPath $file)) { return $false }
  return [bool](Select-String -LiteralPath $file -SimpleMatch -Pattern $marker -Quiet)
}

function Test-AnyMarker([string]$file) {
  return (Test-Marker $file $JavaMarker) -or (Test-Marker $file $LeidenMarker) -or (Test-Marker $file $CommMarker) -or (Test-Marker $file $PkgSibMarker)
}

function Test-GitnexusPkg([string]$dir) {
  if (-not $dir) { return $false }
  $pj = Join-Path $dir 'package.json'
  if (-not (Test-Path -LiteralPath $pj)) { return $false }
  try {
    $j = Get-Content -Raw -LiteralPath $pj | ConvertFrom-Json
    return ($j.name -eq 'gitnexus')
  } catch { return $false }
}

# 定位 gitnexus 安装目录。Windows 下 gitnexus 是 .cmd shim（不在包内），
# 因此优先用 `npm root -g` 拼接，再回退到命令路径向上查找。
function Resolve-PkgRoot {
  if ($PkgRoot) {
    if (Test-GitnexusPkg $PkgRoot) { return (Resolve-Path -LiteralPath $PkgRoot).ProviderPath }
    Fail "指定的 -PkgRoot 不是 gitnexus 包目录（缺 package.json 或 name!=gitnexus）: $PkgRoot"
  }
  if ($env:GNPATCH_PKG_ROOT -and (Test-GitnexusPkg $env:GNPATCH_PKG_ROOT)) {
    return (Resolve-Path -LiteralPath $env:GNPATCH_PKG_ROOT).ProviderPath
  }

  # 1) npm root -g（Windows 最可靠：%APPDATA%\npm\node_modules）
  # 注：某些环境下 npm 的错误输出会落到 stdout（`2>$null` 拦不住），
  # 或 npm 被别名/包装成其它工具，导致这里拿到的不是真实路径，
  # 因此使用前必须校验它确实是一个存在的目录，且 Join-Path 要单独兜底，
  # 避免异常直接中断脚本、跳过下面的方案 2。
  $npmRoot = $null
  try {
    $npmRootOut = & npm root -g 2>$null
    if ($LASTEXITCODE -eq 0 -and $npmRootOut) {
      $candRoot = ($npmRootOut | Select-Object -First 1).Trim()
      if ($candRoot -and (Test-Path -LiteralPath $candRoot -PathType Container)) {
        $npmRoot = $candRoot
      }
    }
  } catch {}
  if ($npmRoot) {
    try {
      $cand = Join-Path $npmRoot 'gitnexus'
      if (Test-GitnexusPkg $cand) { return (Resolve-Path -LiteralPath $cand).ProviderPath }
    } catch {}
  }

  # 2) 从 gitnexus 命令路径向上查找（若为软链/包内脚本时有效）
  $cmd = Get-Command gitnexus -ErrorAction SilentlyContinue
  if ($cmd -and $cmd.Source) {
    $p = $cmd.Source
    try { $p = (Resolve-Path -LiteralPath $p).ProviderPath } catch {}
    $dir = Split-Path -Parent $p
    while ($dir -and (Split-Path -Parent $dir) -ne $dir) {
      if (Test-GitnexusPkg $dir) { return $dir }
      $dir = Split-Path -Parent $dir
    }
  }

  Fail ("无法定位 gitnexus 安装目录。`n" +
        "  请确认已 npm install -g gitnexus，或用 -PkgRoot 显式指定包目录，例如:`n" +
        "    -PkgRoot `"$env:APPDATA\npm\node_modules\gitnexus`"")
}

# 校验已安装 gitnexus 的 minor 版本是否受支持。
# 不匹配时拒绝 apply（可用环境变量 GNPATCH_ALLOW_VERSION_MISMATCH=1 强制）。
function Check-Version {
  $raw = ''
  try { $raw = (& gitnexus --version 2>$null | Select-Object -First 1) } catch {}
  if ($raw) { $raw = ($raw -replace '[^0-9.]', '') }
  if (-not $raw) {
    Write-Warning '无法读取 gitnexus 版本，跳过版本校验。'
    return
  }
  $parts = $raw.Split('.')
  $minor = if ($parts.Count -ge 2) { "$($parts[0]).$($parts[1])" } else { $raw }
  if ($minor -ne $SupportedMinor) {
    Write-Host "错误: 本补丁合集面向 gitnexus $SupportedMinor.x，当前为 $raw。" -ForegroundColor Red
    Write-Host '      四个补丁均为整文件替换，装到其它版本可能破坏 analyze。' -ForegroundColor Red
    if ($env:GNPATCH_ALLOW_VERSION_MISMATCH -eq '1') {
      Write-Host '      已设置 GNPATCH_ALLOW_VERSION_MISMATCH=1，强制继续。' -ForegroundColor Yellow
      return
    }
    Write-Host '      如确认兼容，可先设置环境变量再执行:' -ForegroundColor Red
    Write-Host '        $env:GNPATCH_ALLOW_VERSION_MISMATCH=1' -ForegroundColor Red
    exit 1
  }
}

# 备份上游原版：优先复用旧脚本留下的合法上游备份（.orig-linear / .orig-upstream），
# 以便从旧版分离脚本平滑迁移；否则直接备份未打补丁的目标文件。
function Ensure-Backup([string]$target) {
  $backup = "$target$BackupSuffix"
  if (Test-Path -LiteralPath $backup) { return }
  foreach ($legacy in @("$target.orig-linear", "$target.orig-upstream")) {
    if ((Test-Path -LiteralPath $legacy) -and -not (Test-AnyMarker $legacy)) {
      Copy-Item -LiteralPath $legacy -Destination $backup -Force
      Write-Host "  采用旧备份为上游原版 -> $backup"
      return
    }
  }
  if (Test-AnyMarker $target) {
    Write-Warning "$target 已是补丁版且无干净上游备份；将直接覆盖，restore 可能无法回到真正上游。"
    return
  }
  Copy-Item -LiteralPath $target -Destination $backup -Force
  Write-Host "  已备份上游原版 -> $backup"
}

function Get-Targets([string]$pkg) {
  return [ordered]@{
    Java   = Join-Path $pkg 'dist\core\ingestion\languages\java\import-target.js'
    Leiden = Join-Path $pkg 'vendor\leiden\index.cjs'
    Comm   = Join-Path $pkg 'dist\core\ingestion\community-processor.js'
    PkgSib = Join-Path $pkg 'dist\core\ingestion\languages\java\package-siblings.js'
  }
}

switch ($Command) {

  'apply' {
    foreach ($f in @($JavaSrc, $LeidenSrc, $CommSrc, $PkgSibSrc)) {
      if (-not (Test-Path -LiteralPath $f)) { Fail "找不到补丁源文件: $f" }
    }
    Check-Version
    $pkg = Resolve-PkgRoot
    $t = Get-Targets $pkg

    # 阶段 1：全部存在且可写才继续（避免半安装）
    foreach ($tf in $t.Values) {
      if (-not (Test-Path -LiteralPath $tf)) {
        Write-Host "错误: 目标文件不存在: $tf" -ForegroundColor Red
        Fail '当前 gitnexus 布局可能与 1.6.x 不同。'
      }
      try {
        $fs = [System.IO.File]::Open($tf, 'Open', 'ReadWrite')
        $fs.Close()
      } catch {
        Fail "目标文件不可写（可能需要管理员权限）: $tf"
      }
    }

    # 阶段 2：统一备份
    Write-Host '备份上游原版:'
    Ensure-Backup $t.Java
    Ensure-Backup $t.Leiden
    Ensure-Backup $t.Comm
    Ensure-Backup $t.PkgSib

    # 阶段 3：一次性写入
    Copy-Item -LiteralPath $JavaSrc   -Destination $t.Java   -Force
    Copy-Item -LiteralPath $LeidenSrc -Destination $t.Leiden -Force
    Copy-Item -LiteralPath $CommSrc   -Destination $t.Comm   -Force
    Copy-Item -LiteralPath $PkgSibSrc -Destination $t.PkgSib -Force

    Write-Host ''
    Write-Host "已安装 4 个补丁 (合集 v$ScriptVersion, 作者 $ScriptAuthor):"
    Write-Host "  [Java import]     $($t.Java)"
    Write-Host "  [Leiden iter]     $($t.Leiden)"
    Write-Host "  [Community]       $($t.Comm)"
    Write-Host "  [PkgSiblings cap] $($t.PkgSib)"
    Write-Host ''
    Write-Host '校验:'
    Write-Host ("  Java import     : " + $(if (Test-Marker $t.Java   $JavaMarker)   { 'OK' } else { 'FAILED' }))
    Write-Host ("  Leiden iter     : " + $(if (Test-Marker $t.Leiden $LeidenMarker) { 'OK' } else { 'FAILED' }))
    Write-Host ("  Community       : " + $(if (Test-Marker $t.Comm   $CommMarker)   { 'OK' } else { 'FAILED' }))
    Write-Host ("  PkgSiblings cap : " + $(if (Test-Marker $t.PkgSib $PkgSibMarker) { 'OK' } else { 'FAILED' }))
    Write-Host ''
    Write-Host '接下来（正在运行的 analyze 不会热加载，需重跑）:'
    Write-Host '  cd <java-repo>; gitnexus analyze --force --index-only -v'
  }

  'restore' {
    $pkg = Resolve-PkgRoot
    $t = Get-Targets $pkg

    # 阶段 1：四个备份都在且都不是补丁版，才允许恢复（保证一起恢复）
    foreach ($tf in $t.Values) {
      $b = "$tf$BackupSuffix"
      if (-not (Test-Path -LiteralPath $b)) { Fail "缺少备份 $b，拒绝恢复（避免半恢复）。" }
      if (Test-AnyMarker $b) { Fail "备份 $b 本身是补丁版，拒绝恢复。" }
    }

    # 阶段 2：一次性恢复
    Copy-Item -LiteralPath "$($t.Java)$BackupSuffix"   -Destination $t.Java   -Force
    Copy-Item -LiteralPath "$($t.Leiden)$BackupSuffix" -Destination $t.Leiden -Force
    Copy-Item -LiteralPath "$($t.Comm)$BackupSuffix"   -Destination $t.Comm   -Force
    Copy-Item -LiteralPath "$($t.PkgSib)$BackupSuffix" -Destination $t.PkgSib -Force
    Write-Host '已恢复上游原版:'
    Write-Host "  $($t.Java)"
    Write-Host "  $($t.Leiden)"
    Write-Host "  $($t.Comm)"
    Write-Host "  $($t.PkgSib)"
  }

  'status' {
    Write-Host "合集版本:  $ScriptVersion  (作者: $ScriptAuthor)  面向 gitnexus $SupportedMinor.x"
    $pkg = Resolve-PkgRoot
    $t = Get-Targets $pkg
    Write-Host '安装状态:'
    Write-Host ("  [Java import]     " + $(if (Test-Marker $t.Java   $JavaMarker)   { '已打补丁' } else { '原版' }))
    Write-Host ("  [Leiden iter]     " + $(if (Test-Marker $t.Leiden $LeidenMarker) { '已打补丁' } else { '原版' }))
    Write-Host ("  [Community]       " + $(if (Test-Marker $t.Comm   $CommMarker)   { '已打补丁' } else { '原版' }))
    Write-Host ("  [PkgSiblings cap] " + $(if (Test-Marker $t.PkgSib $PkgSibMarker) { '已打补丁' } else { '原版' }))
    Write-Host '备份:'
    foreach ($tf in $t.Values) {
      $b = "$tf$BackupSuffix"
      Write-Host ("  " + $(if (Test-Path -LiteralPath $b) { "有: $b" } else { "无: $b" }))
    }
    $ver = ''
    try { $ver = (& gitnexus --version 2>$null | Select-Object -First 1) } catch {}
    if ($ver) { Write-Host "gitnexus:  $ver" }
    Write-Host ''
    Write-Host '调优环境变量（未设置则用括号内默认）:'
    Write-Host '  [社区检测]'
    Write-Host '  GITNEXUS_LEIDEN_MIN_CONFIDENCE  (0.5)   大图: 边最低置信度, 0~1'
    Write-Host '  GITNEXUS_LEIDEN_MIN_DEGREE      (2)     大图: 节点最低度数, 整数'
    Write-Host '  GITNEXUS_LEIDEN_EDGE_TYPES      (CALLS,EXTENDS,IMPLEMENTS)  参与聚类的边'
    Write-Host '  GITNEXUS_LEIDEN_MAX_ITERATIONS  (大图3/小图0)  Leiden 外层迭代上限, 0=不限'
    Write-Host '  GITNEXUS_LEIDEN_RESOLUTION      (大图2/小图1)  分辨率'
    Write-Host '  GITNEXUS_LEIDEN_LARGE_SYMBOLS   (10000)  超过此符号数启用大图过滤'
    Write-Host '  [Java 同包可见性]'
    Write-Host '  GITNEXUS_JAVA_MAX_PACKAGE_FILES (500)   同包隐式可见性生效的最大包文件数; 调小(300~400)提速'
    Write-Host '  当前值:'
    foreach ($v in @('GITNEXUS_LEIDEN_MIN_CONFIDENCE', 'GITNEXUS_LEIDEN_MIN_DEGREE', 'GITNEXUS_LEIDEN_EDGE_TYPES', 'GITNEXUS_LEIDEN_MAX_ITERATIONS', 'GITNEXUS_LEIDEN_RESOLUTION', 'GITNEXUS_LEIDEN_LARGE_SYMBOLS', 'GITNEXUS_JAVA_MAX_PACKAGE_FILES')) {
      $val = [Environment]::GetEnvironmentVariable($v)
      Write-Host ("    $v=" + $(if ($val) { $val } else { '(unset)' }))
    }
  }
}
