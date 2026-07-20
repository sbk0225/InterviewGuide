# evaluation-before.md 模板

Phase 2.3 写入 `evaluation-before.md`。

```markdown
# Refine Check Before: <change-name>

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

> O1 finding 的 `evidence` 字段允许多行结构（`external_protocol_ref` / `protocol_field_name` / `internal_field_name` / `source_file:line` / `mismatch_type` 五项各占一行），与单行 evidence 等价。

## Not Applicable
- ...

## Limitations
- ...
```
