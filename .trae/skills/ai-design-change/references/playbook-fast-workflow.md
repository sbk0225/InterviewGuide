# Playbook Fast Design Workflow — 快速模式

> `ai-design-change` 专用 playbook 快速模式流程。仅当有效 `sdd.design-mode=playbook` 且用户通过 `--fast` 或"快速模式"触发时加载。
> 使用本文中的任何 repo/path/scope/tool 示例前，必须先读取 `_shared/sdd-profile-runtime.md`，并从 `project-profile.yaml`、`AGENTS.md` 和当前工作区解析项目事实。

快速模式保留标准 playbook 的**设计决策方法论**（场景拆分 → playbook/code-pattern 映射 → 分层细化 → 证据驱动），去除中间产物（brief.md / draft.md）及所有跨阶段交叉对比，**单次生成正式 `design.md` + `contracts.md`**。

---

## 不可违反原则

继承 `playbook-workflow.md` 全部 13 条原则，并追加 fast 模式专用原则：

14. **内部分析不跳跃**：设计方向分析（场景拆分、playbook 命中、工程归属、复用初判）和细节设计（接口查证、字段映射、分层落点、trace）必须内部完整展开，不得因为不写中间文件就跳过。
15. **单次确认不降质量**：输出 design.md 前必须完成自检门禁；自检不合格先修正。
16. **TODO 显式化**：因单次确认而无法确定的决策点，必须在 design.md 中显式标为 TODO/待确认，不得默认为确定结论。
17. **进度可见**：长时间工具调用或复杂分析时，向用户输出阶段性进度说明。
18. **无中间文件关联**：design.md 各章节不引用 brief.md / draft.md / 内部分析阶段等中间产物；所有设计内容自洽呈现于 design.md 正文。
19. **Playbook 增强原则**：playbook/code-pattern 命中是设计的精准度加成，不是设计的前置条件。未命中或命中不完整的部分按标准证据驱动流程继续——通过 specs、API Registry、GitNexus、源码精确读取、change 专属 design-constraints、`.ai-sdd/context/system/` 的设计手册与 API 索引、前序 change 的 design.md 等多源证据补全；最终 design.md 中部分章节有 playbook 依据、部分无 playbook 依据是设计常态。证据不足按 §3.1 标"中"置信度+TODO；无 playbook 命中不得为该部分单独走"降级骨架"，也不得在 §15 待确认项中以"待 playbook 命中后回写"占位。

---

## 流程概要

1. Phase 0：选择 Change、前置校验
2. Phase 1：上下文加载（含 playbook/code-pattern）
3. Phase 2：场景分析与 Playbook 映射（设计方向，内部展开）
4. Phase 3：深度设计与证据收集（设计细节，内部展开）
5. Phase 4：生成 design.md + contracts.md
6. Phase 5：自检
7. Phase 6：展示与确认

---

## Phase 0: 选择 Change 与前置校验

1. 若用户提供 `change-name`，直接使用；否则通过 `openspec list --json` 选择。
2. 执行：

```bash
openspec status --change "<name>" --json
openspec instructions design --change "<name>" --json
```

3. 校验：
   - change 不存在：终止，引导先创建 change。
   - proposal/specs 未完成：终止，引导先完成前序产物。
   - `design.md` 已存在：询问覆盖、增量修订，或取消。
4. 读取 OpenSpec 返回的 `outputPath`。
5. 仓库/路径映射以工作区 `AGENTS.md` 和 `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 为准；与 `project-profile.yaml` 冲突时记录冲突并按工作区真实目录写 design。
6. `openspec` 返回的 `context`、`rules` 和 playbook 规则只作为生成约束，不复制进产物正文。

---

## Phase 1: 上下文加载

从 `openspec instructions design --change "<name>" --json` 提取 `stage=design`、`outputPath`、`context` 和 `scope`。`scope` 从 proposal 的 Impact 推断：仅后端 → `backend`；仅 H5 → `frontend-h5`；仅 PC → `frontend-pc`；仅共享组件库 → `components`；多端并存取并集或 `all`。`type=fullstack` 仓库同时归入 `backend` 和对应 `frontend-{frontend_type}` scope；`type=components` 归入独立 `components` scope。

按 `.ai-sdd/context/context-index.yaml` 加载：

1. 读取 `load_policy: always`。
2. 读取匹配 `stage/scope` 的 `stage-start`。
3. 加载 playbook/code-pattern 相关上下文（`on-demand` 中与 playbook、code-pattern、api-catalog 相关的条目），因为设计全程需要对照 playbook。
4. 目录型上下文先读 README/索引，再按证据需求读具体文件。
5. change 专属上下文先读 `.ai-sdd/context/changes/{change-name}/README.md`，再按需读取。

补充加载：

- `.ai-sdd/context/sdd/设计发现模板（design-brief-template）.md`
- `.ai-sdd/context/changes/{change-name}/补充设计约束（design-constraints）.md`（若存在）
- 用户显式提供或 README 命中的 change 专属数据规则、字段映射、接口协商稿、原型和补充约束

> Phase 1 不加载完整 api-drilldown 或大段源码，这些属于 Phase 3 的调研范围。

---

## Phase 2: 场景分析与 Playbook 映射（设计方向）

分析结论不单独落盘，直接用于指导 Phase 3 调研和 Phase 4 写作。简单 change（单场景、单中心、无 OUTBOUND/INBOUND、无数据库变更）可精简，但场景拆分、playbook 映射、核心流程、复用初判四个子节不可省略。本阶段只做方向判断，不涉及：完整接口签名、字段级 DDL、状态码/枚举全集、详细测试方案。

### 2.1 场景拆分

从 proposal/specs 中提取需求，拆分为独立场景。拆分标准：

- 链路不同的场景分开。
- 涉及不同 playbook/code-pattern 的场景分开。
- 涉及不同中心/层次归属的场景分开。
- 链路一致的场景可合并为场景组。

### 2.2 Playbook/Code-Pattern 映射

对每个场景：

1. 从已加载的 playbook 上下文中查找命中的设计 playbook。
2. 从已加载的 code-pattern 上下文中查找命中的代码模式。
3. 记录：场景 ID、场景名称、命中的 playbook/code-pattern、命中依据。

> **Playbook 优先**：确认命中的是业务方接入模式而非框架内部机制；若 playbook 同时描述内部机制与业务方接入方式，以 code-pattern 和 checklist 的"业务方接入模式"为准。

### 2.3 核心层次与工程归属

按场景列出实际影响设计方向的层次：UI/页面、PSV/BFF、BSV/中心 CSF、SV/DAO、数据、ET、动态配置、外部系统。从 `project-profile.yaml` 解析 repo 归属。

强制边界：

- SV 是本中心原子能力，跨中心调用走 CSF/网关/adapter。
- PSV/BFF 只做页面聚合、适配和透传，不越界实现核心主数据。
- fullstack 同仓 CSF 通信：PSV→BSV 必须走 CSF 接口，禁止直接 import 或方法级内部调用。

### 2.4 核心流程

对每个场景或场景组，用 5-10 步说明 UI → PSV → BSV/中心 → SV/DAO/DB/ET/外部系统。链路不同的场景分开写。

### 2.5 复用/新增/配置初判

- 分清 service 复用、组件复用、新开发、修改、人工配置。
- 可复用 service 与组件的具体清单见 `.ai-sdd/context/system/` 中的设计手册和 API 索引。
- 待调研点标记为 Phase 3 调研任务。

### 2.6 数据库表设计初判

- 是否涉及表/字段/索引/配置表/状态表/流水表/BO/DAO/Engine/路由。
- 是否存在跨城市、跨 center、双写、回填、迁移或历史兼容。

### 2.7 OUTBOUND/INBOUND 识别

**OUTBOUND（涉及时）**：

- 场景是否涉及对外部不可控协议的调用（HTTP/RPC/SDK/MQ/ESB/网关代发等）。
- 涉及时列出：外部协议标识、已知字段差异点、补齐责任初步判定（adapter/service/dao）。
- 完整字段级映射在 Phase 3.4 完成。

**INBOUND（涉及时）**：

- 场景是否涉及本仓库作为门面接收外部入站调用（CSF/跨中心/网关入站/工作流回调/MQ/第三方回调等）。
- 涉及时列出：外部协议标识、字段差异点、必填缺失处理策略。
- 完整字段级映射在 Phase 3.5 完成。

### 2.8 P0/P1 人类决策识别

- 只列影响设计方向的 P0/P1 问题。
- 依据不足的进入人类决策，在 design.md 的 Decisions 和待确认项中呈现。

---

## Phase 3: 深度设计与证据收集

对 Phase 2 确定的每个场景，以 playbook/code-pattern 为指导，通过工具查证补全设计细节。结论不单独落盘，直接用于 Phase 4 写作。

> 进入 Phase 3 前复核 §2.7 的 OUTBOUND/INBOUND 识别；新增场景或新发现的外部调用必须回到 §2.7 登记后再展开 §3.4/§3.5。

### 工程化要求（贯穿 Phase 3 全程）

1. **写到文件/类/方法粒度**：工具确认的写具体文件名 + 类名 + 方法；未查证的写候选落点和确认方式，不得写泛化描述。
2. **工具查证，非模板推理**：父类继承链、方法签名、CSF serviceCode、BO/DAO 路径、配置路由键必须来自 GitNexus/API Registry 调用，不得从 playbook 文字推断。工具结果 = 高置信度，纯推断 = 中置信度 + TODO。
3. **每层有具体条目**：受影响的每个层次至少一行具体内容，标注代码模式来源和 apply 遗留项。

### 3.1 证据调研

基于 Phase 2 分析，列出"已知 vs 待查"清单，按以下来源逐一查证：

- **接口**：API Registry、api-catalog、GitNexus context/query、源码精确读取
- **数据库**：database-conventions、data-ownership、data-model README、code-pattern、change 专属数据规则
- **配置/组件**：设计 playbook、code-pattern、配置表/组件类源码、GitNexus 上下文、`.ai-sdd/context/system/` 设计手册与 API 索引。

以下五点必须通过工具查证：父类继承链、方法签名、CSF serviceCode/接口名、BO/DAO/Engine 包路径、核心配置项路由键。**若 scope 包含前端（frontend-h5 / frontend-pc），增加：复用前端组件的既有 props/columns/slots/data 定义**（源码精确读取或 GitNexus context）。所有 GitNexus 调用必须指定 `repo`。无法查证的标"中"置信度并加具体 TODO。

### 3.2 场景级设计

对每个场景，按以下问题展开设计（问题 1-6 形成完整场景设计卡，问题 7-8 在涉及时完成字段级映射）：

1. **主链路**：入口 → 编排层 → 核心能力层 → 数据层分别是谁？
2. **状态/数据流转**：新增、修改、查询、回滚、幂等如何处理？
3. **复用点**：复用哪些 service/组件/配置/表/接口？为什么可以复用？
4. **新增点**：哪些必须新增？为什么不能复用？
5. **异常与边界**：接口失败、数据不存在、重复提交、跨中心/跨城市处理？
6. **apply 约束**：哪些 D-* trace 必须落成代码、配置或测试？
7. **OUTBOUND 字段映射**（条件必答）：按 §3.4 完成。
8. **INBOUND 字段映射**（条件必答）：按 §3.5 完成。

每个结论标注证据来源和置信度。无法回答的问题在 design.md 中写成 TODO/待确认项。

### 3.3 接口与复用决策

对每个场景的每个层次，确定复用/新增/修改的接口、服务、组件。已确认的写具体类名、方法名、serviceCode；待确认的写候选落点和查证路径。每条标注证据和置信度。

> 涉及跨中心调用时遵守 Phase 2.3 的边界规则；PSV→BSV 必须走 CSF，禁止直接 import。

### 3.4 OUTBOUND 字段级映射（涉及 OUTBOUND 时）

- 外部协议全部必填字段（保留外部字段原大小写/拼写）。
- 内部字段与外部字段的映射关系、转换/补齐规则和责任层。
- 协议未列字段是否发送及依据。

### 3.5 INBOUND 字段级映射（涉及 INBOUND 时）

- 外部规范字段原名（保留原大小写/拼写）。
- 内部字段或读取 key（引用本仓库字段常量类）。
- 必填字段缺失的处理策略和责任层。

### 3.6 分层开发计划

受影响的每个层次（前端 UI / PSV / BSV / 中心 SV / DAO / 规则 / 配置 / 工作流等）：

- 工作类型（add / modify / reuse-verify / config / test）。
- 工作内容（已确认的文件/方法/意图，或候选落点 + 确认方式）。
- 代码模式来源。
- TODO（apply 阶段必须确认的遗留项）。

### 3.7 数据库表、数据与配置设计

- 新增/修改表：用途、归属 center、逻辑数据源、路由 key、主键/唯一性、关键字段、状态/枚举、索引建议、数据量、迁移/回填/兼容、BO/.bo/DAO/Engine 落点和人工/DBA 配置项。
- 字段分为已确认 / 待确认；缺证据字段不得写成确定 DDL。
- 跨城市/跨 center 场景写清权威存储、副本、查询路由、写入/双写、补偿和幂等。

### 3.8 动态流程与组件决策（如有）

若涉及动态流程路由、规则组件、异步任务组件或工作流节点：

- 组件名称、职责、触发条件、输入参数来源。
- 幂等键设计、状态回写策略。
- 可重试/不可重试异常分类、人工配置提醒。

### 3.9 Implementation Trace Matrix

使用 `D-DB-*`、`D-BO-*`、`D-DAO-*`、`D-BSV-*`、`D-CSF-*`、`D-PSV-*`、`D-FE-*`、`D-TASK-*`、`D-RULE-*`、`D-CONFIG-*`、`D-TEST-*`、`D-DECISION-*` 等前缀。字段定义及 action 枚举见正式设计模板。

- 待确认项只能标 `deferred` 或条件性 `config/test`；证据不足降置信度并加 TODO。
- 覆盖实现、配置、测试、待确认和 no-code 义务。

---

## Phase 4: 生成 design.md 与 contracts.md

### 4.0 生成前准备

1. 读取 `assets/examples/design-draft-style-reference.md`：只学习格式、证据标注、置信度、切入角度和自检策略，禁止迁移样例业务事实。
2. 按需读取 `assets/templates/playbook-design-templates.md` 的 `正式设计模板（Formal Design Template）` 和 `契约模板（Contracts Template）`。本文件不复制模板正文，模板章节顺序、表格列、必填项、命名约定以模板为准。

### 4.1 生成 design.md

> 因快速模式无中间产物（brief.md / draft.md），正式 design.md 不含 `§0 Brief/Draft 继承与裁剪说明`。

按模板的 `正式设计模板` 生成 `design.md`；模板覆盖 `§1 Context` 至 `§18 Implementation Trace Matrix`，并对 `§0`、`§3`、`§4`、证据引用、待确认项、Playbook 校准记录、可复用接口方法清单、`Implementation Trace Matrix` 设有"不得删除"约束，本流程同样遵守。

流程强制的粒度与证据约束：

- 已查证落点写到文件/类/方法，未查证落点写入待确认项或 deferred trace。
- 每个分层设计能指导 tasks 拆分（owner、工作类型、输入输出、依赖、失败/幂等边界）。
- 接口签名、表字段、状态码、枚举值、组件 ID 必须有内联证据（格式 `来源类型 | 文件/接口/符号 | 置信度`）；无证据标"中"置信度并加 TODO。

### 4.2 细化打磨（写入前执行）

1. **细致度扫描**：识别所有泛化描述（如"修改相关 SV""适配接口"），能查证的补具体落点，无法查证的改写为 TODO。
2. **模板推理识别**：区分工具结果 vs playbook 文字推断，核心实现路径上的推断做 GitNexus 查询确认。
3. **置信度"中"项收口**：汇总所有标"中"的条目，检查遗漏的工具调用机会，完善 TODO 说明。
4. **分层完整性检查**：每个受影响层次是否都有具体条目。
5. **场景覆盖检查**：proposal/specs 中的所有需求场景是否均已在 design.md 中有对应设计。
6. **反向审查**：逐场景自问——
   - 开发人员只看 design.md，能否确定改哪些文件、类、方法？
   - 接口失败、数据重复、状态异常，是否说明了处理方式？
   - 是否仍有空泛动词未被补全？
   - 是否存在只列事实、没有设计决策的段落？
   - 是否存在无原因说明的复用/新增判断？
   - 是否存在 trace 写出来却无法指导任务拆分的情况？
7. **自洽性检查**：design.md 内部是否自洽——每个设计结论是否在 trace 或 contracts 中有对应条目；待确认项是否已定性（已澄清 / 非阻塞 TODO / deferred / P0/P1 阻塞）；是否出现"参考前述分析""沿用前文结论"等指向不存在文件的表述。

打磨完成后写入 `design.md`。

### 4.3 生成 contracts.md

按 `契约模板（Contracts Template）` 写入 `contracts.md`：

- 只摘录 design.md 已确认的接口、OUTBOUND/INBOUND 字段映射、数据、配置、组件、前端契约和对应 D-* trace id。
- 不从 design.md 之外新增设计结论。
- 未确认契约保留在 TODO/待确认项。
- `contracts.md` 不得以"见 design"替代正文。

---

## Phase 5: 自检

输出给用户前的最终门禁。顺序固定。

与标准 Playbook 阶段自检门禁相比：去掉"继承检查"（无中间产物）和"正式化覆盖检查"（单次生成，无 draft→design 晋级），其余检查维度不变。

### 5.1 Playbook 校准

逐场景检查 design.md 中 playbook/code-pattern 命中是否正确，主链路是否保留，裁剪/偏离是否有依据，红色定制点/开发点是否已落到接口、组件、配置、表、trace 或 no-code 结论。确认设计采用业务方接入模式而非框架内部入口。

### 5.2 证据完整性检查

接口、表、状态、枚举、组件 ID、serviceCode、配置项是否有内联证据；未查证内容是否进入 TODO/待确认。

### 5.3 Design-Checklist 横向检查

加载 `.ai-sdd/context/sdd/系统设计检查清单（design-checklist）.md`，逐项对照 design.md（✅ / ❌ / ⚠️）。不通过或部分通过的项立即修正。

### 5.4 专项一致性检查

- specs 偏离声明是否进入 Decisions
- mermaid 流程节点是否有文字/trace 对等条目
- OUTBOUND/INBOUND 字段映射是否有来源、上下文补全和跨模块约束
- playbook 命中是否采用业务方接入模式
- TODO 查证路径是否明确

### 5.5 Trace 与契约检查

- `Implementation Trace Matrix` 是否覆盖所有实现、测试、配置、待确认和 no-code 义务
- 涉及 OUTBOUND/INBOUND 时字段级映射是否同时进入 design.md 与 contracts.md
- `contracts.md` 是否只抽取 design.md 已确认内容

### 5.6 阻塞项处理

若某个场景只有口号式描述，或接口/数据/配置/异常/trace 不能互相追溯，视为自检不合格，先补充或降级为待确认。无法修正的阻塞项写入 P0/P1 人类决策或待确认项。

---

## Phase 6: 展示与确认

### 6.1 向用户展示

1. 完整 design.md 内容
2. contracts.md 内容
3. 自检摘要（Playbook 校准、证据完整性、design-checklist、Trace/Contracts）
4. 待确认项列表
5. 实际使用的 design-mode：`playbook-fast`

### 6.2 用户确认

按需读取 `assets/templates/design-ask-questions.md`，弹出确认选项：

- **"确认通过"**：design.md + contracts.md 作为正式设计，后续可进入 tasks/apply
- **"需要修改"**：接收意见 → 按意见类型更新 design.md/contracts.md（内容细化→§4.2 重打磨；分层/接口错误→回到 §3 重新设计）→ Phase 5 自检 → 再次展示
- **"重新生成"**：回到 Phase 2 重新分析（保留 Phase 1 上下文加载结果）。注意此操作代价较高，会丢失 Phase 3 证据收集结果；一般优先选择"需要修改"做定向修正

迭代次数硬限制：最多 3 轮（低于标准模式的 5 轮，因为 fast 单次生成迭代代价更高，3 轮仍未通过应转人工编辑）。达到上限后落盘当前版本并提示用户手动编辑。

### 6.3 输出最终摘要

按需读取 `assets/templates/design-summary.md`，按 design 实际段落和 scope 动态裁剪后输出。下一步推荐使用 `/ai-tasks-change {change-name}` 生成 tasks。
