# Specs 最终摘要模板

Phase 7.3 输出最终摘要时使用。

```markdown
## ✅ Specs 已生成

**Change：** {change-name}
**文件目录：** openspec/changes/{change-name}/specs/
**Spec 数量：** {N} 个
**自检通过率：** Checklist N/M，质量锚点 N/7
**迭代轮次：** {iteration-count}

### Specs 清单
| # | Capability | 文件路径 |
|---|-----------|---------|
| 1 | {name} | specs/{name}/spec.md |
| ... | ... | ... |

### 下一步
使用 `/ai-design-change {change-name}` 生成高质量 design（可在 design 进入实现前通过 `/ai-pre-code-review {change-name}` 做 GitNexus 校准）。
```
