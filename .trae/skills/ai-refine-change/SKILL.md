---
name: ai-refine-change
description: "Use when: ai-apply-change 后做一轮实现校准和安全修复；保留 by-specs 核对，按 design/contracts 的 D-* Trace、apply 产物、代码模式、playbook、上下文和真实源码证据检查实现偏差；不做前后打分或评级。触发词：ai-refine-change、apply 后 refine、按 specs 和代码模式修复、实现校准。"
version: 2.0.0
updated: 2026-06-15

---

# AI Refine Change — by-specs 与代码模式校准

在 `ai-apply-change` 后执行一轮 by-specs/code-pattern 核对、安全修复和再核对；不调用外部评估脚本，不打分。

---

## 执行原则

1. **by-specs 核对保留**：仍按 proposal/specs/contracts/design/tasks/prototype 核对实现，但只输出问题、证据、状态和修复建议，不给分。
2. **Trace 优先**：正式 `design.md` 的 `Implementation Trace Matrix` 和 `contracts.md` 是主证据；tasks 的勾选不是实现证据。
3. **代码模式校准**：按变更文件和任务组加载命中的 `代码模式（code-patterns）`，检查包路径、分层写法、调用链、异常/事务、配置闭环和测试写法。
4. **playbook 只校准场景边界**：playbook 用于确认主链路、职责边界、配置点和人工动作，不替代正式 design/contracts。
5. **源码证据窄范围使用**：默认只读本次变更文件；需要补证时按 apply 阶段的触发式兜底原则读取 1-3 个精确文件或短片段。
6. **一轮安全修复**：默认只做 1 轮修复和 1 次再核对；不能唯一判断或风险过高的问题记录为 skipped/manual，不猜测实现。
7. **产物可归档**：必须落盘 `source-manifest.md`、`evaluation-before.md`、`repair-plan.md`、`evaluation-after.md`、`repair-summary.md`。

---

## 禁止

- 禁止调用外部评估脚本或其他 Skill 作为子流程。
- 禁止输出纯问题报告后不尝试修复可安全闭环的问题。
- 禁止把 tasks 勾选当作实现证据。
- 禁止修改 `.ai-sdd/context/**` 既有文件。
- 禁止修改 `.github/skills/**`、`.claude/skills/**`、`.cursor/skills/**`、`.opencode/skills/**`、`.qoder/skills/**`、`.trae/skills/**` 等技能目录，除非当前 change 明确以技能为目标且用户已授权。
- 禁止通过破坏规格、删除任务、弱化 contracts 或删除测试来让核对结果变好。
- 禁止使用破坏性 git 命令回滚用户改动。
- 禁止生成或引用 `overall_score`、`business_score`、`engineering_score`、`score`、`rating`、`excellent/good/acceptable/risky/unacceptable` 等打分字段。

---

## 输出位置

产物写入：

```text
openspec/changes/<change-name>/eval-repair/
  source-manifest.md
  evaluation-before.md
  repair-plan.md
  evaluation-after.md
  repair-summary.md
```

同时追加或创建：

```text
.ai-sdd/artifacts/changes/<change-name>/review-notes.md
```

若项目仍有旧式 `openspec/changes/<change-name>/review-notes.md`，只追加一条指向上述 review-notes 和 `repair-summary.md` 的链接，不复制长内容。

---

## Phase 0：定位 change 与源码清单

### 0.1 确定 change 名称

按以下顺序确定 `change_name`：

1. 用户明确提供的 change 名称。
2. 当前会话、apply 产物路径或 review-notes 中明确出现的 change 名称。
3. `openspec/changes/` 下唯一未归档 change。

若仍无法确定，停止并说明原因；不得猜测 change。

### 0.2 收集源码候选

收集本次 change 需要核对和可能修复的真实工作区源码文件，优先级：

1. **apply artifacts**：读取 `.ai-sdd/artifacts/changes/<change-name>/changed-files.md`（若不存在则兼容旧路径 `.ai-sdd/artifacts/<change-name>/changed-files.md`）；使用 `path` 列，不修复 snapshot 副本。若 `changed-files.md` 不存在，尝试读取同目录 `written-files.txt` 直接作为文件列表。
2. **apply 阶段产物**：读取 `.ai-sdd/artifacts/changes/<change-name>/review-notes.md`、`apply-report.md`、`apply-context-pack.md` 中的产出物清单、Source/GitNexus checks 和任务组文件。
3. **context inference**：从 `tasks.md`、`design.md`、`contracts.md`、`review-notes.md`、`apply-report.md`、`specs/**/*.md` 中提取文件路径、类名、接口名、表名、serviceCode、路由名，再用限定 `rg --files` / `rg -n` 唯一匹配。

归并规则：

- `changed-files.md`（或 `written-files.txt`）中的文件（新增、修改、重命名）纳入候选；已删除文件只记录不评估。
- 明确属于当前 change 的文件进入 `Source Files To Evaluate`。
- 多个匹配且无法唯一判断的文件进入 `Context Candidate Files`，只辅助阅读，不作为默认修复目标。
- 如果无法得到任何可核对源码，停止并在 summary 中说明原因。

### 0.3 过滤候选

默认剔除 `.ai-sdd/context/**`、技能目录、`openspec/changes/<change-name>/**` 产物副本和无关 Markdown；当前 change 明确授权修改技能或 artifact 时除外。默认纳入源码/配置扩展名：`.java .xml .properties .sql .vue .js .ts .jsx .tsx .json .yaml .yml .css .scss .html`。

按 AGENTS / `project-profile.yaml` 的仓库映射记录 `repo_path`、GitNexus repo、scope；无法匹配的文件归入 `workspace-root`。

仓库类型（type）包括：`backend`、`frontend-h5`、`frontend-pc`、`fullstack`、`components`。`components` 仓库为共享组件库，通过构建期依赖直接引用，无 CSF/HTTP 远程调用。

`fullstack` 仓库映射规则：单 git 仓库内含前端（h5/pc）+ PSV + BSV 组件，对外仍是单个 GitNexus repo，但内部按子目录区分模块。映射格式示例：`fullstack-repo → [PSV模块, BSV模块, frontend模块]`。过滤候选时根据文件所在子目录判断其归属模块（PSV/BSV/前端），以便后续按模块加载对应代码模式。

### 0.4 输出 source-manifest

按需读取 `assets/templates/source-manifest.md`，按其结构写入 `openspec/changes/<change-name>/eval-repair/source-manifest.md`。

---

## Phase 1：加载规格、apply 产物、代码模式和源码

### 1.1 OpenSpec 与 apply 产物

读取：

- `openspec/changes/<change-name>/proposal.md`
- `openspec/changes/<change-name>/specs/**/*.md`
- `openspec/changes/<change-name>/design.md`
- `openspec/changes/<change-name>/contracts.md`（若存在；contracts.md 仅在 playbook 模式 + 并行编码场景下产出，direct/串行场景缺失属正常，按 design.md 中的接口契约段处理）
- `openspec/changes/<change-name>/tasks.md`
- `.ai-sdd/artifacts/changes/<change-name>/review-notes.md`（若存在）
- `.ai-sdd/artifacts/changes/<change-name>/apply-report.md`（若存在；兼容旧路径 `.ai-sdd/artifacts/<change-name>/apply-report.md`）
- `.ai-sdd/artifacts/changes/<change-name>/apply-context-pack.md`（若存在）

若 `design.md` 或 `contracts.md` 声明了 OUTBOUND 外部协议（对当前仓库不可控的外部协议：第三方 HTTP/PIP/SDK/MQ bridge/ESB/网关代发等任一形式），同时按 design 引用的 `证据来源` 字段加载对应外部协议文档（位于 `.ai-sdd/context/system/系统接口目录（api-catalog）/`、`api-drilldown/`、API Registry 或 `.ai-sdd/context/changes/<change-name>/README.md` 列出的外部协议章节），记录其必填字段、字段名（原大小写/拼写）、字段类型/长度；本节为 Phase 2.1 维度 `O1` 提供对照基准。

提取：

- requirements / specs 验收点。
- contracts 中的接口、字段、表、枚举、错误码、配置和人工动作。
- design `D-*` Trace 的义务、owner、action、evidence、confidence。
- tasks 的完成证据、跳过原因和未完成项。
- apply 记录的代码模式、playbook、Source/GitNexus checks、验证缺口。

### 1.2 上下文与 change 专属资料

读取 `.ai-sdd/context/context-index.yaml`，按 **`stage ∈ {apply, verify}`**（refine 介于 apply 与 verify 之间，需同时覆盖两阶段的 code-patterns 和验证约束）和源码 scope 最小加载：

1. `load_policy: always`。
2. 匹配 stage/scope 的 `stage-start`。
3. 命中问题、代码层次或证据需求的 `on-demand` 条目。
4. 目录型上下文先读 README，再按候选读取具体文件。

若 `.ai-sdd/context/changes/<change-name>/README.md` 存在，先读 README，再按当前核对问题加载补充约束、原型、接口协商稿、字段映射或测试资料。

### 1.3 代码模式校准上下文

涉及编码的任务必须读取：

1. `.ai-sdd/context/system/代码模式（code-patterns）/README.md`。
2. 按任务组、repo、layer、scenario、文件扩展名选择 1-3 个最相关代码模式文件。
3. 对每个命中模式提取：适用条件、包路径/目录、类命名、调用链、异常/事务、注册/配置闭环、测试写法、禁止项。

`fullstack` 仓库工程指南加载规则：fullstack 仓库应同时加载其涉及的后端和前端工程指南，加载范围由 profile 中 `center_types[]`（PSV/BSV 各自的 code-pattern）和 `frontend_type`（h5 或 pc 对应的前端 code-pattern）共同决定。例如一个 fullstack 仓库含 PSV + BSV + h5 前端，则需加载 PSV 代码模式、BSV 代码模式和 h5 前端代码模式，按文件实际所在子模块匹配最相关模式。

执行约束：

- code-pattern 是校准依据，不是无脑复制模板。
- code-pattern 中的通用“编码前调研/读取同类真实实现”按 apply 阶段的窄范围兜底执行；只处理会影响当前任务落点、字段、常量、异常或配置闭环的条目。
- 若没有命中代码模式，记录 `代码模式：未命中`；先按 design/contracts/playbook 判断问题，只有不足以安全修复时才读取窄范围源码或 GitNexus。

### 1.4 playbook 与原型

- 已在 apply-context-pack 或 design 中命中的 playbook，按需回读具体文件校准场景边界、主链路、人类配置和联调点。
- 有原型目录时读取 HTML/CSS/JS 和图片清单，核对字段、列、按钮、弹窗、状态切换和关键用户流程。
- 无原型时相关核对项标为 `not_applicable`，不得当作问题。

### 1.5 源码读取

读取 `Source Files To Evaluate` 中的真实工作区文件。大文件只读取相关片段，但必须覆盖评估报告要引用的证据。

补充源码/GitNexus 只在以下情况触发：

- 需要确认接口/父类/常量/服务注册/BO 元数据/路由配置。
- code-pattern 指出的配置闭环无法仅由变更文件判断。
- 准备修改现有函数、类、方法、组件或共享符号。
- 验证或静态检查暴露缺失符号、错误 API 或配置缺口。

每个触发点默认只读取 1-3 个精确文件或短行段；多版本冲突时以 AGENTS 映射、change 专属上下文、contracts 和当前任务 repo 筛选，仍不唯一则跳过并记录人工确认。

---

## Phase 2：by-specs 核对与代码模式校准

### 2.1 核对维度

不打分，不设权重。每个维度输出 `status = pass | warning | fail | not_applicable`。

| ID | 维度 | 核对要点 |
|---|---|---|
| B1 | 需求覆盖 | proposal/specs 的需求和验收点是否被代码覆盖 |
| B2 | 规格与契约 | contracts/specs 的接口、字段、表、枚举、错误码、返回结构是否一致 |
| B3 | 设计 Trace 与 tasks | `D-*` 义务、owner/action、tasks 完成证据是否真实落地 |
| B4 | 原型遵循 | 页面字段、按钮、弹窗、状态、流程是否符合原型；无原型则 N/A |
| P1 | 代码模式校准 | 包路径、层次、命名、调用链、异常/事务、配置闭环、测试写法是否符合 code-pattern |
| P2 | playbook 边界 | 主链路、中心职责、人工配置、联调点是否偏离 playbook/design |
| O1 | OUTBOUND 出站 body 字段契约 | 涉及 OUTBOUND 调用的源码文件（`Source Files To Evaluate` 中含 OUTBOUND 调用的子集）必须与外部协议文档完成字段级 diff：所有必填字段是否在代码中显式赋值；字段名是否与外部协议原大小写/拼写一致；类型/长度是否匹配；是否使用"自动转大写/重命名"等副作用方法替代显式 key 映射；对外协议文档未列出的多余字段是否会发送。`Source Files To Evaluate` 中无 OUTBOUND 调用文件时标 `not_applicable`。 |
| E1 | 架构与分层 | 是否遵守分层、依赖方向、中心边界和复用边界 |
| E2 | 健壮性与边界 | 空值、异常、幂等、权限范围、SQL/CSV/JSON 安全、兼容性 |
| E3 | 验证与产物 | 测试、测试执行脚本、SQL、配置示例、报告、人工清单是否完整且路径正确 |

### 2.2 Finding 规则

每个 finding 必须包含：

- `id`：`F001` 等。
- `severity`：`blocker | major | minor`。
- `category`：上述维度 ID。
- `evidence`：文件路径、类/方法/字段、`D-*`、contract 条目或 code-pattern 路径。
- `issue`：具体偏差。
- `repair_hint`：可执行修复建议。
- `evidence_chain`：`specs/contracts/design D-* -> code-pattern/playbook -> source` 中实际用到的证据链。

O1 finding 的 `evidence` 必填扩展字段（追加在主 `evidence` 之后，使用同一字段名下的多行结构）：

- `external_protocol_ref`：外部协议文档路径或章节锚点（`.ai-sdd/context/system/系统接口目录（api-catalog）/...md` 或 change 专属 README 章节）。
- `protocol_field_name`：外部协议文档原大小写/拼写的字段名。
- `internal_field_name`：源码中实际使用的字段 key（含副作用方法转换后的 key）。
- `source_file:line`：代码证据，精确到行号。
- `mismatch_type`：`missing-required` | `case-mismatch` | `type-mismatch` | `extra-field` | `side-effect-replaced`。

严重度：

| 严重度 | 条件 |
|---|---|
| blocker | 核心业务不生效、关键 API/BO/服务注册缺失、构建/测试失败且影响主链路、重要 `D-*` 未落地 |
| major | 重要需求遗漏、契约不完整、配置闭环缺失、跨端链路不闭环、关键边界或权限缺失 |
| minor | 文案、字段小缺失、非核心边界、可维护性或测试证据不足 |

### 2.3 evaluation-before 输出

按需读取 `assets/templates/evaluation-before.md`，按其结构写入 `evaluation-before.md`。

---

## Phase 3：问题分类与修复计划

### 3.1 标准化 repair candidates

按需读取 `assets/templates/repair-plan.md` 中的 `repair_candidate` 标准结构，将 `Findings` 中可执行的问题整理为 `repair_candidates`。

### 3.2 修复判定

优先修复顺序：`blocker` → `major` → `minor`。

默认 `fix_now`：

- 证据链明确、规格明确、影响范围局部。
- 与 code-pattern 明确不一致且修复路径唯一。
- 缺失字段、空值校验、配置闭环、服务注册、BO 元数据、路由配置、请求封装、测试证据等小闭环。
- apply 报告中已记录 Source/GitNexus checks 且修复目标明确。

默认 `semi_auto`：

- 需要同步前后端契约，但 contracts 和变更文件能确定唯一改法。
- 需要补测试或测试执行脚本，但测试模式已由 code-pattern 或 tasks 明确。
- 需要复用既有业务链路，但能通过窄范围源码/GitNexus 确认唯一入口。

默认 `manual` 并跳过：

- specs/design/contracts 冲突。
- 需要外部系统、真实数据库、网关平台、权限平台或业务负责人确认。
- 会大范围重构共享主链路，或 GitNexus impact 为 HIGH/CRITICAL 且无法兼容式修复。
- 多版本候选无法唯一确认。

无人值守模式下不得提问；`semi_auto` 若不能唯一推断则跳过并记录遗留风险。

### 3.3 输出 repair-plan

按需读取 `assets/templates/repair-plan.md` 中的输出文件结构，写入 `repair-plan.md`。

若没有 `fix_now` 项，跳过 Phase 4，但仍执行 Phase 5 再核对和 Phase 6 summary。

---

## Phase 4：执行安全修复

### 4.1 修复前检查

对每个即将修改的文件：

1. 确认文件是工作区真实文件，不在 `.ai-sdd/**/changed-files/**` 副本中。
2. **源文件编码处理（修改已有源文件前强制判定）**：与 `ai-apply-change` 保持一致——UTF-8（含 BOM）编码的文件用内置 edit 工具修改；GBK / GB18030 / Latin-1 等非 UTF-8 编码的文件，**禁止**用内置 edit 工具也**禁止**生成一次性 Python 脚本，统一改用 `ai-apply-change/scripts/apply_edit.py`（`--file/--old/--new` 或 `--edits` 多组替换；脚本输出 `is_utf8=false` 即为走本路径的依据）。新增文件无需判定编码，默认 UTF-8。
3. 若修改现有函数、类、方法、组件或共享符号，先运行 GitNexus impact：

```text
gitnexus_impact({target: "<symbol>", direction: "upstream", repo: "<repo>"})
```

`repo` 必须来自 AGENTS / workspace-layout / `project-profile.yaml` 的正确映射，不得省略。

4. impact 返回 HIGH/CRITICAL 时，只允许做局部兼容式修复；需要重构或接口破坏的候选改为 `manual`。
5. GitNexus 不可用时，用限定 `rg` 查找直接调用点，记录为降级分析。
6. 修改 tasks.md 勾选时遵守同一条编码规则（tasks.md 为 UTF-8，可直接用内置 edit 工具）。

### 4.2 修复纪律

- 一次只处理一个 candidate。
- 先按 specs/contracts/design Trace 确认业务义务，再按 code-pattern/playbook 校准实现形态。
- 修复后立即回读相关片段，确认原 finding 证据已消失。
- 多文件契约修复必须同步更新调用方、被调方、测试/配置或人工配置清单。
- 不做无关重构，不格式化无关文件。
- 修改 tasks.md 时只能勾选确实已完成的任务，并追加证据注释。
- 在 `.ai-sdd/artifacts/changes/<change-name>/review-notes.md` 记录每个修复项：finding、修复文件、验证方式、是否触发 GitNexus/source fallback。

### 4.3 常见偏差的默认修复策略

- `D-*` 未落地：按 design/contracts 补最小实现；无法唯一实现则跳过。
- contracts 字段缺失：同步后端 DTO/VO、映射、前端消费和测试证据。
- code-pattern 包路径、命名、注册闭环偏离：按模式修复；重命名符号必须用 GitNexus rename。
- BO/DAO、聚合编排组件、前端请求封装、测试执行脚本缺口：按命中的专项代码模式补齐最小闭环。
- 人工配置未列明：不生成生产配置；补人工配置清单和联调验证点。

---

## Phase 5：验证与再核对

### 5.1 静态验证

- 回读被改文件相关片段。
- 用 `rg` 检查旧问题模式是否仍存在。
- 检查新增配置/元数据引用与类名、接口名、路径一致。
- 检查前后端接口名称、参数、返回字段一致。
- 检查 code-pattern 校准项是否已关闭或记录为 skipped。

### 5.2 运行验证命令

根据项目实际选择最小验证：

**技术栈探测（优先）**：从各仓库 `README`、`pom.xml` / `build.gradle` / `package.json` 或 tasks/apply-report 中已记录的命令获取构建/测试命令；**不**从 `project-profile.yaml` 读取（V2.1 画像无 `tech_stack` 字段）。

- 后端：优先使用 tasks/apply-report/context 中列出的单元测试命令；无自定义命令时 fallback 读取 README、`pom.xml`（Maven）、`build.gradle`（Gradle）、`Makefile` 等构建描述文件探测可用命令。
- 前端：优先使用 tasks/apply-report/context 中列出的命令；无自定义命令时 fallback 读取 `package.json` 的 `scripts` 字段获取 lint/test/build 命令；依赖缺失则记录无法运行。
- SQL/配置：做静态一致性检查，不连接真实数据库。

不得执行需要外部环境的集成测试、真实数据库变更、网关发布或生产配置发布。无可运行命令时记录 `verification: static-only` 和原因。

### 5.3 GitNexus 变更范围验证

对本轮涉及的每个 GitNexus 仓库执行：

```text
gitnexus_detect_changes({repo: "<repo>"})
```

记录受影响符号和执行流。GitNexus 不可用时记录降级，不得省略风险。

### 5.4 再核对

不得调用评估脚本。重复 Phase 2 的核对维度，生成 `evaluation-after.md`，包含：

- `resolved_findings`：已修复 finding 及证据。
- `open_findings`：未修复 finding、原因和下一步。
- `new_findings`：修复引入的新问题。
- `check_results`：每个维度的 `pass/warning/fail/not_applicable` 状态。
- `code_pattern_calibration`：已对齐、仍偏离、无需处理的模式项。

不得包含 before/after 分数、总分、评级或“提升了多少分”。

---

## Phase 6：输出 repair summary

按需读取 `assets/templates/repair-summary.md`，按其结构写入 `repair-summary.md`。

Archive readiness：

- `ready`：无 blocker；验证无失败；未修复 major 均有明确人工配置或外部确认路径。
- `needs_more_refine`：无 blocker，但仍有可继续自动修复的 major/minor 或验证缺口。
- `blocked`：仍有 blocker、构建/测试失败影响主链路、或存在必须人工确认的核心业务决策。

最后按 `assets/templates/repair-summary.md` 中的"控制台终态汇报模板"在控制台输出。

---

## 质量红线

1. by-specs 核对必须覆盖 B1-B4；不适用项必须写明原因。
2. 涉及编码的任务必须做 code-pattern 校准；未命中模式要记录 `代码模式：未命中`。
3. 每个 finding 和 repair candidate 必须有证据链，不得只写主观判断。
4. 仍有 blocker 时，最终 readiness 必须是 `blocked`。
5. 如果只修 artifacts、没有修代码，必须说明代码是否仍有 open finding。
6. 如果测试/构建未运行，必须写明“未运行”和原因，不得写“通过”。
7. 如果 GitNexus impact/detect 不可用，必须写明降级，不得省略风险。
8. 所有文件路径必须是工作区相对路径，便于归档和人工复核。
