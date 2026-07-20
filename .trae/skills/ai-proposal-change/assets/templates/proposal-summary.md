# Proposal 最终摘要模板

Phase 6.4 输出最终摘要时按以下结构填充：

```markdown
## ✅ Proposal 已生成

**Change：** {change-name}
**文件：** {outputPath}
**自检通过率：** Checklist N/M，质量锚点 N/7
**迭代轮次：** {iteration-count}

### Proposal 结构
- Why（含 AS-IS / TO-BE）
- What Changes（N 个变更点）
- Capabilities（N 个能力）
- Impact（受影响系统 + 外围依赖 + 数据接口）
- 已确认项（N 项）/ 待确认项（N 项）
- 验收标准（N 条）

### 下一步
- `mode=auto`（默认）：本 skill 将自动进入 Phase 7 Specs 阶段，无需手动操作。
- `mode=stepwise`：本 skill 将通过 ask-questions 询问是否继续 specs。
- `mode=proposal-only` 或用户选择"暂停"：稍后可使用 `/ai-proposal-change <change-name>` 或 `/ai-proposal-change <change-name> --mode auto` 续跑 specs。
```
