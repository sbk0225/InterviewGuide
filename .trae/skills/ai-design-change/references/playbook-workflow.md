# Playbook Design Workflow — 三步闸口式设计

> `ai-design-change` 专用 playbook 模式流程。仅当有效 `sdd.design-mode=playbook` 时加载。使用本文中的任何 repo/path/scope/tool 示例前，必须先读取 `_shared/sdd-profile-runtime.md`，并从 `project-profile.yaml`、`AGENTS.md` 和当前工作区解析项目事实。本文保留的硬编码 repo 名只作为示例，不是权威来源。

按 `design-brief.md -> design-draft.md -> design.md + contracts.md` 三步生成 OpenSpec design。核心原则是：**先用 playbook 校准场景设计，再用证据补足无法由 playbook 确定的事实**。

---

## 三步产物与闸口

| 步骤 | 主产物 | 作用 | 闸口 |
| --- | --- | --- | --- |
| Step 1 | `design-brief.md` | 核心设计方向、场景拆分、playbook 命中、P0/P1 人类决策点 | brief 通过 playbook 优先自检并经用户确认后，才能进入 draft |
| Step 2 | `design-draft.md` | 细化接口、层次工作、表/配置、代码模式、候选 `D-*` trace；证据内联标注 | draft 通过 playbook 优先自检并经用户确认后，才能进入正式 design |
| Step 3 | `design.md` + `contracts.md` | OpenSpec 正式设计、稳定 `Implementation Trace Matrix`、编码期只读契约 | 只能基于已确认 draft 生成；自检不合格先修正 |

## 流程概要

1. Phase 0/1：确认 change、读取 OpenSpec 指令和最小上下文。
2. Step 1：生成 `design-brief.md`，只定方向、场景、P0/P1 决策和 OUTBOUND/INBOUND 初判。
3. Step 2：基于已确认 brief 生成 `design-draft.md`，补证据、接口、字段、落点、候选 trace；涉及 OUTBOUND 时必须形成字段级映射；涉及 INBOUND 时必须形成字段级接收契约。
4. Step 3：基于已确认 draft 固化 `design.md` + `contracts.md`；后续 tasks/apply 只能引用正式 design/contracts。
5. 每个闸口输出前先自检；自检未通过先修正，阻塞项未解决不得进入下一步。

强制规则：

- 简单场景也走三步，只是 brief/draft 可以很短。
- 每一步必须读取前一步产物；前一步不存在或未确认时停止。
- 每一步输出前必须执行“阶段自检门禁”；自检不合格时先修正，不交付未通过自检的产物。
- 每一步完成后只输出本步文件和审核摘要，等待用户确认或修改意见。
- 禁止一次性同时生成 `design-brief.md`、`design-draft.md` 和 `design.md`。
- `design-draft.md` 不得作为 tasks/apply 的正式输入。
- `D-*` trace id 只能在 draft 中试编、正式 design 中定稿；tasks/apply 只能引用正式 design 的 `D-*`。

---

## 设计深度与风格校准

- Step 2 和 Step 3 生成前必须读取 `assets/examples/design-draft-style-reference.md`；只学习证据标注、置信度、切入角度、细致程度和自检策略，不得复用样例中的业务事实、命名、接口、表、数字或结论。
- 典型多场景 change 的经验体量：`design-brief.md` 约 150-220 行，`design-draft.md` 约 350-500 行，正式 `design.md` 约 800-1200 行。行数是深度校准信号，不是硬指标；简单需求可短，复杂需求可长。
- 防浅层规则：每个场景至少回答“命中/偏离哪个 playbook、涉及哪些层、复用还是新增、数据/配置如何落点、异常/补偿边界、证据与置信度、候选 trace”。答不全时先补调研或降级为 TODO/待确认。
- 正式 design 的深度不得低于 draft：draft 中已确认的接口、字段、配置、组件和 trace 必须在正式 design 中有归属章节或明确裁剪说明。

---

## 不可违反原则

1. **Playbook 优先**：playbook 只作用于命中的场景或场景片段，不作为整份 design 模板；多场景 change 必须逐场景说明命中、裁剪和偏离。
2. **分阶段调研原则**：
   - **Brief 阶段（克制）**：只查方向性决策必需的上下文，不做接口签名、字段细节、继承链的深度调研。
   - **Draft 阶段（主动工程化）**：每个 playbook 命中场景的核心实现点（关键类路径、父类继承链、方法签名、接口 serviceCode、核心配置路由）**必须通过工具实证，不得仅凭 playbook 模板结构推理具体事实**；工具确认=高置信度，纯推断=中置信度并强制加 TODO，无法工具查证的同样保留"中"并完善 TODO 说明。
   - **避免反推**：偶然读到的代码细节不得作为推翻 playbook 主链路的依据；工具调研的目的是补充事实，而非重新设计方向。
3. **证据驱动**：接口、表、字段、枚举、组件 ID、配置项、代码路径必须有来源。证据不足时写“待确认/倾向判断”，不得补成确定结论。
4. **上下文最小加载**：brief 阶段只加载方向判断必需上下文；draft/design 再按 brief 调研重点定向加载具体 playbook、api-drilldown、GitNexus 结果和源码片段。
5. **分层与中心边界**：SV 是本中心原子能力；跨中心调用走 CSF/网关/adapter。PSV/BFF 只做页面聚合、适配和透传，不越界实现核心主数据。
6. **fullstack 同仓 CSF 通信**：即使 PSV 和 BSV 组件位于同一个 `type=fullstack` 仓库中，PSV→BSV 的调用仍必须走 CSF 接口，禁止直接 import 或方法级内部调用。运行时它们独立部署，center 间调用规则与多仓库场景一致。
7. **复用粒度清晰**：业务公共聚合服务、入口编排服务、调度/触发框架服务等 service 可复用，不等于其下属的规则组件、拆单组件、处理组件、前置/参数补全组件等都可复用；组件级工作必须逐项查证。可复用 service 与组件的具体清单见 `.ai-sdd/context/system/` 中的设计手册和 API 索引。
8. **数据与配置进入 design**：涉及新增/修改表、字段、索引、配置表、状态表、流水表、BO/DAO/Engine、分中心路由或动态配置时，brief 做初判，draft 做草案，正式 design/contracts 固化已确认契约。
9. **Trace 与契约稳定**：正式 design 必须输出 `Implementation Trace Matrix`；`contracts.md` 只摘录正式 design 已确认内容，不从 draft 新增结论。
10. **项目 checklist 是细则来源**：流程图/文字一致性、specs 偏离、外部接口数据流、TODO 查证路径、playbook 业务方接入模式等细项以项目 `.ai-sdd/context/sdd/系统设计检查清单（design-checklist）.md` 为准；skill 只保留强制加载和执行顺序。
11. **Playbook/code-pattern 共同校准**：playbook 给业务主链路，code-pattern 给业务方落地骨架；二者冲突或 playbook 同时描述内部机制与业务方接入方式时，以 code-pattern 和 checklist 的“业务方接入模式”为准，禁止把框架/引擎内部入口设计成业务方直接调用方案。
12. **阶段自检门禁**：自检顺序固定为 playbook/code-pattern 校准 -> 继承与证据检查 -> design-checklist 横向检查 -> Trace/Contracts 检查。playbook 校准是最重要的检查，`design-checklist` 不能替代它。
13. **结论先行**：每个核心设计节必须先写设计结论，再按"依据（≤3 条）→ 取舍 → 落点（repo/layer/class/method/table/config）→ 风险"顺序展开；禁止先堆大量证据再给模糊结论。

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
   - 用户要求 brief 但 `design-brief.md` 已存在且已通过用户确认：询问覆盖、增量修订或仅刷新 playbook 命中检查；不得默默覆盖。
   - 用户要求 brief 但 `design-brief.md` 已存在但未通过用户确认：直接进入 Step 1 重新生成（覆盖），但提示用户旧版本将被替换。
   - 用户要求 draft 但 `design-brief.md` 不存在：停止，先生成 brief。
   - 用户要求 draft 但 `design-brief.md` 已存在但未通过用户确认：停止，先完成 brief 确认。
   - 用户要求正式 design 但 `design-draft.md` 不存在：停止，先生成 draft。
   - `design.md` 已存在：询问覆盖、增量修订，或仅刷新 `contracts.md`。
4. 读取 OpenSpec 返回的 `outputPath`，正式设计默认写入该 `design.md`。
5. 仓库/路径映射以工作区 `AGENTS.md` 和 `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 为准；与 `project-profile.yaml` 冲突时记录冲突并按当前工作区真实目录写 design。
6. `openspec` 返回的 `context`、`rules` 和 playbook 规则只作为生成约束，不复制进产物正文。

---

## Phase 1: 上下文加载

从 `openspec instructions design --change "<name>" --json` 提取 `stage=design`、`outputPath`、`context` 和 `scope`。`scope` 从 proposal 的 Impact 推断：

- 仅后端：`backend`
- 仅 H5：`frontend-h5`
- 仅 PC：`frontend-pc`
- 仅共享组件库：`components`
- 多端并存：取并集或标记 `all`；`all` 只表示适用所有 scope，不表示始终加载。
- **fullstack 仓库多 scope 派生**：`repositories[].type=fullstack` 的仓库同时归入 `backend` scope 和 `frontend-{frontend_type}` scope（`frontend_type` 取自该仓库的 `frontend_type` 字段，值为 `h5` 或 `pc`）。当 Impact 涉及 fullstack 仓库时，scope 至少包含 backend + 对应 frontend scope，设计必须同时覆盖后端和前端段落。fullstack 仓库整体为单个 GitNexus repo（不按 PSV/BSV 分别建索引）。
- **components 仓库**：`repositories[].type=components` 归入独立 `components` scope；通过构建期依赖被引用，不经 CSF/HTTP。变更时 Impact 须列出消费方。

按 `.ai-sdd/context/context-index.yaml` 最小加载：

1. 读取 `load_policy: always`。
2. 读取匹配 `stage/scope` 的 `stage-start`。
3. `on-demand` 仅在设计决策、接口查证、数据归属、playbook 命中或候选探索需要时加载。
4. 目录型上下文先读 README/索引，再按证据需求读具体文件。
5. change 专属上下文先读 `.ai-sdd/context/changes/{change-name}/README.md`，再按需读取具体文件。

补充加载：

- `.ai-sdd/context/sdd/设计发现模板（design-brief-template）.md`
- `.ai-sdd/context/changes/{change-name}/补充设计约束（design-constraints）.md`（若存在）
- 用户显式提供或 README 命中的 change 专属数据规则、字段映射、接口协商稿、原型和补充约束

禁止为了 brief 全量加载 api-drilldown 或大段源码。

---

## Step 1: 生成 `design-brief.md`

目标：`design-brief.md` 只写核心设计决策和 P0/P1 人类决策点；典型多场景需求建议 200 行，简单 change 可更短。

必须包含：

1. **需求场景与 Playbook 映射**
   - 场景 ID、场景名称、命中的 playbook/code-pattern。
   - 未命中 playbook 时，说明采用何种轻量设计方式。
2. **核心层次与工程归属**
   - 按场景列 UI/页面、PSV/BFF、BSV/中心 CSF、SV/DAO、数据、ET、动态配置、外部系统中实际影响设计方向的层次。
3. **核心流程**
   - 用 5-10 步说明 UI -> PSV -> BSV/中心 -> SV/DAO/DB/ET/外部系统。
   - 链路不同的场景分开写；链路一致的场景可合并为场景组。
4. **复用/新增/配置判断**
   - 分清 service 复用、组件复用、新开发、修改、人工配置和 draft 待调研点。
5. **数据库表设计初判**
   - 是否涉及表/字段/索引/配置表/状态表/流水表/BO/DAO/Engine/路由。
   - 是否存在跨城市、跨 center、双写、回填、迁移或历史兼容。
6. **Playbook 校准与 Brief 自检**
   - 逐场景说明已对齐、已裁剪/偏离、依据和待确认项。
   - 核心判断必须有依据；依据不足进入人类决策。
7. **需要人类决策的问题**
   - 只列影响设计方向的 P0/P1 问题。

不应包含：完整接口签名、字段级 DDL、状态码/枚举全集、大量上下文加载计划、完整测试方案、各中心详细实现步骤。

8. **OUTBOUND 外部协议映射（条件必含 — 涉及 OUTBOUND 调用时）**：
   - 触发条件：场景涉及 OUTBOUND 调用（对当前仓库不可控的外部协议：HTTP/RPC/SDK/MQ/ESB/网关代发等任一形式）。不涉及 OUTBOUND 的场景跳过本节。
   - 涉及 OUTBOUND 时，brief 必须额外列出：
     - 外部协议标识（协议名/接口代码/版本，例如 `"OUTBOUND-<vendor>-<code>@<version>"` 占位格式，由具体项目填入真实标识）。
     - 已知"内部字段名 ↔ 外部协议字段名"差异点（如大小写、必填项差异）。
     - "由内层 X 补齐"的初步责任判定（adapter / service / dao）。
   - brief 阶段不必列出完整字段表；字段级映射在 draft §"接口与复用决策"中固化。

8-B. **INBOUND 入站协议映射（条件必含 — 涉及 INBOUND 时）**：与 §8 对称：触发条件为场景涉及本仓库作为接口门面或业务服务接收外部系统入站调用（CSF/跨中心调用 / 网关入站 / 工作流回调 / MQ 入站 / 第三方回调等任一形式）；brief 须额外列出外部协议标识、外部规范字段原名 ↔ 内部字段或读取 key 差异点、必填缺失处理策略（项目定义的业务异常或失败响应）；字段级映射在 draft §"接口与复用决策"中固化。不涉及 INBOUND 的场景跳过本节。

写入：

```text
openspec/changes/{change-name}/design-brief.md
```

完成前执行阶段自检；输出场景/playbook 命中、工程归属、复用/新增/配置判断、人类决策点和自检摘要后，等待用户确认。

---

## Step 2: 生成 `design-draft.md`

进入条件：

- `design-brief.md` 已存在。
- 用户确认 brief 方向，或明确要求“基于当前 brief 继续 draft”。
- 必须先读取 `design-brief.md`，不得从 proposal/specs 直接跳到 draft。

证据调研边界（Draft 阶段）：

- 先按 brief 的 playbook 校准结果列出"已知事实 vs 待查事实"清单。
- **主动调研要求**：以下实现点必须通过工具查证，不得从 playbook 模板文字推断：
  - 复用或新增类的父类继承链（GitNexus context）
  - 被复用方法的签名（参数列表/返回类型，GitNexus context 或源码精确读取）
  - CSF serviceCode/接口名（GitNexus query 或 API Registry）
  - 数据库 BO/.bo/DAO/Engine 的包路径（GitNexus query）
  - 核心配置项路由键（playbook 上下文 + GitNexus 确认）
  - **若 scope 包含前端（frontend-h5 / frontend-pc）**：
    - 复用前端组件的既有 props/columns/slots/data 定义（源码精确读取或 GitNexus context）——用于回答"复用组件改字段"vs"新增组件"，防止"修改展示字段"变成泛化描述
- 确实无法通过工具查证的结论，标"中"置信度并加具体 TODO（说明"apply 阶段需确认 X"）。
- 工具不可用或索引缺失时，写明不可用原因，保留候选落点并降低置信度；不得为了满足粒度要求编造文件、类、方法或 serviceCode。
- 所有 GitNexus 调用必须指定 `repo`；源码只读必要文件和行段，不用相似命名推断签名。

常见调研来源：

1. 数据库命中：`database-conventions`、`data-ownership`、data-model README/表字典、命中的 code-pattern、change 专属数据规则。
2. 接口命中：API Registry、api-catalog、api-drilldown、GitNexus、源码精确读取。
3. 配置/组件命中：设计 playbook、code-pattern、配置表/组件类源码和必要的 GitNexus 上下文。

证据以内联来源写入 draft/design，格式：`来源类型 | 文件/接口/符号 | 置信度`。默认不生成独立 `evidence-matrix.md`；用户明确要求或证据量过大时才额外生成。

进入本步骤时，**先读取 `assets/examples/design-draft-style-reference.md`**，只学习证据标注、置信度分级、brief 裁剪方式、逐场景逐层次展开和专项自检策略。

> ⚠️ **风格参考禁令**：上述文件中的所有业务内容（业务场景、类名、接口名、仓库名、表名、字段名、决策结论）**与当前 change 完全无关，禁止引用**。当前 change 的所有决策必须来自当前 change 的 brief、context 文档和工具调用结果。

**Draft 前置推导（强制，展开接口/表/类/方法细化前完成）：**

为每个核心场景输出设计推导卡片（3-5 条）：

| 场景 | 已确认事实 | 形成的约束 | 设计选择（含"为何不选其他方案"） | 影响范围 | 风险/TODO |
| --- | --- | --- | --- | --- | --- |

并确认每个核心场景均能回答以下 6 个深度问题；无法回答的问题必须在对应章节写成具体 TODO/待确认项，已确认部分继续细化，不得用空泛描述替代设计：

1. **主链路**：入口 → 编排层 → 核心能力层 → 数据层分别是谁？
2. **状态/数据流转**：新增、修改、查询、回滚、幂等如何处理？
3. **复用点**：复用哪些 service/组件/配置/表/接口？为什么可以复用？
4. **新增点**：哪些必须新增？为什么不能复用？
5. **异常与边界**：接口失败、数据不存在、重复提交、跨中心/跨城市如何处理？
6. **apply 约束**：哪些 D-* trace 必须落成代码、配置或测试？
6.5. **OUTBOUND 外部协议字段级映射（条件必答 — 涉及 OUTBOUND 时）**：不涉及 OUTBOUND 的场景跳过本问题；涉及 OUTBOUND 调用的场景必须回答：
   - 外部协议文档明确列出的全部必填字段是什么（按字段名原样保留外部协议的大小写/拼写）？
   - 内部 Map/Bean 字段与外部协议 body key 之间的字段名/类型/必填差异如何映射？
   - 对外部协议文档未列出的字段，编码时是否会发送（避免多余字段被外部拒收）？
   - 由哪一层（adapter / service / dao）负责补齐外部必填但内部不存在的字段（如 orderId、timestamp）？

6.5-B. **INBOUND 入站协议字段级映射（条件必答 — 涉及 INBOUND 时）**：与 §6.5 对称：不涉及 INBOUND 的场景跳过本问题；涉及 INBOUND 接收的场景必须回答：外部协议文档明确列出的全部必填字段是什么（保留外部原大小写/拼写）；内部字段或读取 key 与外部规范字段名的字段名/类型/必填差异如何映射（按项目常量/字段定义约束引用，禁裸字符串散落、禁自动转大写/多 key 回退等副作用方法）；必填字段缺失由哪一层（入口适配层 / BSV / SV / 其他项目定义层次）以及何种失败语义处理。

推导卡片内联在 draft §1.4，不需独立文件。

然后按需读取 `assets/templates/playbook-design-templates.md` 的 `草稿模板（Draft Template）`。`design-draft.md` 必须覆盖：

- brief 继承与裁剪。
- 场景级细化。
- 接口与复用决策。
- OUTBOUND 外部协议字段级映射（涉及 OUTBOUND 时）。
- INBOUND 入站协议字段级映射（涉及 INBOUND 时）。
- 分层开发草案。
- 数据库表、数据与配置草案。
- 动态流程与组件决策（如有）。
- 人类决策问题。
- 候选 `Implementation Trace Matrix`。
- 正式 design 生成指令。
- Draft 自检。

草稿展开粒度：

- 场景级细化不要只写“调用某接口/复用某流程”，必须写到层次落点、关键方法/接口、关键字段或配置、主流程步骤、异常/补偿边界和证据置信度。
- 数据库与配置草案应区分已确认和待确认；字段缺证据时不得写成确定 DDL。
- 候选 trace 要覆盖实现、配置、测试、待确认和 no-code 义务；不能只覆盖代码新增项。


**场景细化深度与工程化要求（强制）：**

1. **场景级细化：能查证则写到文件/类/方法粒度。**
   - 已经工具确认的核心实现点，必须写具体文件名 + 类名 + 方法/改动点。
   - 暂未查证的实现点，写候选 repo/layer/symbol、确认方式和 TODO；不得写成确定结论，也不得只写"修改 PSV 接入层""适配接口"这类泛化描述。
   - 每行均需标注 `证据来源 | 置信度`；无证据则置信度只能为"中"或"低"。

2. **工程化调研：工具查证，而非模板推理。**
   - 场景设计中涉及"父类继承链""接口方法签名""CSF serviceCode""数据库 BO/DAO 路径""核心配置项路由"的结论，必须来自 GitNexus/API Registry 工具调用，不得从 playbook 文字或类名命名惯例直接推断。
   - 工具调用结果才能标"高"置信度；纯推断一律标"中"并加 TODO。

3. **分层开发草案：每个改动层次均有具体条目。**
   - 受影响的每个层次（前端 UI/PSV/BSV/中心 SV/DAO/规则/配置/工作流等）必须至少有一行具体条目；
   - "工作内容"列须写明已确认的文件/方法/意图，或候选落点 + 确认方式；"代码模式"列须有 playbook/code-pattern 来源；"TODO"列须列明 apply 阶段必须确认的遗留项。

候选 trace 规则：

- 使用 `D-DB-*`、`D-BO-*`、`D-DAO-*`、`D-BSV-*`、`D-CSF-*`、`D-PSV-*`、`D-FE-*`、`D-TASK-*`、`D-RULE-*`、`D-CONFIG-*`、`D-TEST-*`、`D-DECISION-*` 等前缀。
- `action` 只能取 `add` / `modify` / `reuse-verify` / `config` / `test` / `deferred` / `no-code`。
- 待确认项只能标 `deferred` 或条件性 `config/test`。
- 每条 trace 必须有来源章节和证据；证据不足时写 `TODO: 待确认` 并降低置信度。

数据库草案要求：

- 新增/修改表列出用途、归属 center、逻辑数据源、路由 key、主键/唯一性、关键字段、状态/枚举、索引建议、数据量、迁移/回填/兼容、BO/.bo/DAO/Engine 落点和人工/DBA 配置项。
- 字段可分为 `已确认` / `待确认`；缺证据字段不得写成确定 DDL。
- 跨城市/跨 center 场景写清权威存储、副本、查询路由、写入/双写、补偿和幂等。

初稿完成后，**执行细化打磨（Refinement Pass）**，在阶段自检之前逐项完成：

1. **细致度扫描**：逐场景检查设计表格，识别所有泛化描述（如"修改相关 SV""适配接口""增加支持"）——这些是未完成的设计。对每处泛化描述：
   - 能工具查证的：调用 GitNexus/API Registry 补具体文件+类+方法落点，升级置信度。
   - 无法工具查证的：改写为"apply 阶段确认 [具体描述]"格式的 TODO，不允许保留裸泛化描述。

2. **模板推理识别**：找出所有未经工具验证就写入的方法名/类名/包路径/serviceCode——区分标准是"来自工具结果"vs"来自 playbook 文字或命名惯例推断"。对核心实现路径上（BSV 核心类、关键父类继承链、核心 CSF 接口名）的每处模板推理，做一次精准 GitNexus 查询；能确认则升级置信度和证据；确认失败则保留"中"并更新 TODO。

3. **置信度"中"项专项收口**：汇总所有标"中"的条目，检查是否有遗漏的工具调用机会；对于因工具查询受限而保留"中"的条目，完善 TODO 说明（需要在 apply 阶段确认什么、如何确认）。

4. **分层完整性检查**：每个受影响层次是否都有具体条目；同一层次内"待 apply 确认"超过 3 条时，补充说明是否可以提前缩减不确定性，或说明为何必须推迟。

5. **brief 对齐核查**：brief 中所有场景和人类决策（D-*）是否均已在 draft 各章节有具体细化；缺对应细化的场景补充轻量设计说明或标为 deferred。

6. **反向审查（Reverse Review Pass）**：逐场景自问——
   - 开发人员只看本 draft，能否确定改哪些文件、类、方法？
   - 接口失败、数据重复、状态异常，是否说明了处理方式？
   - 是否仍有"适配、支持、改造、对接、处理"等空泛动词未被补全？
   - 是否存在只列事实、没有设计决策的段落？
   - 是否存在无原因说明的复用/新增判断？
   - 是否存在 trace 写出来却无法指导任务拆分的情况？
   发现问题必须补充设计；确实需要 apply 阶段才能确认的保留 TODO，其余不得以"待确认"代替设计。

打磨完成后，再执行阶段自检门禁；输出 draft 审核摘要和自检摘要后，等待用户确认。

---

## Step 3: 生成正式 `design.md` 与 `contracts.md`

进入条件：

- `design-brief.md` 和 `design-draft.md` 均存在。
- 用户确认 draft 可晋级正式 design。
- 阻塞级待确认项已解决；未解决项必须标注非阻塞并写明影响。

定位：正式 `design.md` 是基于已确认 draft 的进一步确认、细化和定稿，不是 draft 摘要。正式 `design.md` 与 `contracts.md` 生成后，后续 tasks/apply/编码只能引用它们；`design-brief.md` 与 `design-draft.md` 只保留为审计来源。

正式 design 输入：

1. 已确认的 `design-brief.md`：场景拆分、playbook 命中、中心/层次归属、人类决策结论。
2. 已确认的 `design-draft.md`：接口与复用、分层工作、数据库表设计、配置/组件、待确认项、正式 design 生成指令。
3. `assets/templates/playbook-design-templates.md` 的 `正式设计模板（Formal Design Template）`。

正式化处理（Formalization Pass）：

1. 逐条读取 draft 的场景级细化、接口与复用、OUTBOUND 字段映射、INBOUND 入站接收契约、分层开发、数据库/配置、动态流程、人类决策、候选 trace 和正式 design 生成指令。
2. 对每个 draft 已确认结论，必须选择一种处理：写入正式章节、写入 contracts、写入正式 trace、或在 §0 说明裁剪原因。禁止静默遗漏。
3. 对每个待确认项，必须定性为已澄清、非阻塞 TODO、deferred trace，或 P0/P1 阻塞项；P0/P1 未解决时停止正式化。
4. 将候选 `D-*` trace 定稿为稳定 ID，并反向检查每个实现相关结论是否至少被一个 trace、contracts 条目或 no-code 结论覆盖。
5. 正式设计不得写“参考 draft”“沿用 draft”来替代正文；已确认的接口、数据、配置、组件、异常和测试义务必须在正式 design/contracts 中自洽呈现。
6. 若正式化时发现新证据会推翻 draft 已确认方向，先写入 §0 的差异说明并请求用户确认；只能在不改变设计方向时直接细化。
7. 执行专项一致性闸口：加载 `design-checklist`，重点检查 specs 偏离是否进 Decisions、mermaid 流程节点是否有文字/trace 对等条目、外部接口是否有字段来源/上下文补全/跨模块约束、playbook 命中是否采用业务方接入模式；任一不通过必须先修正文档。

正式 `design.md` 必须保留：

- `Brief/Draft 继承与裁剪说明`
- `场景清单与 Playbook 映射`
- `Decisions`
- 证据引用
- 待确认项
- `Playbook 校准记录`
- 可复用接口方法清单
- `Implementation Trace Matrix`

正式 design 展开粒度：

- 每个 Decision 必须包含结论、理由、替代方案、拒绝原因、证据和影响范围。
- 每个场景必须有端到端流程、分层详细设计、接口/数据/配置/异常/测试义务，并与 trace 对齐。
- 涉及 OUTBOUND 的场景必须在正式 design 的接口与契约章节固化字段级映射表，保留外部字段原大小写/拼写、内部字段来源、补齐/转换规则、责任层和是否发送。
- 涉及 INBOUND 的场景必须在正式 design 的接口与契约章节固化字段级映射表（外部规范字段原名 / 内部读取 KEY 引用本仓库字段常量类 / 必填缺失处理责任层），保留外部字段原大小写/拼写。
- 每个分层详细设计必须能指导 tasks 拆分：写清 owner、工作类型、输入输出、依赖、失败/幂等边界；已查证落点写到文件/类/方法，未查证落点只能写入待确认项或 deferred trace，并说明候选项与确认方式，不得进入已确认契约。
- `contracts.md` 只抽取已确认契约；若正式 design 因证据不足裁剪 draft 结论，必须在继承与裁剪说明中写明。

正式 `Implementation Trace Matrix` 要求：

| 字段 | 要求 |
|---|---|
| `id` | 稳定 `D-*`，同一 change 内唯一 |
| `source` | design 章节、Decision ID、contracts 章节或明确的人类决策 |
| `obligation` | 一句话说明必须实现、验证、配置、确认或 no-code 的义务 |
| `owner` | repo + layer/center；fullstack 仓库用 `repo-name[PSV]` 或 `repo-name[BSV]` 标注模块归属；未知时写 `TODO: 待确认` |
| `action` | `add` / `modify` / `reuse-verify` / `config` / `test` / `deferred` / `no-code` |
| `evidence` | 内联来源 |
| `confidence` | 高 / 中 / 低 |
| `task hint` | 建议任务组，不写具体代码实现步骤 |

证据引用规则：

- draft 中无证据的接口签名、表字段、状态码、枚举值、组件 ID，不得写入正式 design。
- 正式 design 与 brief/draft 不一致时，必须在“Brief/Draft 继承与裁剪说明”中解释原因和证据。
- 未确认字段保留在待确认项，不进入已确认数据契约。
- draft 中已确认且影响实现的结论，若未进入正式 design/contracts/trace，视为自检不合格。

Contracts：

- 正式 `design.md` 完成后，按 `契约模板（Contracts Template）` 写入 `contracts.md`。
- `contracts.md` 只摘录正式 design 已确认的接口、OUTBOUND 字段映射、INBOUND 接收字段映射、数据、配置、组件、前端契约和对应 `D-*` trace id；涉及 INBOUND 时 `contracts.md` 必须包含 INBOUND 接收字段映射，否则不得进入 apply。
- 不从 draft 新增设计结论；未确认契约保留在 TODO/待确认项。

完成前执行阶段自检；完成后向用户展示正式 design、contracts、playbook 校准、design-checklist、Trace/Contracts 的自检摘要。

---

## 阶段自检门禁

自检是每个闸口输出前的门禁，顺序固定：

1. **Playbook 校准优先**：逐场景检查 playbook/code-pattern 命中是否正确，主链路是否保留，裁剪/偏离是否有依据，红色定制点/开发点是否落到接口、组件、配置、表、trace 或 no-code 结论。
2. **继承与证据检查**：检查当前步骤是否继承前一步产物；接口、表、状态、枚举、组件 ID、serviceCode、配置项是否有内联证据；未查证内容是否进入 TODO/待确认。
3. **阶段通用检查**：正式 design 输出前加载 `.ai-sdd/context/sdd/系统设计检查清单（design-checklist）.md`，检查分层、接口、数据、前后端交互、安全、异常、后台任务和待确认项。
4. **专项一致性检查**：按 `design-checklist` 检查 specs 偏离声明、mermaid/文字/trace 对齐、外部接口数据流闭环、TODO 查证路径和 playbook 业务方接入模式。
5. **正式化覆盖检查**：对照 draft 检查每个已确认设计点是否进入正式 design、contracts、trace 或 §0 裁剪说明。
6. **Trace 与契约检查**：正式 design 检查 `Implementation Trace Matrix` 是否覆盖所有实现、测试、配置、待确认和 no-code 义务；涉及 OUTBOUND 时检查字段级映射是否同时进入正式 design 与 `contracts.md`；涉及 INBOUND 时同步检查 INBOUND 接收字段映射是否同时进入正式 design 与 `contracts.md`；`contracts.md` 是否只抽取正式 design 已确认内容。

若某个场景只有口号式描述，或接口/数据/配置/异常/trace 不能互相追溯，视为阶段自检不合格，必须先补充或降级为待确认。

输出要求：

- `design-brief.md`：必须有“Playbook 校准与 Brief 自检”内容或在审核摘要中明确列出自检结论。
- `design-draft.md`：必须有“Draft 自检”章节，至少覆盖 playbook 校准、brief 继承、证据完整性、候选 trace 覆盖。
- `design.md`：必须有“Playbook 校准记录”；最终审核摘要必须给出 design-checklist 与 trace/contracts 自检结论。
- 自检发现阻塞项时，先修正文档；无法修正的，写入 P0/P1 人类决策或待确认项，并停止推进下一闸口。
