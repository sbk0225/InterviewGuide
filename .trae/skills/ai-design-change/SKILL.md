---
name: ai-design-change
description: "Use when the user asks to generate, update, review, or continue OpenSpec/SDD design artifacts for a change, including design-brief.md, design-draft.md, design.md, contracts.md, ai design, 生成 design, 写设计, ai-design, 基于 playbook 设计。"
version: 2.0.0
updated: 2026-06-15

---
# AI 增强 Design 生成（AI Design Change）

Design 阶段统一入口。全程中文交互。


## 通用质量闸口

- 生成 `design-draft.md` 或正式 `design.md` 前必须读取 `assets/examples/design-draft-style-reference.md`；只学习格式、粒度、证据标注和自检方式，禁止迁移样例业务事实。
- 典型多场景需求的目标体量：brief 约 200 行、draft 约 400 行、正式 design 约 1000 行；不得为了凑行数写空话。playbook-fast 模式不生成 brief/draft，直接产出正式 design（目标体量 800-1200 行）。
- 写作前先内部展开”brief 决策 → 当前证据 → 分层设计义务 → Trace/契约落点”；正文中关键结论都要能追溯来源、置信度和后续实现义务。playbook-fast 模式在 Phase 2/3 内部完成等价分析。
- 具体业务/工程检查项以项目 `.ai-sdd/context/sdd/系统设计检查清单（design-checklist）.md` 为准；本 skill 不复制 checklist 细则，只负责在正确阶段加载并执行。
- 正式 `design.md` 与 `contracts.md` 是后续 tasks/apply/编码的唯一设计参考源；生成正式设计时不得用“见 draft”补正文，也不得把已确认 draft 内容压缩成不可执行摘要。


## 运行时模式路由

本技能是 Design 阶段统一入口。开始执行前必须先读取 `_shared/sdd-profile-runtime.md`，再读取 `project-profile.yaml`，解析 `sdd.design-mode`：

- `direct`（默认）：加载并严格执行 `references/direct-workflow.md`。
- `playbook`：加载并严格执行 `references/playbook-workflow.md`。若用户通过 `--fast` 参数或"快速模式"关键词触发，则改为加载 `references/playbook-fast-workflow.md`（单段式快速设计，仅 playbook 模式下可用；direct 模式下忽略快速模式请求并说明原因）。
- 兼容值：`legacy` 视为 `direct`；`v2` 视为 `playbook`。非法或缺失值降级为 `direct`，并在输出中说明。

无论使用哪个 mode，凡涉及 repo、scope、GitNexus 名称、artifact 路径、后端分层、前端 source root、工具可用性和 context 覆盖路径，必须运行时从 `project-profile.yaml`、`AGENTS.md` 和当前工作区真实目录解析；本文中的已渲染项目名称只作为旧版 direct 流程示例，不得覆盖运行时 profile。

需要 change 选择或前置校验时，按需加载 `_shared/sdd-change-gate.md`；需要上下文加载时，按需加载 `_shared/sdd-context-loading.md`。阶段结束时必须输出实际使用的 `design-mode`。

---

## 触发方式

- `/ai-design-change <change-name>`
- `/ai-design-change <change-name> --fast`（playbook 快速模式）
- `/ai-design-change`（交互式引导选择 change）
- "ai design"
- "生成 design"
- "写设计"
- "快速生成 design"、"快速模式"（触发 playbook-fast 流程）

---

## 输入参数

| 参数        | 必填 | 说明                                               | 默认值 |
| ----------- | ---- | -------------------------------------------------- | ------ |
| change-name | 否   | 目标 change 名称（kebab-case）；若省略则交互式选择 | —     |
| --fast      | 否   | 触发 playbook 快速模式（单段式），仅在 playbook 模式下生效 | —     |
