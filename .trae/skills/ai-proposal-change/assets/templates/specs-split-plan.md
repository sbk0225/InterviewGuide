# Specs 拆分计划模板

Phase 3.3 向用户展示拆分计划时使用。

```markdown
## Specs 拆分计划

基于 proposal 中的 Capabilities，将生成以下 spec 文件：

| # | Capability | 类型 | Spec 路径 |
|---|-----------|------|----------|
| 1 | {capability-name-1} | 新增 | specs/{capability-name-1}/spec.md |
| 2 | {capability-name-2} | 修改 | specs/{capability-name-2}/spec.md |
| ... | ... | ... | ... |

是否需要调整拆分方式？
```

随后调用 ask-questions：

```
header: "Specs 拆分确认"
question: "以上拆分计划是否合理？"
options:
  - label: "确认，开始生成"
    recommended: true
  - label: "需要调整"
allowFreeformInput: true
```
