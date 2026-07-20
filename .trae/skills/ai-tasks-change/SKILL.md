---
name: ai-tasks-change
description: "AI 增强的 tasks 生成技能统一入口：运行时读取 project-profile.yaml 的 sdd.design-mode；direct/default 使用 references/direct-workflow.md 流程，playbook 使用 references/playbook-workflow.md 流程。用于 'ai tasks'、'生成 tasks'、'写任务'、'ai-tasks'、'轻量 tasks' 等场景。"
version: 2.0.0
updated: 2026-06-15

---
# AI 增强 Tasks 生成（AI Tasks Change）

Tasks 阶段统一入口。按 design-mode 路由到对应子流程执行。全程中文交互。

## 运行时模式路由

本技能是 Tasks 阶段统一入口。开始执行前必须先读取 `_shared/sdd-profile-runtime.md`，再读取 `project-profile.yaml`，解析 `sdd.design-mode`：

- `direct`（默认）：加载并严格执行 `references/direct-workflow.md`。
- `playbook`：加载并严格执行 `references/playbook-workflow.md`。
- 兼容值：`legacy` 视为 `direct`；`v2` 视为 `playbook`。非法或缺失值降级为 `direct`，并在输出中说明。

无论使用哪个 mode，凡涉及 repo、scope、GitNexus 名称、artifact 路径、后端分层、前端 source root、工具可用性和 context 覆盖路径，必须运行时从 `project-profile.yaml`、`AGENTS.md` 和当前工作区真实目录解析。需要 change 选择或前置校验时，按需加载 `_shared/sdd-change-gate.md`；需要上下文加载时，按需加载 `_shared/sdd-context-loading.md`。阶段结束时必须输出实际使用的 `design-mode`。

## 触发方式

- `/ai-tasks-change <change-name>`
- `/ai-tasks-change`（交互式引导选择 change）
- "ai tasks"
- "生成 tasks"
- "写任务"
- "拆解任务"

---

## 输入参数

| 参数        | 必填 | 说明                                               | 默认值 |
| ----------- | ---- | -------------------------------------------------- | ------ |
| change-name | 否   | 目标 change 名称（kebab-case）；若省略则交互式选择 | —     |
