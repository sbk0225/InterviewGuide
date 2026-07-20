---
name: ai-verify-change
description: AI 增强的 change 验证入口。在 openspec-verify-change 的基础上，叠加项目特化的增强检查（GitNexus 影响范围一致性、API 契约对齐、未提交代码扫描、SDD artifacts 闭环、测试报告核对），生成结构化验证报告。用于 'ai verify'、'校验 change'、'archive 前体检'、'实现完整性检查' 等场景。
version: 2.0.0
updated: 2026-06-15

---

# AI 增强 Change 验证（ai-verify-change）

在 `openspec-verify-change` 基础上叠加项目工程化增强检查，确保 change archive 前真正闭环。

---

## 触发方式

- "ai verify"
- "校验 change"
- "verify change"
- "archive 前体检"
- "实现完整性检查"
- "确认 change 是否可以归档"

---

## 设计原则

1. **Wrapper 优先，不重复造轮子**：核心 completeness/correctness/coherence 三维度由 `openspec-verify-change` 完成，本技能仅叠加项目特化检查。
2. **失败不阻断中段**：每个增强检查独立执行，失败仅记录，不中断后续。
3. **输出可执行**：每条问题必须包含具体修复建议（含文件/命令/范围）。
4. **不修改代码**：只读检查；所有发现归集到验证报告，由用户决定后续动作。`ai-refine-change` 是**用户主导**的下一动作（用户在 verify 报告确认后手动触发），本技能不自动调用 refine。

---

## 流程总览

| 阶段 | 步骤 | 说明 |
|---|---|---|
| Phase 0 | 入参确认 | 选择待验证的 change |
| Phase 1 | 调用 openspec-verify-change | 拿到三维度基础报告 |
| Phase 2 | 增强检查 E1 — GitNexus 影响范围核对 | 对照 design 中声明的影响范围 |
| Phase 3 | 增强检查 E2 — API 契约对齐 | 后端 API 与前端调用、API Registry 注册一致性 |
| Phase 4 | 增强检查 E3 — 未提交/未追踪代码扫描 | git status + 工作区脏数据 |
| Phase 5 | 增强检查 E4 — SDD artifacts 闭环 | proposal/specs/design/tasks 文档之间引用一致 |
| Phase 6 | 增强检查 E5 — 测试报告核对 | 验证测试报告存在性与覆盖范围 |
| Phase 7 | 综合报告 | 合并 OpenSpec 报告 + 5 项增强结果 + archive 准入判定 |

---

## Phase 0：入参确认

**步骤**：

1. 若用户未提供 change 名称，运行 `openspec list --json` 列出活跃 change（未归档），让用户选择。
2. 加载 `project-profile.yaml`：
   - `repositories[]`：用于 E1/E3 多仓库检查（运行时读取仓库名、路径、type、gitnexus_index）。`type=fullstack` 的仓库还需读取 `frontend_type`（h5|pc）和 `center_types[]`（每项含 type: BSV|PSV + role）；fullstack 同时归入 backend scope 和 frontend-{frontend_type} scope
   - `tools.gitnexus`：用于 E1
   - `tools.api_registry_mcp.endpoint`：用于 E2（V2.1 仅此字段；旧画像中的 `tools.sv_api_mcp` 已废弃，不再读取）
   - `paths.test_report_directory`：用于 E5
   - **禁止**在本技能中硬编码任何具体 repo 名、`-master` 后缀或层次别名；所有列表运行时按 profile 渲染
3. 按 `openspec/config.yaml` 的 `context` 块读取 `.ai-sdd/context/context-index.yaml`，以 `stage = verify` 和 change 涉及 scope 执行最小加载：先读 `load_policy: always`；匹配的 `stage-start` 条目进入工作记忆；`on-demand` 条目仅在 GitNexus、API 契约、测试报告、合规或 artifact 闭环检查命中时读取。目录型上下文先读 `README.md`，再按证据需求读取具体文件。
4. 若 `.ai-sdd/context/changes/<name>/README.md` 存在，先读该 README，再按验证问题加载 change 专属补充上下文。
5. 加载 `openspec/changes/<name>/`：proposal.md / design.md / tasks.md / specs/

---

## Phase 1：调用 openspec-verify-change（基础三维度）

调用 `openspec-verify-change` skill，传入 change 名称。

收集其输出：
- Completeness（任务完成度、需求覆盖度）
- Correctness（实现与需求映射、场景覆盖）
- Coherence（设计一致性、代码风格）

将 CRITICAL / WARNING / SUGGESTION 三类问题保存为 `base_findings`，作为本技能报告的"基础发现"段。

> 若 OpenSpec verify 失败：记录失败原因，跳到 Phase 2 继续增强检查（不阻断）。

---

## Phase 2：增强检查 E1 — GitNexus 影响范围核对

**目标**：验证实际改动的代码范围与 `design.md` 中声明的"影响模块/符号清单"一致。

**步骤**：

1. 解析 `design.md` 中的"影响范围"章节，提取声明的：
   - 修改/新增的类、方法、组件
   - 涉及的模块/包路径
2. 对每个仓库执行 `gitnexus_detect_changes`：遍历 `project-profile.yaml -> repositories[]`，对每个 repo 取 `gitnexus_index`（缺省则取 `name`），调用：

   ```
   gitnexus_detect_changes({repo: "<gitnexus_index>"})
   ```

   仓库类型（backend / frontend-h5 / frontend-pc / fullstack / components）按 `type` 字段动态判定。`fullstack` 仓库为单 git 仓库内含前端 + PSV + BSV 组件，其 GitNexus 仍为单个 repo（与仓库名一致），不需要按内部 PSV/BSV 子模块分开查。`components` 仓库为共享组件库，通过构建期依赖被引用，无 CSF 接口；变更时需检查消费方兼容性。禁止预先写死仓库名清单。

3. 比对：
   - 实际变更但 design 未声明 → `[WARNING]` 影响范围声明不全
   - design 声明但实际无变更 → `[SUGGESTION]` 是否漏实现或可从 design 移除
   - 实际变更涉及 design 未提及的高风险模块（HIGH/CRITICAL impact） → `[CRITICAL]` 必须复核

4. 对实际变更的核心符号运行 `gitnexus_impact({target: "<symbol>", direction: "upstream", repo: "<index>"})`，列出 d=1 直接受影响者：
   - 若有 d=1 受影响者未在 tasks/specs 中提及 → `[WARNING]` 上游依赖可能未同步更新

**输出字段**：`enhanced_findings.gitnexus_scope`

**降级**：若 gitnexus 不可用（C8 失败），跳过此项，记录 `[INFO] GitNexus 不可用，已跳过 E1`。

---

## Phase 3：增强检查 E2 — API 契约对齐

**目标**：确保后端新增/修改的 API 与前端调用、API Registry 注册保持一致。

**步骤**：

1. 从 `specs/` 与 `design.md` 中提取本次涉及的 API 清单（接口名 / 路径 / 入参 / 出参）。
2. **后端 ↔ 前端一致性**（仅当 change 同时涉及前后端 scope）：
   - **后端 API 搜索范围**：`repositories[].type` 为 `backend` 的仓库，以及 `type` 为 `fullstack` 的仓库（整库搜索，后端接口定义在 PSV/BSV 模块中）。**不含** `type=components`（组件库无 CSF 接口）
   - **前端调用搜索范围**：`repositories[].type` 为 `frontend-h5` 或 `frontend-pc` 的仓库，以及 `type` 为 `fullstack` 的仓库（前端子目录，具体前端类型由该仓库的 `frontend_type` 字段决定）
   - `[WARNING]` 后端新增的 API 未发现前端调用（可能漏接入）
   - `[WARNING]` 前端调用了 specs 中声明的 API，但参数/返回结构与 design 描述不符
3. **API Registry 注册**（V2.1：仅当 `tools.api_registry_mcp.endpoint` 非空）：
   - 对每个新增后端 API，调用 API Registry 搜索（用接口名作为 keyword）
   - `[WARNING]` 新增 API 未在 Registry 中检索到 → 提示运行 `code-api-discover` 沉淀本地 drilldown 文档（drilldown 已整合为 discover 的子流程，不做注册）
   - `[INFO]` 已注册：列出注册时间
4. **返回结构规范**：抽样检查新增接口是否遵循项目错误码/返回结构约定（按 `context-index.yaml` 命中的相关规范文档）：
   - `[SUGGESTION]` 返回结构字段命名与项目规范不一致

**输出字段**：`enhanced_findings.api_contract`

---

## Phase 4：增强检查 E3 — 未提交/未追踪代码扫描

**目标**：避免 archive 时遗漏未追踪的源码或残留的临时文件。

**步骤**：

对每个 `repositories[].path` 子目录（若为独立 git）以及工作区根：

```bash
git status --porcelain
git diff --stat
git log --oneline -10
```

**判定规则**：
- `[WARNING]` 存在 `??`（未追踪）且包含项目源码扩展名（.java/.vue/.js/.ts/.sql/.xml/.properties）
- `[WARNING]` 存在 `M`（已修改未提交）的源码文件
- `[INFO]` 仅有 `.ai-sdd/raw/` 或测试报告等非源码文件未追踪：可接受
- `[SUGGESTION]` 工作区根未提交的 `openspec/changes/<name>/**` → 提示 archive 前先 commit

**输出字段**：`enhanced_findings.git_pending`

---

## Phase 5：增强检查 E4 — SDD Artifacts 闭环

**目标**：proposal/specs/design/tasks 之间引用关系完整、无悬挂。

**步骤**：

读取 change 目录下所有 artifacts，逐项检查：

| 检查 | 规则 |
|---|---|
| Proposal → Specs | proposal 中提到的"新能力/修改能力"是否每项在 specs 中有对应需求 |
| Specs → Design | specs 中的关键需求是否在 design 中有对应设计 |
| Design → Tasks | design 中的关键决策/接口/组件是否在 tasks 中有对应任务 |
| Tasks → Code | tasks 中的关键任务是否能在实际代码变更（来自 E1）中找到对应实现 |
| 文档元数据 | 各 artifact 的状态行/版本/最后更新时间是否一致 |
| 待确认项 | 各 artifact 中的"Open Questions / 待确认项"是否已闭环（解决或转入新 change） |

**判定规则**：
- `[CRITICAL]` proposal 提及的能力在 specs 中找不到
- `[WARNING]` design 关键决策在 tasks 中无对应任务
- `[WARNING]` 存在未闭环的"Open Questions"
- `[SUGGESTION]` artifact 元数据不一致

**输出字段**：`enhanced_findings.artifact_closure`

---

## Phase 6：增强检查 E5 — 测试报告核对

**目标**：验证测试报告存在且覆盖本次变更范围。

**步骤**：

1. 解析 `project-profile.yaml -> paths.test_report_directory`（含 `{change-name}` / `{repo}` 占位时按当前 change 与各 repo 替换），检查是否存在本次 change 对应的测试报告：
   - 命名约定（典型）：`<resolved-path>/<change-name>-*.md` 或 `<resolved-path>/<YYYY-MM-DD>-<change-name>.md`
2. 若 tasks.md 中包含测试任务（关键字：单元测试/集成测试/UAT），检查任务是否标记完成（`- [x]`）
3. 若有测试报告：粗略检查是否提及 change 涉及的关键能力名称（来自 specs）

**判定规则**：
- `[WARNING]` tasks 中含测试任务但无对应测试报告
- `[WARNING]` 测试报告存在但未提及 specs 中的关键能力
- `[INFO]` 项目未配置 `paths.test_report_directory`：跳过此项
- `[SUGGESTION]` 报告路径存在但格式/命名与项目约定不符

**输出字段**：`enhanced_findings.test_report`

---

## Phase 7：综合报告与 archive 准入判定

合并 Phase 1 的 base_findings 与 Phase 2-6 的 enhanced_findings，按严重级别汇总。

按需读取 `assets/templates/verify-report.md`，按其结构输出最终报告与 Archive 准入判定。

---

## 重要规则

1. **只读检查**：本技能不修改任何代码或 artifacts。
2. **失败不阻断**：每个 Phase 独立 try-catch，单项失败仅记 `[INFO] 该项检查异常: <原因>`，继续下一项。
3. **MCP 不可用降级**：GitNexus / API Registry 不可用时，明确标注"已跳过"而非误报。
4. **输出可执行**：每条问题必须给出具体文件/命令/范围；禁止"建议复查代码"这类模糊建议。
5. **全程中文**。
6. **失败处置建议**：发现 CRITICAL 时在 verify 报告中明确建议用户调用 `ai-refine-change` 做修复闭环；本技能不自动调用 refine。无法自动修复时记录人工复核项。（`ai-pre-code-review` 仅适用于 apply 前，不要在 verify 失败后再跑。）
