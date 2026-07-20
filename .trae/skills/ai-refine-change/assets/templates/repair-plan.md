# repair-plan.md 模板

Phase 3.3 写入 `repair-plan.md`。

## repair_candidate 标准结构

```yaml
id: R001
finding_id: F001
severity: blocker | major | minor
category: B1 | B2 | B3 | B4 | P1 | P2 | E1 | E2 | E3
issue: 问题描述
evidence_chain:
  specs_or_contracts: ...
  design_trace: D-...
  code_pattern: ...
  source: ...
suspected_files:
  - path/to/file
repo: <GitNexus repo or workspace-root>
repairability: auto | semi_auto | manual
decision: fix_now | skip_with_reason
reason: 判定原因
verification_hint: 修复后如何验证
```

## 输出文件结构

```markdown
# Repair Plan: <change-name>

## Candidates
| id | finding | severity | category | repairability | decision | repo | suspected_files | issue |
|---|---|---|---|---|---|---|---|---|

## Execution Order
1. R001 - ...

## Skipped
| id | reason | required_human_decision |
|---|---|---|
```
