# Specs 生成结果模板

## Phase 1.2 「Specs 已存在」覆盖确认 ask-questions

```
header: "Specs 已存在"
question: "Change '<name>' 的 specs 已完成。是否覆盖重写？"
options:
  - label: "覆盖重写"
    description: "删除现有 specs 并重新生成"
  - label: "取消"
    description: "保留现有 specs，不做操作"
    recommended: true
allowFreeformInput: false
```

若用户选择"取消"，终止流程。

---

Phase 6.1 展示给用户。

```markdown
## Specs 生成结果

### 概览

| # | Capability | 文件路径 | 即时自查 |
|---|-----------|---------|--------|
| 1 | {name} | specs/{name}/spec.md | 通过 / 已修正 N 项 |
| ... | ... | ... | ... |

### 自检摘要
- Checklist：N/M 项通过
- 质量锚点：N/7 满足

### 待确认项（如有）
| # | 所属 Spec | 待确认内容 |
|---|----------|----------|
```

## Phase 6.2 待确认项 ask-questions

```
header: "确认项 #{n}"
question: "{待确认内容}（所属 spec: {capability-name}）"
options:
  - label: "确认：{建议结果}"
  - label: "我来补充"
  - label: "暂不确定，保留待确认"
allowFreeformInput: true
```

## Phase 6.3 整体审阅

```
header: "Specs 审阅"
question: "请审阅以上 specs 内容。是否有需要修改的地方？"
options:
  - label: "确认通过"
    description: "内容无误，落盘最终版本"
    recommended: true
  - label: "需要修改"
    description: "我有补充或修正意见"
  - label: "重新生成"
    description: "整体不满意，重新生成全部 specs"
allowFreeformInput: true
```

## Phase 6.4 迭代上限提示

```
⚠️ 已达到最大迭代次数（3 轮）。当前版本已落盘，请直接编辑文件进行调整：
→ openspec/changes/<name>/specs/
```

## Phase 5.3 自检报告（内部使用）

```
📋 自检报告
- Checklist：N/M 项通过，已修正 K 项
- 质量锚点：N/7 满足
- 全局一致性：覆盖度 ✅ / 术语 ✅ / 验收回溯 ✅ / 跨 spec 依赖 ✅
- 修正内容摘要：
  - [修正1] spec: {capability-name} — {修正说明}
  - [修正2] ...
```
