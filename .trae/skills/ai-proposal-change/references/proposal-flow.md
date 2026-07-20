# Proposal 生成子流程（Phase 0–6）

> `ai-proposal-change` 专用 Proposal 生成流程（Phase 0–6）。Phase 7 Specs 子流程见 `references/specs-flow.md`，入口分流与参数定义见 `SKILL.md`。
>
> 凡涉及仓库/模块清单，运行时从 `project-profile.yaml → repositories[]` 动态解析；后端中心信息（V2.1 起）按 `type∈{backend, fullstack}` 过滤：backend 仓库直接读取 `{center_type, role}`，fullstack 仓库通过 `center_types[]` 列表获取各中心的 type（BSV/PSV）和 role。不得硬编码项目名称。

---

## Phase 0: 入口分流（决定从哪一阶段开始）

### 0.1 确认目标 change

按 Phase 1.1 的方式确认 change-name（用户提供 → 直接使用；未提供 → `openspec list --json` 交互式选择）。

### 0.2 检测 proposal 状态

```bash
openspec status --change "<name>" --json
```

读取 `artifacts` 数组中 `proposal` 的状态：

- **proposal 状态为 `done`**：通过 ask-questions 询问："Proposal 已存在并完成，是否直接进入 Specs 阶段？"，选项 `进入 Specs（默认推荐）` / `覆盖重写 Proposal`。
  - 选择 `进入 Specs`：**跳过 Phase 1–6，直接进入 Phase 7**（按用户指定 / 默认 `mode=auto` 执行 specs 子流程）。
  - 选择 `覆盖重写`：继续进入 Phase 1，重新生成 proposal；proposal 重生后进入 Phase 7（默认 auto）。
- **proposal 状态非 `done`（含 ready / blocked / 不存在）**：进入 Phase 1 正常生成 proposal。

### 0.3 记录运行 mode

把入参 `mode`（默认 `auto`）记入会话状态，供 Phase 7 路由使用。

---

## Phase 1: 确认 change 与上下文加载

### 1.1 确认目标 change

**若用户提供了 change-name**，直接使用。

**若未提供**，运行 `openspec list --json` 获取可用 change 列表，使用 ask-questions 工具让用户选择。展示最近修改的 3–4 个 change，标注状态。

确认 change 是否已存在：

```bash
openspec status --change "<name>" --json
```

- 若 change 不存在：运行 `openspec new change "<name>"` 创建。
- 若 change 已存在且 proposal 已 done：提示"proposal 已存在，是否覆盖重写？"
- 若 change 已存在且 proposal 为 ready：继续正常流程。

### 1.2 加载上下文

**Step 1 — 先确定加载参数**（作为下一步机制的输入）：

- `stage = proposal`（本技能固定）
- `scope`：根据用户描述推断；无法判断时默认 `all`

**Step 2 — 执行 config.yaml 上下文机制**：按 `openspec/config.yaml` 的 `context` 块读取 `.ai-sdd/context/context-index.yaml`，以 Step 1 的 stage / scope 为过滤参数执行最小加载：先读取 `load_policy: always` 条目；再读取匹配 `stage/scope` 的 `stage-start` 条目；`on-demand` 条目仅在当前需求、候选探索或事实查证命中时读取。目录型上下文先读 `README.md`，再按 README 与证据需求读取具体文件。`scope: all` 仅表示适用于所有 scope，不表示始终加载。

**Step 3 — 补充加载机制覆盖不到的原始需求**：检查 `.ai-sdd/requirements/{change-name}/` 目录，加载原始需求文档（如有；discover 内容已通过 context-update 合并入上下文，不重复加载）。

### 1.3 获取 proposal 指令

```bash
openspec instructions proposal --change "<name>" --json
```

解析返回的 JSON，提取：

- `context`：项目约束（用于指导生成，**不写入产出物**）
- `rules`：proposal 阶段专属规则（用于约束，**不写入产出物**）
- `template`：输出结构模板
- `instruction`：附加指导
- `outputPath`：输出文件路径
- `dependencies`：依赖的已完成 artifact

---

## Phase 2: 需求理解与信息摸底

**目标**：在生成 proposal 之前，确保对需求有清晰理解，识别信息缺口。

### 2.1 需求要素提取

从已加载的需求文档和上下文中，提取以下关键信息（逐项列出，缺失项标注"❓待确认"）：

| 维度 | 提取内容 |
|------|---------|
| **业务背景** | 为什么要做这个变更？解决什么痛点？ |
| **现状（AS-IS）** | 当前系统行为如何？至少 3 个要点 |
| **目标（TO-BE）** | 变更后的目标行为？与 AS-IS 逐项对应 |
| **变更内容** | 具体要改什么？覆盖所有变更点 |
| **涉及系统/模块** | 运行时从 `project-profile.yaml → repositories[]` 动态生成本项目仓库/中心清单作为候选选项（V2.1 起按 `type∈{backend, fullstack}` 过滤即得后端中心清单：backend 仓库直接读取 center_type/role，fullstack 仓库通过 center_types[] 列表获取各中心信息；`type=components` 的共享组件库单独列出，标注为"构建期依赖"）；同时识别外部系统 |
| **关键数据** | 涉及的业务标识 ID（如套餐/产品/活动/营销编号等）、编码规则、配置项、接口名称等可追溯数据 |
| **系统边界** | 哪些由本需求实现，哪些由外部团队负责 |
| **不确定项** | 哪些信息不明确，需要确认 |

### 2.2 信息缺口初步确认

如果存在明显的信息缺口（标注了❓的维度），使用 ask-questions 工具向用户提问，接收补充意见。未回答的保留为"待确认"。

---

## Phase 3: 分段生成 proposal（结构化骨架填充）

> **核心设计**：不要一次性生成完整 proposal，而是**逐段填充**下方的强化骨架模板。每段生成后立即对照约束自查。

### 3.0 强化骨架模板

按需读取 `assets/templates/proposal-skeleton.md`，按其结构逐段填充。**每一段都是必填段落**，缺少任何一段即为不合格。模板正文不得复制进本文件。

### 3.1 逐段生成规则

按以下顺序逐段生成。每段生成时**同时执行该段的即时自查**：

**段 1：Why（含 AS-IS / TO-BE）**
- 即时自查：AS-IS 至少 3 个要点？TO-BE 与 AS-IS 逐项对应？是否只描述业务行为不涉及代码？

**段 2：What Changes**
- 即时自查：每个变更点是否有粗体标题？是否覆盖所有需求内容？是否存在遗漏的变更点？
- 禁止：出现具体文件名、组件名、类名、代码路径。引用系统时使用业务模块名称（如"H5 前端"、"BFF 服务端"），不使用代码包名。

**段 3：Capabilities**
- 即时自查：每个 capability 是否可独立对应一个 spec？What Changes 中的每个变更点是否至少被一个 capability 覆盖？
- 关键对照：将 What Changes 中的变更点与 Capabilities 的能力列表做交叉检查，确保覆盖无遗漏。

**段 4：Impact**
- 即时自查：是否用了表格列出受影响系统？是否明确了外围依赖？是否列出了关键数据和接口？
- 禁止：扁平 bullet 列举，必须分层（受影响系统表格 + 外围依赖 + 数据接口）。

**段 5：待确认项 / 已确认项**
- 即时自查：Phase 2 中标注的❓项是否全部在此列出？已确认的项写明原问题和确认结果；未确认的项写明当前状态。

**段 6：验收标准**
- 即时自查：是否至少 5 条？是否可测试可观察？是否覆盖主流程和关键异常？
- 禁止：模糊描述（"用户体验好"、"性能提升"、"功能正常"等）。

### 3.2 全文质量禁令（贯穿所有段落）

以下为**硬性禁止项**，在所有段落中均不得出现：

1. **禁止实现细节**：proposal 只描述"系统应做什么"，禁止出现具体文件名、组件名、类名、代码路径。
2. **禁止代码包名引用**：使用业务模块/页面/能力的语义名称，不使用代码包名或代码标识符。
3. **禁止模糊断言**：一切关键信息必须有来源（需求文档、上下文文档、用户确认），无来源不得推断。
4. **禁止猜测系统边界**：外围系统的职责必须从上下文文档中确认或标记为"待确认"。

---

## Phase 4: 自检反思（Checklist + 质量锚点）

### 4.1 Checklist 逐项自检

按需读取 `.ai-sdd/context/sdd/需求提案检查清单（proposal-checklist）.md`，**逐项对照当前 proposal 内容**。若文件不存在，跳过本步骤的 checklist 核对，仅执行 4.2 质量锚点对照。

对每个检查项，内部判定：✅通过 / ❌不通过 / ⚠️部分通过。

**不通过或部分通过的项，必须立即修正 proposal 对应段落**，修正后再标记为通过。

### 4.2 质量锚点对照

| # | 质量锚点 | 自查问题 |
|---|---------|---------|
| Q1 | **业务语言优先** | 每个变更点是用业务语义描述的吗？是否混入了代码级术语？ |
| Q2 | **关键数据具体** | 涉及的业务标识 ID、编码格式、配置项等是否有具体值？还是只有泛泛的描述？ |
| Q3 | **系统边界清晰** | "谁负责什么"是否明确表述？（如"XX 由 YY 团队实现，本需求仅调用"） |
| Q4 | **不确定项诚实** | 不知道的信息是否显式列为待确认？是否有地方在猜测？ |
| Q5 | **能力拆分完整** | What Changes 中的每个变更点是否都被 Capabilities 覆盖？ |
| Q6 | **验收标准可验证** | 每条验收标准是否可以设计出具体的测试步骤？ |
| Q7 | **AS-IS/TO-BE 可比** | AS-IS 和 TO-BE 是否逐项对应，差异一目了然？ |

对不满足的锚点，再次修正 proposal。

### 4.3 输出自检报告（内部使用）

```
📋 自检报告
- Checklist：N/M 项通过（若文件不存在则写"已跳过"），已修正 K 项
- 质量锚点：N/7 满足
- 修正内容摘要：
  - [修正1] ...
  - [修正2] ...
```

---

## Phase 5: 交互式确认与迭代（最多 5 轮）

### 5.1 展示 proposal 与自检结果

向用户展示：完整的 proposal 内容、自检报告摘要、待确认项列表（如有）。

### 5.2 逐项确认待确认项

如果 proposal 中有"待确认项"，**逐项使用 ask-questions 工具向用户确认**，将用户的确认结果更新到 proposal 的"已确认项"表格中。

### 5.3 征求整体意见

使用 ask-questions 工具：

```
header: "Proposal 审阅"
question: "请审阅以上 proposal。是否有需要修改的地方？"
options:
  - label: "确认通过"（推荐）
  - label: "需要修改"
  - label: "重新生成"
allowFreeformInput: true
```

**迭代流转**：

- **"确认通过"**：进入 Phase 6
- **"需要修改"**：接收用户修改意见 → 更新 proposal → 回到 Phase 4 自检 → 再次展示确认
- **"重新生成"**：回到 Phase 3 重新生成

**迭代次数硬限制：最多 5 轮**。达到上限后，将当前版本落盘并提示用户手动编辑：

```
⚠️ 已达到最大迭代次数（5 轮）。当前版本已落盘，请直接编辑文件进行调整：
→ {outputPath}
```

---

## Phase 6: 落盘最终版本

1. 将最终 proposal 内容写入 Phase 1.3 返回的 `outputPath`。
2. 确认文件已正确写入。
3. 运行 `openspec status --change "<name>"` 验证状态。
4. 按需读取 `assets/templates/proposal-summary.md`，按其骨架填充并输出摘要。

---

## 与 Specs 子流程的衔接说明

- **续跑能力**：若某次执行选择"暂停在 proposal"或 `mode=proposal-only`，下次再触发本 skill 时，Phase 0 会通过 `openspec status` 检测到 proposal 已 `done`，直接跳到 Phase 7 继续 specs；不会重复生成 proposal。
- **重新生成 proposal**：若用户希望覆盖已有 proposal，Phase 1 仍按既有"幂等覆盖确认"逻辑处理，并在覆盖后清空 specs 状态后再进入 Phase 7。
- **specs 已存在**：Phase 7 委托 `references/specs-flow.md` Step S1 时会检测 specs 状态并提示用户是否覆盖；逻辑统一在子流程内部完成。
