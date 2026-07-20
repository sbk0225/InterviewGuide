# repair-summary.md 模板

Phase 6 写入 `repair-summary.md`。

```markdown
# Refine Repair Summary: <change-name>

## Result
source_files_evaluated、findings_before、repaired、skipped、open_findings、archive_readiness。

## By-Specs Check
B1-B4 状态和未关闭 finding。

## Code Pattern Calibration
命中模式、状态和偏离项。

## Repaired / Skipped / Files / Verification
修复项、跳过项、本轮修改文件、验证命令或静态检查。

## Archive Readiness
readiness: ready | needs_more_refine | blocked
reason: ...
```

## 控制台终态汇报模板

```markdown
## ai-refine-change 完成

- change: <change-name>
- source files evaluated: N
- repaired: N
- skipped: N
- open findings: blocker N / major N / minor N
- archive readiness: <ready/needs_more_refine/blocked>
- summary: openspec/changes/<change-name>/eval-repair/repair-summary.md
```
