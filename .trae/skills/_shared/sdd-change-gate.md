# SDD Change 闸口

AI SDD 阶段技能启动时使用本共享说明。

## Change 选择

如果用户没有提供 `change-name`，运行：

```bash
openspec list --json
```

让用户从结果中选择目标 change。

## 状态检查

运行：

```bash
openspec status --change "<change-name>" --json
openspec instructions <stage> --change "<change-name>" --json
```

校验当前阶段所需的前置制品：

| 阶段 | 必需前置制品 |
|---|---|
| design | proposal, specs |
| tasks | proposal, specs, design |
| apply | design, tasks |

如果缺少必需前置制品，停止执行，并提示应先运行前一 AI SDD 阶段。

## 已存在制品

当目标制品已存在时，按阶段流程询问覆盖、增强或取消。playbook 模式下不得跳过必需闸口：draft 前必须有 `design-brief.md`，正式设计前必须有 `design-draft.md`，tasks/apply 前必须有正式 `design.md/contracts.md`。
