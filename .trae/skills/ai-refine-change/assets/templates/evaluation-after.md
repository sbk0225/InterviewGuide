# evaluation-after.md 模板

Phase 5.4 写入 `evaluation-after.md`，与 `evaluation-before.md` 字段一一对应，供前后对比。

```markdown
# Refine Check After: <change-name>

## Scope
| item | value |
|---|---|
| source_files | N |
| artifact_files | N |
| code_patterns | pathA, pathB |
| playbooks | pathA or not-needed |

## Check Results
| id | name | status | evidence | finding | repair_hint |
|---|---|---|---|---|---|

## Code Pattern Calibration
| task/source | patterns | aligned | deviation | action |
|---|---|---|---|---|

## Findings
| id | severity | category | evidence | issue | repair_hint |
|---|---|---|---|---|---|

## Resolved
- id_before_xxx → fixed in <commit/path>
- id_before_yyy → suppressed（reason: ...）

## Outstanding
- id_after_xxx → severity, reason still open, follow-up action

## Verification Notes
- 复跑命令、覆盖率、人工抽检结果

## Archive Readiness
- ready / not-ready（与 repair-summary.md 一致）
```
