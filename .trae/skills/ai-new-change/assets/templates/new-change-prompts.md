# ai-new-change ask-questions / 输出模板集合

## Phase 1.1 需求来源 ask-questions

```
header: "需求来源"
question: "请选择需求来源方式："
options:
  - label: "直接描述需求"
    description: "在对话中口述或粘贴需求文本"
  - label: "附件文档"
    description: "提供 Word (.docx)、PDF (.pdf) 或 Markdown (.md) 文件路径"
  - label: "从 raw 目录选择"
    description: "从 .ai-sdd/raw/ 目录中选择已上传的文档"
allowFreeformInput: true
```

若用户选择 "从 raw 目录选择"，先 `list_dir` 列出 `.ai-sdd/raw/` 目录，再用 ask-questions 让用户选择具体文件。

---

## Phase 5.3 最终摘要

```markdown
## ✅ 新需求变更已创建

**Change 名称：** {change-name}
**工作流：** spec-driven（proposal → specs → design → tasks → apply → verify）
**状态：** 0/N artifacts 完成

### 已完成的准备工作
- ✅ 需求文档已归档 → `.ai-sdd/requirements/{change-name}/`
- ✅ 需求采集完成 → `.ai-sdd/requirements/{change-name}/discover-{YYYY-MM-DD}.md`
- ✅ 上下文已更新 → N 个文件新建/更新
- ✅ OpenSpec change 已创建 → `openspec/changes/{change-name}/`

### 下一步
输入 "继续" 或使用 `/ai-proposal-change {change-name}`（或原生 `/openspec-continue-change {change-name}`）来生成 proposal。

> 💡 由于已经完成了需求采集，proposal 阶段可以直接基于 discover 文件中的内容生成，无需从零开始。
```
