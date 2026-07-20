---
name: ai-proposal-change
description: "AI 增强的 Proposal + Specs 一站式生成技能：先通过结构化骨架、自检反思、交互式确认生成 proposal，再按 references/specs-flow.md 子流程自动衔接 specs 阶段（默认自动；通过 ask-questions 可选暂停在 proposal）。用于 'ai proposal'、'生成 proposal'、'写提案'、'ai-proposal'、'生成 specs'、'写规格'、'ai specs' 等场景。"
version: 2.0.0
updated: 2026-06-15

---

# AI 增强 Proposal + Specs 一站式生成（AI Proposal Change）

Proposal 与 Specs 阶段的统一入口。通过结构化骨架填充、多轮自检反思、交互式确认生成高质量 proposal，并在 proposal 完成后默认自动衔接 specs 子流程（按 `references/specs-flow.md` 执行）。全程中文交互。

---

## 触发方式

- `/ai-proposal-change <change-name>`
- `/ai-proposal-change`（交互式引导选择 change）
- "ai proposal" / "生成 proposal" / "写提案"
- "ai specs" / "生成 specs" / "写规格"（proposal 已存在时自动跳到 Phase 7 specs 子流程）

---

## 输入参数

| 参数 | 必填 | 说明 | 默认值 |
|------|------|------|--------|
| change-name | 否 | 目标 change 名称（kebab-case）；若省略则交互式选择 | — |
| mode | 否 | `auto`：proposal 完成后自动继续 specs（默认）；`proposal-only`：仅生成 proposal 并停止；`stepwise`：proposal 完成后通过 ask-questions 询问是否继续 specs | `auto` |

---

## 全流程概览

```
输入 change-name（或交互式选择）
    │
    ▼
Phase 0: 入口分流（若 proposal 已 done，直接跳到 Phase 7）
    │
    ▼
Phase 1–6: Proposal 生成（按 references/proposal-flow.md 执行）
    │  Phase 1: 确认 change 与上下文加载
    │  Phase 2: 需求理解与信息摸底
    │  Phase 3: 分段生成（结构化骨架填充）
    │  Phase 4: 自检反思（Checklist + 质量锚点）
    │  Phase 5: 交互式确认与迭代（最多 5 轮）
    │  Phase 6: 落盘最终版本
    │
    ▼
Phase 7: Specs 阶段（按 references/specs-flow.md 执行）
    │  ├─ mode=auto：直接进入 specs S1–S7
    │  ├─ mode=stepwise：ask-questions 询问是否继续
    │  └─ mode=proposal-only：跳过 specs，结束
    ▼
完成 — 输出 proposal + specs 阶段最终摘要
```

---

## 运行时执行指令

### Proposal 阶段（Phase 0–6）

按需读取并严格执行 `references/proposal-flow.md`（Phase 0 入口分流 → Phase 1 上下文加载 → Phase 2 需求摸底 → Phase 3 骨架生成 → Phase 4 自检 → Phase 5 交互确认 → Phase 6 落盘）。凡涉及仓库/模块清单，运行时从 `project-profile.yaml → repositories[]` 动态解析；后端中心信息（V2.1 起）按 `type∈{backend, fullstack}` 过滤：backend 仓库直接读取 `{center_type, role}`，fullstack 仓库通过 `center_types[]` 列表获取各中心的 type（BSV/PSV）和 role；`type=components` 的共享组件库单独列出（读 `role`，标注为构建期依赖）。不得硬编码项目名称。

### Specs 阶段（Phase 7）

Phase 6 完成后，按 `mode` 入参分流：

- **`mode=auto`（默认）**：按需读取并执行 `references/specs-flow.md` Step S1–S7。
- **`mode=stepwise`**：ask-questions 询问"是否立即继续 specs？"；用户确认后执行 `references/specs-flow.md`；选择暂停则输出提示。
- **`mode=proposal-only`**：跳过 specs，输出：
  ```
  ✅ Proposal 已生成完成。
  📌 可随时通过 `/ai-proposal-change <name>` 续跑 specs。
  ```

Phase 7 模板（均按需读取）：`assets/templates/specs-split-plan.md`、`specs-result.md`、`specs-summary.md`。

---

## 重要规则

1. **全程中文**：所有输出、提问、提示都使用中文。
2. **结构不可裁剪**：强化骨架的 6 个顶级段落（Why / What Changes / 能力清单（Capabilities） / 影响范围（Impact） / 待确认项 / 验收标准）全部必填，不可省略任何一个。
3. **禁止实现细节**：proposal 是业务层文档，禁止出现具体文件名、组件名、类名、代码路径、代码包名。
4. **关键数据必须具体**：业务标识 ID、编码格式、配置项、接口名称等必须给出具体值；确实不知道的标记为"❓待确认"。
5. **系统边界必须声明**：对每个外围系统，必须明确说明"由 XX 团队负责"或"本需求仅调用已有 XX 接口"。
6. **即时自查不可跳过**：Phase 3 每段生成后的即时自查和 Phase 4 整体自检都是必经步骤。
7. **最多 5 轮迭代**：Phase 5 的交互式迭代总次数不超过 5 轮（含首次展示后的修改轮次）。
8. **context 和 rules 不入产出物**：config.yaml 中注入的 `context` 和 `rules` 仅作为生成约束，禁止将其文本内容复制到 proposal 文件中。
9. **优先复用已有信息**：若 `.ai-sdd/requirements/{change-name}/discover-*.md` 存在，优先从中提取需求信息，不从零开始分析。
10. **幂等安全**：多次执行对同一 change 会覆盖已有 proposal，执行前需用户确认。
