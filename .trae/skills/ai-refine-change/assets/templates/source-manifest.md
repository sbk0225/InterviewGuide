# source-manifest.md 模板

Phase 0.4 写入 `openspec/changes/<change-name>/eval-repair/source-manifest.md`。

```markdown
# Refine Source Manifest: <change-name>

- changed_files_source: apply-artifacts | apply-stage-artifacts | git | context-inference | mixed

- `Source Files To Evaluate`：repo、status、path、reason。
- `Artifact Files To Read`：path、reason。
- `Context Candidate Files`：path、reason、confidence。
- `Excluded Files`：path、reason。
```
