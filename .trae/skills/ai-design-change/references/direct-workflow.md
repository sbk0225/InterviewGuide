# Direct Mode Design Workflow

> `ai-design-change` 直接（direct）模式流程。仅当 `sdd.design-mode=direct`（含默认值、`legacy`）时加载。
> 使用本文中的任何 repo / path / scope / 分层示例前，必须先读取 `_shared/sdd-profile-runtime.md`，并从 `project-profile.yaml`、`AGENTS.md` 和当前工作区解析项目事实；本文中出现的已渲染示例仅作参考，不得直接套用。

> **术语与分层**：运行时读取 `architecture.backend_layers[]`、`repositories[]`，以及 `scopes[]`（未显式声明时按 `repositories[].type` 派生）。禁止在本文中写死 BSV/PSV 仓库名、仓库归属或前端仓库名。

---

## Phase 1：确认 change 与上下文加载

### 1.1 确认目标 change

若用户提供了 change-name，直接使用。

若未提供，运行 `openspec list --json` 获取可用 change 列表，使用 ask-questions 工具让用户选择。展示最近修改的 3-4 个 change，标注状态和 schema。

**标注推荐**：选择 specs 已完成但 design 尚未完成的 change 为推荐项。

### 1.2 前置校验

```bash
openspec status --change "<name>" --json
```

解析 JSON，检查各 artifact 状态：

- 若 change 不存在：终止，提示先运行 `openspec-new-change` 创建 change。
- 若 proposal 未完成：终止，提示先运行 `ai-proposal-change`。
- 若 specs 未完成：终止，提示先完成 specs（已并入 `ai-proposal-change` 子流程）。
- 若 design 已完成：使用 ask-questions 确认是否覆盖重写，选"取消"则终止。

### 1.3 加载上下文

**Step 1 — 确定加载参数**：

- `stage = design`（固定）
- `scope`：从 proposal 的 Impact 章节推断（backend / frontend-h5 / frontend-pc / components / all）。
- **fullstack 仓库多 scope 派生**：`repositories[].type=fullstack` 的仓库同时归入 `backend` scope 和 `frontend-{frontend_type}` scope（`frontend_type` 取自该仓库的 `frontend_type` 字段，值为 `h5` 或 `pc`）。因此，当 Impact 涉及 fullstack 仓库时，scope 至少包含 backend + 对应 frontend scope，设计必须同时覆盖后端和前端段落。
- **components 仓库**：`repositories[].type=components` 的仓库归入独立 `components` scope。引用 components 仓库的代码可通过构建期依赖直接 import，**不经 CSF/HTTP 远程调用**；变更 components 时 Impact 应列出消费方仓库。

**Step 2 — 执行 config.yaml 上下文机制**：按 `openspec/config.yaml` 的 `context` 块读取 `.ai-sdd/context/context-index.yaml`，以 Step 1 的 stage / scope 为过滤参数最小加载：先读取 `load_policy: always` 条目；再读取匹配 `stage/scope` 的 `stage-start` 条目；`on-demand` 条目仅在设计决策、接口查证、数据归属或候选探索命中时读取。目录型上下文先读 `README.md`，再按 README 与证据需求读取具体文件。`scope: all` 仅表示适用于所有 scope，不表示始终加载。

**Step 3 — 补充加载**：

- change 专属上下文：若 `.ai-sdd/context/changes/{change-name}/README.md` 存在，先读取，再按阶段加载 `补充设计约束（design-constraints）.md`、`prototype/` 等文件（前端设计须对照原型）。
- 原始需求：检查 `.ai-sdd/requirements/{change-name}/` 目录并加载（如有）。

### 1.4 读取已完成的 proposal 和所有 specs

读取 `proposal.md` 及 `specs/` 下所有 spec 文件。这些在 Phase 2（调研关键词）和 Phase 3（骨架填充）中使用。

### 1.5 获取 design 指令

```bash
openspec instructions design --change "<name>" --json
```

提取：`context`、`rules`、`template`（参考，强化骨架替代）、`instruction`、`outputPath`、`dependencies`。

---

## Phase 2：代码现实调研

> **本阶段为 direct 模式独有。** 目的：用真实代码结构验证 specs 中引用的模块/类/服务，收集可复用接口清单，防止编造接口。

### 2.1 从 specs 提取调研关键词

从所有 spec 文件中提取：涉及的模块/服务名、数据表/实体、已有能力引用、proposal 中的系统边界。

**scope → repo 参数映射**：从 `project-profile.yaml -> scopes[].repositories` 找到 scope 下的 repository name，再到 `repositories[].gitnexus_index` 解析 GitNexus `repo` 参数（缺 `gitnexus_index` 时用 `name`）。多 repo scope 时对每个 repo 分别调用，所有 GitNexus 调用必须显式带 `repo`。**fullstack 仓库映射**：`type=fullstack` 的仓库整体为单个 GitNexus repo（不需要为其内部的 PSV/BSV 组件分别建索引），调用时统一使用该仓库的 `gitnexus_index`（或 `name`）。

### 2.2 GitNexus 模块验证

对每个关键模块/服务：

```
gitnexus_query({ query: "<模块名或功能关键词>", repo: "<repo>" })
gitnexus_context({ name: "<具体符号名>", repo: "<repo>" })
```

记录调研结果：✅已确认 / ❌不存在 / ⚠️存在但职责不同。

对 GitNexus 确认存在的核心类/服务，继续检查 API drilldown 文档，提取关键方法签名、内部调用链、数据库表、已有字段清单，并记录行号。

### 2.3 API 可复用接口查询

使用 API Registry MCP 工具查询已钻取的能力接口：

1. **发现阶段**：使用 `mcp_api-registry_search_api_meta` 工具（参数 `keyword="<业务关键词>"`）返回 top-5 候选 API 元数据。
2. **详情阶段**：使用 `mcp_api-registry_search_api_detail` 工具（参数 `keyword="<更精准的方法名或关键词>"`）拉取完整说明与调用链。
3. 初次未命中时，换同义词 / 上位词 / 表名字段重试 1-2 轮后才下结论。

**记录调研结果分三类**：

- 可直接复用的接口方法（方法名 + 归属类 + 简要用途）
- 需要适配/修改的接口
- 确认不存在、需要新增的接口

### 2.4 编制代码现实调研摘要

■ 模块验证（GitNexus）：✅/❌/⚠️ 列表  
■ 可复用接口：方法名、归属类、用途  
■ 需新增的接口/能力  
■ 已有字段清单（从 drilldown 提取）  
■ 关键方法行号索引  
■ 分支路径

### 2.5 分支路径识别

从 specs 和 drilldown 中识别 if/else、switch/case 等分支，记录条件、路径名称和涉及的不同接口/参数。design 中每条路径必须独立描述完整的调用链和参数差异。

---

## Phase 3：分段生成 design（强化骨架填充）

> 不要一次性生成完整 design，而是**逐段填充**强化骨架模板。每段生成后立即对照约束自查。

### 3.0 输出模板与后端分层适配

进入本步骤时按需读取 `assets/templates/direct-design-output-template.md`，按当前 scope 动态裁剪模板段落，并同时准备 `design.md` 正文与 `contracts.md` 契约清单。模板正文不得复制进 SKILL 文件。

同时必须读取 `assets/examples/design-draft-style-reference.md` 做风格校准：只学习证据标注、置信度、切入角度、细致程度和自检策略，不得复用样例中的任何业务事实、命名、接口、表、数字或结论。direct 模式的正式 design 应具备与 playbook draft/design 相同的证据密度；典型多场景需求建议 600-1000 行，简单 change 可短。

生成正文前先做内部设计推导（不单独落盘）：场景 → 已确认事实 → 约束 → 设计选择/替代方案 → 影响范围 → 待确认项。缺证据的结论只能写 TODO/待确认并降低置信度，不得用空泛描述补齐。

**后端分层适配（S2）**：从 `project-profile.yaml -> architecture.backend_layers[]` 读取本项目实际分层。段 3A（后端中心归属决策）和段 4（后端服务层详细设计）的具体层次命名（如"业务服务层/对外接口层"等子段）和职责描述，需对照 `backend_layers[]` 的 `name` / `alias` / `kind` 字段生成；中心职责（`role`）取自 `repositories[]` 中 `type=backend` 条目的 `center_type` / `role`，**以及 `type=fullstack` 条目的 `center_types[]` 列表**（每项含 `type: BSV|PSV` 和 `role`）。不得直接套用 BSV/PSV 等固定名称。若某分层在本项目不存在，对应子段可省略并注明原因。

### 3.1 逐段生成规则

按以下顺序逐段生成。每段生成时**同时执行该段的即时自查**：

**段 1：Context（背景 + 当前状态 + 约束）**

- 即时自查：背景是否来自 proposal？当前状态至少 3 点？约束每条是否标注来源？
- 禁止：出现无来源的约束条件。

**段 2：Goals / Non-Goals**

- 即时自查：Goals 是否从 proposal 细化到技术层面？Non-Goals 是否覆盖了 proposal 中"不实现"的功能点？
- 禁止：Goals 中出现 Non-Goals 已排除的范围。

**段 3：Decisions**

- 即时自查：是否至少 3 个决策？每个是否有理由 + 至少 1 个替代方案 + 拒绝原因？理由是否引用了 Phase 2 代码调研结果或上下文文档？
- 禁止：无理由的决策、无替代方案的决策、理由中"显而易见"/"通常做法"等模糊表述。
- **关键**：涉及"复用已有接口 vs 新增接口"的决策，必须引用 Phase 2 代码调研结果作为证据。

**段 3A：后端中心归属决策**（涉及后端业务时必填）

- 即时自查：是否列出数据域、目标表/DAO、实施中心、判断依据和跨中心调用路径？
- 禁止：在未确认数据归属时默认选择某个 center；不拥有目标数据表或核心能力的 center 不得新增 DAO 或核心业务逻辑。

**段 3B：同步/异步处理决策**（涉及长流程、跨中心补偿或后台处理时必填）

- 即时自查：是否明确同步/异步/待确认，且说明用户体验影响、失败与补偿边界？
- 禁止：无法判断时默认同步或默认异步；必须列为待确认项。

**段 3C：异步业务组件设计**（仅异步场景）

- 即时自查：是否只设计业务处理组件，并包含组件名称、职责、输入参数来源、幂等键、状态回写、可重试/不可重试异常分类和人工配置提醒？
- 禁止：设计或改造 ET 后台调度框架本身。

**段 4：详细设计 — 后端服务层**

- 层次名称和子段划分按 `project-profile.yaml -> architecture.backend_layers[]` 动态生成（见 3.0 适配说明）。
- 即时自查：对外接口层是否只有参数转换与委托？服务实现层是否包含步骤化业务编排、事务边界和复用说明？
- 禁止：入参/出参仅写类型不写字段名；编排流程仅写"调用 XXX"不写具体步骤。

**段 5：详细设计 — API 网关路由（对外接口层）**

- 层次名称按 `backend_layers[]` 中对应网关/接口层的 `alias` 生成，不存在时可省略本段并注明。
- 即时自查：路由与对外接口是否一一对应？HTTP Path、Method、入参出参是否完整？
- 禁止：出现对外接口中不存在的方法。

**段 5B：OUTBOUND 外部协议字段映射**（涉及 OUTBOUND 调用时必填）

- 字段表必须包含：外部协议标识、外部字段原名、必填、类型/长度、内部字段/来源、转换/补齐规则、责任层、是否发送、证据和 Apply 约束。
- 即时自查：是否保留外部字段原大小写/拼写？是否覆盖全部必填字段？是否明确"由内层 X 补齐"责任层？是否说明协议未列字段不会被发送或发送依据？
- 禁止：把字段映射留到 apply 阶段补；禁止只写"自动转大写/自动重命名"等副作用行为。

**段 5C：INBOUND 入站协议字段映射**（涉及本仓库接收外部入站调用时必填）

- 字段表必须包含：外部协议标识、外部规范字段原名、必填、类型/长度、内部字段或读取 key、常量/字段定义、缺失处理、责任层、证据和 Apply 约束。
- 即时自查：内部字段或读取 key 是否与外部字段大小写/拼写一致？是否使用本项目约定的常量/字段定义？必填缺失是否按项目定义的业务异常或失败响应处理？
- 禁止：裸字符串散落读取、自动转大写/多 key 兜底、把缺失字段静默传给下游。

**段 6：详细设计 — 前端设计**

- 运行时读取 `project-profile.yaml -> repositories[].framework`（纯前端仓库，frontend-h5/frontend-pc）或 `repositories[].frontend_framework`（fullstack 仓库），按 scope 动态生成技术栈说明；禁止硬编码框架名。
- **前端语言**：纯前端仓库读 `repositories[].language`；fullstack 仓库前端语言由 `frontend_framework` 推导（JSP+jQuery/Tapestry+jQuery->java，Vue/React/WADE->javascript）。
- **前端源码根目录**：纯前端仓库默认 `{path}/src/`；fullstack 仓库读 `repositories[].frontend_source_root`。
- 即时自查：路由与组件结构、API 调用层、页面交互、敏感信息处理是否完整？
- 禁止：前端引用不存在的后端路由或未定义的返回字段。

**段 7：Risks / Trade-offs**

- 即时自查：是否至少 2 个风险？每个是否有具体 Mitigation？
- 禁止：Mitigation 为"后续处理"、"视情况决定"等模糊描述。

**段 N：前后端接口契约**（同时涉及后端与任一前端 scope 时）

- 即时自查：每个前端调用的后端接口是否都有独立契约？与后端和前端 API 层一致？

**段 N+1：数据流图**

- 即时自查：至少 1 张 mermaid sequenceDiagram？覆盖核心流程？标注调用方式？同时发生的调用用 par 块？条件分支用 alt/else？

**段 N+2：异常处理与兜底策略**

- 即时自查：覆盖所有后端调用失败？配置查询失败有兜底默认值？每个场景有后端处理 + 前端表现？

**段 N+3：已澄清项**

- 即时自查：proposal/specs 待确认项逐条检查，已闭环的移入此处并附确认依据？

**段 N+4：可复用接口清单**

- 即时自查：Phase 2 调研摘要中的可复用接口是否全部纳入清单？是否按层分类列出？每个方法是否有归属类、用途、调用阶段？
- 禁止：遗漏 Phase 2 已确认的可复用接口。

**段 N+5：待确认项**

- 即时自查：proposal/specs 中的待确认项是否在此闭环或保留？是否有新增的待确认项？
- 禁止：静默忽略已有的待确认项。

### 3.2 全文质量禁令（贯穿所有段落）

1. **禁止编造接口**：引用的已有接口/方法必须在 Phase 2 调研中确认存在。无法确认的标"TODO: 待确认"。
2. **禁止编造枚举值**：枚举类型不确定时用常量占位并标注"TODO: 待人工确认枚举值"。
3. **禁止猜测系统边界**：外围系统职责必须从上下文文档中确认或标记"待确认"。
4. **禁止无来源约束**：每条技术约束必须可追溯到 proposal、specs、上下文文档或代码调研结果。
5. **禁止模糊断言**：一切关键信息必须有来源。
6. **禁止跳过中心归属判断**：涉及后端业务时必须先判断实施 center。
7. **禁止混淆异步业务组件与 ET 框架**：异步场景只设计业务组件。
8. **禁止无时序图的详细设计**：design 必须包含至少 1 张 mermaid sequenceDiagram 覆盖核心流程。
9. **禁止浅层异常处理**：异常处理段必须覆盖所有调用失败场景。
10. **禁止前端设计缺乏技术锁定**：前端段必须明确组件库版本号、UI 规范引用、关键伪代码/逻辑。
11. **禁止静默偏离 specs**：前端交互方式、校验时机、展示/过滤规则与 specs 不一致时，必须写入 Decisions，说明 specs 原文、修正值、依据和影响。
12. **禁止图文断链**：mermaid 流程图中的调用/系统动作节点，必须在对应分层文字设计、契约或 trace 中有对等条目。
13. **禁止错用 playbook 内部机制**：命中 playbook/code-pattern 时，设计必须采用其业务方接入模式；不得把框架、引擎或组件内部入口当作业务方直接调用方案。

---

> **两级自检机制说明**：Phase 3 即时自查为"局部防错"（行内），Phase 4 全量自检为"整体质量保障"（事后反思）。两级互补，缺一不可。

---

## Phase 4：自检反思（Checklist + 质量锚点 + 代码交叉验证）

### 4.1 Checklist 逐项自检

加载 `.ai-sdd/context/sdd/系统设计检查清单（design-checklist）.md`，**逐项对照当前 design 内容**（✅通过 / ❌不通过 / ⚠️部分通过）。不通过或部分通过的项，必须立即修正 design 对应段落。

### 4.2 质量锚点对照

| #   | 质量锚点       | 自查问题                                                          |
| --- | -------------- | ----------------------------------------------------------------- |
| Q1  | 决策有深度     | 每个 Dn 有理由 + 替代方案 + 拒绝原因？引用代码调研或上下文？      |
| Q2  | 接口有规格     | 对外接口有入参出参字段级定义？                                    |
| Q3  | 流程有编排     | 业务服务层关键方法有步骤化编排？引用具体方法？                    |
| Q4  | 代码有验证     | 引用的已有接口通过 Phase 2 验证？未验证的标注？                   |
| Q5  | 前后端对齐     | 前端 API 路由与后端一一对应？出入参匹配？                         |
| Q6  | 约束有来源     | 每条约束可追溯到 proposal/specs/context/design-constraints？      |
| Q7  | 风险有缓解     | 每个 Rn 有具体 Mitigation？                                       |
| Q8  | 复用清单完整   | 覆盖 Phase 2 确认的所有接口？分层列出？                           |
| Q9  | 待确认闭环     | proposal/specs 待确认项在 design 中闭环或保留？                   |
| Q10 | Non-Goals 明确 | 不实现的功能点和方案明确列出？                                    |
| Q11 | 时序图完整     | mermaid sequenceDiagram 覆盖核心流程？                            |
| Q12 | 前端有深度     | 锁定版本号？引用规范？含关键伪代码？对照原型？                    |
| Q13 | 已澄清有闭环   | 每条已澄清项有确认依据？                                          |
| Q14 | 输出有密度     | 场景、接口、数据、异常、实现义务是否互相追溯，避免口号式设计？     |
| Q15 | OUTBOUND 契约  | 涉及 OUTBOUND 时字段映射是否完整进入 design，且可直接固化到 contracts？ |
| Q16 | INBOUND 契约   | 涉及 INBOUND 时外部规范字段原名/内部读取 KEY/必填缺失处理是否完整进入 design，且已固化到 contracts？ |
| Q17 | specs 偏离声明 | 交互方式/校验时机/展示规则偏离 specs 时，是否已进入 Decisions？ |
| Q18 | 图文一致       | mermaid 调用/系统动作节点是否都有分层文字、契约或 trace 对等条目？ |
| Q19 | 业务方接入模式 | playbook/code-pattern 命中场景是否采用业务方接入骨架，而非内部实现入口？ |

对不满足的锚点，修正 design。

### 4.3 代码现实交叉验证

对照 Phase 2 调研摘要：确认详细设计中每个"复用"方法真实存在；确认可复用接口清单完整无遗漏；确认新增接口的必要性；确认编排流程中每步引用的方法真实可调用。

### 4.4 输出自检报告

按需读取 `assets/templates/design-self-check-report.md`，按其格式生成简要自检报告（不写入 design 文件）。

---

## Phase 5：交互式确认与迭代（最多 5 轮）

### 5.1 展示 design 与自检结果

向用户展示：（1）完整 design 内容；（2）自检报告摘要；（3）待确认项列表（如有）；（4）Phase 2 调研中的注意事项（如有）。

> Phase 5 中所有 ask-questions JSON 与提示文本统一定义在 `assets/templates/design-ask-questions.md`，本节按需读取并按上下文填充占位符。

### 5.2 逐项确认待确认项

若 design 中有"待确认项"，逐项使用 ask-questions 工具向用户确认。将确认结果更新到"待确认项"表格（改为"解决方案"列），并同步更新 design 正文中受影响的段落。

### 5.3 确认关键决策

若 Decisions 段中有"TODO: 待确认"，逐项确认。

### 5.4 征求整体意见

按模板 §5.4 弹出 Design 审阅。

### 5.5 迭代修正

- **"确认通过"**：进入 Phase 6。
- **"需要修改"**：接收意见 → 更新 design → 回到 Phase 4 自检 → 再次展示。
- **"重新生成"**：回到 Phase 3 重新生成（保留 Phase 2 调研结果）。

**迭代次数硬限制：最多 5 轮**。达到上限后，将当前版本落盘并提示用户手动编辑。

---

## Phase 6：落盘最终版本

### 6.1 写入 design 与 contracts 文件

将最终 design 内容写入 `openspec instructions` 返回的 `outputPath`。
在同一目录写入 `contracts.md`，只抽取当前 design 已确认的接口、OUTBOUND 字段映射、INBOUND 接收字段映射、数据、配置、前端契约和 Apply 不得改变的决策；不得从未确认项新增契约。涉及 OUTBOUND 时，`contracts.md` 必须包含字段级映射表，否则不得进入 apply。涉及 INBOUND 时，`contracts.md` 必须包含 INBOUND 接收字段映射（外部规范字段原名 / 内部读取 KEY / 必填缺失处理），否则不得进入 apply。

### 6.2 验证落盘

确认 `design.md` 与 `contracts.md` 均已正确写入，且 `contracts.md` 未以"见 design"替代正文。

### 6.3 查看 change 状态

```bash
openspec status --change "<name>"
```

### 6.4 输出最终摘要

按需读取 `assets/templates/design-summary.md`，按 design 实际段落和 scope 动态裁剪后输出。下一步推荐使用 `/ai-tasks-change {change-name}` 生成 tasks。

---

## 重要规则

1. **结构按 scope 裁剪但不可进一步删减**：裁剪后保留的段落均为必填，不可省略任何一个。即使某段内容为空也必须保留段落标题并注明原因。
2. **禁止编造接口和枚举**：引用的接口必须经 Phase 2 代码调研验证存在，或来自上下文文档明确记载。枚举值不确定时用常量占位并标注"TODO: 待确认"。
3. **决策必须有深度**：每个 Dn 必须有理由 + 至少 1 个替代方案 + 拒绝原因，须引用具体证据。
4. **入参出参必须有字段定义**：对外接口的入参出参必须展开为 Key/类型/说明 表格，不接受仅写"Map 类型"。
5. **业务服务层编排必须步骤化**：关键方法的编排流程必须分步描述（1→2→3），每步引用具体方法名。
6. **可复用接口清单不可省略**：必须在 design.md 的最后列出本次 change 可以重用的全部接口方法。
7. **代码调研不可跳过**：Phase 2 确保 design 基于代码现实而非臆断，不得省略。
8. **最多 5 轮迭代**：Phase 5 的交互式迭代总次数不超过 5 轮。
9. **时序图必填**：design 必须包含至少 1 张 mermaid sequenceDiagram 覆盖核心调用流程。
10. **已澄清/待确认双轨**：design 末尾必须同时包含"已澄清项"与"待确认项"两个表格，不得合并或省略。
11. **前端技术栈版本锁定**：前端段必须明确组件库/框架版本号，不得仅写"使用现有组件"。
12. **fullstack 同仓 CSF 通信规则**：即使 PSV 和 BSV 组件位于同一个 `type=fullstack` 仓库中，PSV→BSV 的调用仍必须走 CSF 接口，禁止直接 import 或方法级内部调用。运行时它们独立部署，跨中心调用与多仓库场景规则一致。
