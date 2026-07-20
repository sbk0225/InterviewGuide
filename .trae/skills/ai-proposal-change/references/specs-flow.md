# Specs 子流程

本文档是 `ai-proposal-change` 的子流程参考，**不是独立 skill**。在 `ai-proposal-change` Phase 7（Specs 阶段）中按需读取并按以下步骤完整执行。

根据已完成的 proposal 和上下文文档，通过结构化拆分、逐项填充、自检反思、交互式确认生成 specs 文档。每个 spec 只描述系统行为，不涉及实现细节。全程中文交互。

---

## 子流程概览

```
Step S1: 前置校验（proposal 完成 / specs 状态）
    │
    ▼
Step S2: 预加载 specs 阶段上下文
    │
    ▼
Step S3: 分析 proposal 并规划 specs 拆分
    │
    ▼
Step S4: 循环委托 openspec-continue-change 生成 spec 文件
    │
    ▼
Step S5: 自检反思（Checklist + 质量锚点）
    │
    ▼
Step S6: 交互式确认与迭代（最多 3 轮）
    │
    ▼
Step S7: 落盘最终版本 → 输出 specs-summary
```

> 模板路径：本子流程使用 `../assets/templates/specs-split-plan.md`、`specs-result.md`、`specs-summary.md`。

---

## Step S1：前置校验

```bash
openspec status --change "<name>" --json
```

解析 JSON，检查 `artifacts` 数组中 `proposal` 的状态：

- **若 proposal 未完成（status 不是 "done"）**：终止并提示：
  ```
  ❌ Change "<name>" 的 proposal 尚未完成（当前状态：{status}）。
  请先运行 ai-proposal-change 的 Phase 1–6 生成 proposal，然后再来生成 specs。
  ```
- **若 specs 已全部完成**：按需读取 `../assets/templates/specs-result.md` 中的「Phase 1.2 覆盖确认」段，调用 ask-questions 工具向用户确认；若选择"取消"，终止子流程并保留现有 specs。
- **若 proposal 已完成且 specs 为 ready**：继续正常流程。

---

## Step S2：预加载 specs 阶段上下文

> **定位**：本步骤执行 `openspec/config.yaml` 中 `rules.specs` 第一条要求的 context-index 上下文加载。`openspec-continue-change` 的技能指令中没有显式的索引加载步骤，因此上下文加载由本步骤统一完成，加载结果在 S3（拆分规划）、S4（委托生成时作为额外背景传递）、S5（自检反思）中复用。
>
> **不重复获取的部分**：`openspec instructions` 返回的 `context`、`rules.specs`、`template`、`outputPath` 由 S4 委托 `openspec-continue-change` 时自动获取，本步骤不单独执行。

### S2.1 读取 proposal

读取已完成的 proposal 文件内容。proposal 在后续步骤有两处使用：
- **S3**：从 Capabilities 章节提取拆分计划
- **S4**：`openspec-continue-change` 通过 `dependencies` 也会读取 proposal，但已在本步骤加载到工作记忆中，无需重复读取

### S2.2 确定 scope

从 proposal 的 Impact 章节推断当前 change 的 scope。运行时读取 `scopes[]`（profile 未显式声明时按 `repositories[].type` 派生，见 `_shared/sdd-profile-runtime.md`），按以下规则匹配：

- 遍历每个 `scopes[].name`，根据 `scopes[].kind`（backend / frontend / components / ...）、`scopes[].description` 和 `scopes[].repositories` 与 proposal 涉及的能力/页面/模块对齐
- fullstack 仓库同时归入 backend scope 和 frontend-{frontend_type} scope（frontend_type 取自该仓库的 `frontend_type` 字段）；涉及 fullstack 仓库时至少命中这两个 scope
- `type=components` 的仓库归入 `components` scope；涉及共享组件库变更时命中 `components`，若同时改消费方则并入对应 frontend/backend scope
- 仅涉及单个 scope 时取该 scope；同时命中多个时使用集合
- 无法判断时才使用 `all`

禁止在本流程中硬编码具体仓库名或 `-master` 后缀；scope 与 repo 的映射完全来自 profile。

### S2.3 执行上下文加载与补充

**Step 1 — 加载参数**：stage = `specs`；scope = S2.2 推定结果。

**Step 2 — 执行 config.yaml 上下文机制**：读取 `.ai-sdd/context/context-index.yaml`，以 `stage = specs` 和 Step 1 的 scope 集合筛选条目并最小加载：先读 `load_policy: always`；再读匹配 `stage/scope` 的 `stage-start`；`on-demand` 仅在拆分、术语、业务规则或事实查证命中时读取。目录型上下文先读 `README.md`，再按候选或证据需求读取具体文件。`scope: all` 仅表示该条目适用于所有 scope，不表示始终加载。

**Step 3 — 补充加载机制覆盖不到的原始需求**：检查 `.ai-sdd/requirements/{change-name}/` 目录，加载原始需求文档（如有；discover 内容已通过 context-update 合并入上下文，不重复加载）

---

## Step S3：分析 proposal 并规划 specs 拆分

### S3.1 提取 Capabilities 列表

从 proposal 的 **Capabilities** 章节提取：

- **New Capabilities**：每个新能力 → 对应一个独立的 spec 文件
- **Modified Capabilities**：每个修改的能力 → 对应一个独立的 spec 文件（或合并到相关新能力的 spec 中，视复杂度决定）

### S3.2 规划 spec 文件结构

每个 capability 对应一个 spec 文件，文件位置遵循 openspec 约定：

```
openspec/changes/<change-name>/specs/<capability-name>/spec.md
```

### S3.3 展示拆分计划

按需读取 `../assets/templates/specs-split-plan.md`，按其结构向用户展示拆分计划并使用 ask-questions 确认。若用户要求调整，根据反馈修改拆分计划后再次确认。

---

## Step S4：循环委托 openspec-continue-change 生成 spec 文件

> **核心设计**：将每个 spec 的「获取 instructions → 读依赖 → 用 template 填充 → 写文件」委托给 `openspec-continue-change` 技能。`openspec-continue-change` 通过 `openspec instructions` CLI 自动获取 config.yaml 注入的 `context`、`rules.specs`、`template`、`outputPath`，确保与 openspec 基础设施保持一致。
>
> 本步骤在每次委托后追加 AI 增强的即时自查与修正，以及全局一致性检查。

### S4.1 循环生成流程

对 S3 拆分计划中的每个 capability，重复以下步骤直到所有 specs artifact 状态为 done：

**A. 确认当前 ready 的 specs artifact**

```bash
openspec status --change "<name>" --json
```

从 `artifacts` 数组中找到 `status: "ready"` 的 specs artifact。若无 ready 的 specs（全部 done），跳到 S4.3。

**B. 委托 openspec-continue-change 生成单个 spec**

以当前 change name 调用 `openspec-continue-change` 技能。该技能将自动：
1. 获取 `openspec instructions specs --change "<name>" --json`（含 config.yaml 注入的 context、rules.specs、template）
2. 读取 dependency artifacts（proposal）
3. 使用 template 结构填充 spec 内容，遵循 context 和 rules.specs 约束
4. 写入 outputPath 指定的文件路径

> **重要**：在委托时，将 S2 已按 context-index/load_policy 加载的上下文（always/stage-start/on-demand 文档、change 专属上下文、需求文档）作为额外背景信息传递。

**C. 即时自查与修正**

`openspec-continue-change` 完成后，读取刚生成的 spec 文件，对照以下**内容质量属性**自查（不检查段落名称，结构完全信任 `openspec instructions` 返回的 template）：

| # | 质量属性 | 检查问题 |
|---|---------|--------|
| 1 | **行为导向** | 场景描述是否只写系统行为（当…则…），是否混入了实现细节（接口名、表名、类名）？ |
| 2 | **规则有来源** | 每条规则/约束是否能追溯到需求文档或上下文文档？是否有自行推断的规则？ |
| 3 | **场景完整** | 是否至少覆盖 2 个异常/边界场景？proposal 中的异常是否在此 spec 中有对应？ |
| 4 | **术语一致** | 是否全部使用上下文文档定义的业务术语？是否有自行发明的概念？ |
| 5 | **验收可测** | 验收条件是否具体可测试？是否从 proposal 验收标准中细化而来？ |
| 6 | **Proposal 覆盖** | 本 capability 在 proposal 中对应的变更点是否在此 spec 中完整体现？ |

**若发现不合格项**，直接编辑已生成的 spec 文件进行修正（不需要重新委托 openspec-continue-change），修正后继续下一个 capability。

**D. 展示进度**

每生成一个 spec 后，简要展示：
- 已生成的 capability 名称
- 即时自查结果（通过/已修正 N 项）
- 进度：N/M specs 已完成

然后回到 A，继续下一个 ready 的 specs artifact。

### S4.2 防护规则

- **每次循环只生成一个 spec**：与 `openspec-continue-change` 的「每次调用只创建一个 artifact」规则一致
- **严格按依赖顺序**：不跳过 blocked 状态的 artifact，等 openspec CLI 标记为 ready 后再生成
- **写入后验证**：每个 spec 写入后确认文件存在，再继续下一个

### S4.3 全局一致性检查

所有 spec 生成完毕后，做一次全局一致性检查：

- **覆盖度检查**：proposal 的每个 Capability 是否都有对应 spec？proposal 的 What Changes 的每个变更点是否被至少一个 spec 覆盖？
- **术语一致性**：各 spec 中使用的业务术语是否与上下文文档和 proposal 一致？
- **验收标准回溯**：proposal 的每条验收标准是否能在某个 spec 的验收标准中找到对应？
- **跨 spec 依赖**：各 spec 之间的依赖关系是否清晰且无循环？

若发现全局一致性问题，直接修正相关 spec 文件。

---

## Step S5：自检反思（Checklist + 质量锚点）

### S5.1 Checklist 逐项自检

加载 `.ai-sdd/context/sdd/需求规格检查清单（specs-checklist）.md`（具体路径以工作区实际清单文件为准），**逐项对照所有 spec 内容**。

对每个检查项，内部判定：✅通过 / ❌不通过 / ⚠️部分通过

**不通过或部分通过的项，必须立即修正对应 spec 文件**，修正后再标记为通过。

### S5.2 质量锚点对照

生成完成后，额外对照以下高质量 specs 特征进行反思：

| # | 质量锚点 | 自查问题 |
|---|---------|---------|
| Q1 | **行为导向** | 每条描述是否以"系统应..."或"当...时，系统..."开头？是否混入了实现细节（如"调用 XX 接口"、"写入 XX 表"）？ |
| Q2 | **规则有来源** | 每条业务规则是否注明了来源（需求文档/上下文文档/用户确认）？是否有规则是自行推断的？ |
| Q3 | **异常场景完整** | 每个 spec 是否至少覆盖 2 个异常/边界场景？是否有明显遗漏的错误情况？ |
| Q4 | **术语一致** | 是否全部使用上下文文档中定义的业务术语？是否有自行发明的概念？ |
| Q5 | **能力独立** | 每个 spec 是否描述一个可独立理解、独立测试的能力？是否有 spec 过于宽泛或过于细碎？ |
| Q6 | **验收可测** | 每条验收标准是否可设计出具体的测试步骤？是否有模糊描述？ |
| Q7 | **Proposal 全覆盖** | proposal 中的所有变更点和 Capability 是否被 specs 完全覆盖？ |

对不满足的锚点，再次修正 spec 文件。

### S5.3 输出自检报告（内部使用）

按需读取 `../assets/templates/specs-result.md` 中的 §Phase 5.3 自检报告模板，按其格式生成简要自检报告（不写入 spec 文件）。

---

## Step S6：交互式确认与迭代（最多 3 轮）

> S6 中所有 ask-questions JSON 与展示模板统一定义在 `../assets/templates/specs-result.md`，本步骤按需读取并按上下文填充。

### S6.1 展示 specs 与自检结果

按模板 §概览 / §自检摘要 / §待确认项 展示。

### S6.2 逐项确认待确认项

如果 specs 中有待确认项，按模板 §Phase 6.2 调用 ask-questions 逐项向用户确认，并将确认结果更新到对应 spec 文件中。

### S6.3 征求整体意见

按模板 §Phase 6.3 弹出 Specs 审阅。

### S6.4 迭代修正

- **"确认通过"**：进入 S7
- **"需要修改"**：接收用户修改意见 → 更新对应 spec 文件 → 回到 S5 自检 → 再次展示确认
- **"重新生成"**：回到 S4 重新生成全部 specs

**迭代次数硬限制：最多 3 轮**。达到上限后，将当前版本落盘并按模板 §Phase 6.4 提示用户手动编辑。

---

## Step S7：落盘最终版本

### S7.1 确认文件写入

确认所有 spec 文件已正确写入对应路径。

### S7.2 查看 change 状态

```bash
openspec status --change "<name>"
```

### S7.3 输出 specs 阶段摘要

按需读取 `../assets/templates/specs-summary.md`，按其结构输出 specs 阶段摘要。

---

## 子流程内部规则

1. **必须有 proposal**：前置校验不通过时坚决拒绝执行 specs 子流程，引导用户先完成 proposal。
2. **行为导向，禁止实现细节**：specs 只描述系统应有的行为（"系统应..."），禁止出现具体文件名、组件名、类名、代码路径、数据库表名、API 接口路径。
3. **引用已有术语和规则**：必须使用上下文文档中定义的业务术语和规则，不得自行发明业务概念。每条规则标注来源。
4. **异常场景必须覆盖**：每个 spec 必须包含例外与边界场景，且每个异常场景都有对应的系统行为描述。
5. **一个 Capability 一个 Spec**：拆分原则为一个独立的功能维度 = 一个 capability = 一个 spec 文件。
6. **自检不可跳过**：S5 的 checklist 自检和质量锚点对照是必经步骤。若因任何原因被跳过，在 S6 展示前强制补做。
7. **最多 3 轮迭代**：S6 的交互式迭代总次数不超过 3 轮。
8. **context 和 rules 不入产出物**：config.yaml 中注入的 `context` 和 `rules` 仅作为生成约束，禁止将其文本内容复制到 spec 文件中。
9. **幂等安全**：多次执行本子流程对同一 change，会覆盖已有 specs，执行前需用户确认（S1 已覆盖）。
