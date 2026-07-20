# Direct Mode Tasks Workflow

> `ai-tasks-change` 直接（direct）模式流程。仅当 `sdd.design-mode=direct`（含默认值、`legacy`）时加载。
> 使用本文中的任何 repo / path / scope / 工具示例前，必须先读取 `_shared/sdd-profile-runtime.md`，并从 `project-profile.yaml`、`AGENTS.md` 和当前工作区解析项目事实；运行时读取 `architecture.backend_layers[]`、`repositories[]`，以及 `scopes[]`（profile 未显式声明时按 `repositories[].type` 派生；`type=fullstack` 的仓库同时归入 backend scope 和 `frontend-{frontend_type}` scope；`type=components` 归入独立 components scope），**禁止写死 BSV/PSV 仓库名、Phase 仓库归属或前端仓库名**。

## 模板与上下文文件

模板按需读取，不要把正文复制到上下文里：

| 模板 | 用途 |
|------|------|
| `assets/templates/direct-tasks-output-template.md` | Phase 3.0 输出骨架；按 scope 动态裁剪任务 Phase |
| `assets/templates/tasks-trace-and-output.md` | Phase 2.6 Trace Matrix 模板；Phase 3.0.2 任务项格式；Phase 4.3 Design Drift Report 模板 |
| `assets/templates/tasks-ask-questions.md` | Phase 5/6.4 ask-questions JSON 与用户提示文本 |
| `assets/templates/tasks-summary.md` | Phase 6.5 完成摘要 |

上下文文件（`on-demand` 读取）：

| 文件 | 用途 |
|------|------|
| `.ai-sdd/context/sdd/开发任务分解清单（task-checklist）.md` | Phase 4.1 Task Checklist 逐项对照 |
| `.ai-sdd/context/sdd/测试阶段规范（testing-phases）.md` | 段 T-A Mock 单元测试任务生成格式 |

---

## 全流程概览

```
输入 change-name（或交互式选择）
    │
    ▼
Phase 1: 确认 change 与上下文加载
    │
    ▼
Phase 2: Design 分解分析（系统化提取实现点）
    │
    ▼
Phase 3: 分段生成 tasks（强化骨架填充 + 逐 Phase 即时自查）
    │
    ▼
Phase 4: 自检反思（Task Checklist + 质量锚点 + Design 双向追踪）
    │
    ▼
Phase 5: 交互式确认与迭代（最多 5 轮）
    │
    ▼
Phase 6: 落盘 + 触发 ai-pre-code-review
    │
    ▼
完成 — 输出摘要与下一步建议
```

---

## 详细步骤

### Phase 1: 确认 change 与上下文加载

#### 1.1 确认目标 change

**若用户提供了 change-name**，直接使用。

**若未提供**，运行 `openspec list --json` 获取可用 change 列表，使用 ask-questions 工具让用户选择。展示最近修改的 3-4 个 change，标注状态和 schema。

**标注推荐**：选择 design 已完成但 tasks 尚未完成的 change 为推荐项。

#### 1.2 前置校验

```bash
openspec status --change "<name>" --json
```

解析 JSON，检查 `artifacts` 数组中各 artifact 的状态：

- **若 change 不存在**：终止并提示：

  ```
  ❌ Change "<name>" 不存在。请先运行 `/openspec-new-change <name>` 或 `/ai-new-change` 创建 change。
  ```
- **若 proposal 未完成**：终止并提示：

  ```
  ❌ Change "<name>" 的 proposal 尚未完成。请先使用 `/ai-proposal-change <name>` 生成 proposal。
  ```
- **若 specs 未完成**：终止并提示：

  ```
  ❌ Change "<name>" 的 specs 尚未完成。请先使用 `/ai-proposal-change <name>`（proposal 完成后会自动进入 specs 子流程；specs 已并入该 skill）生成 specs。
  ```
- **若 design 未完成**：终止并提示：

  ```
  ❌ Change "<name>" 的 design 尚未完成。请先使用 `/ai-design-change <name>` 生成 design。
  ```
- **若 tasks 已完成**：提示"tasks 已存在，是否覆盖重写？"，使用 ask-questions 工具确认：

  ```
  header: "Tasks 已存在"
  question: "Change '<name>' 的 tasks 已完成。是否覆盖重写？"
  options:
    - label: "覆盖重写"
      description: "删除现有 tasks 并重新生成"
    - label: "取消"
      description: "保留现有 tasks，不做操作"
      recommended: true
  allowFreeformInput: false
  ```

  若用户选择"取消"，终止流程。
- **若前置 artifact 均已完成且 tasks 为 ready**：继续正常流程。

#### 1.3 加载上下文

**Step 1 — 先确定加载参数**（作为下一步机制的输入）：

- `stage = tasks`（本技能固定）
- `scope`：从 proposal 的 Impact 章节或 design 的 scope 推断
- 仅涉及后端逻辑（Java/DB）→ 选择 `project-profile.yaml -> scopes[]` 中 `kind: backend` 的 scope。
- 仅涉及某类前端 → 选择 `scopes[]` 中匹配的 frontend scope，并用 `frontend.*.source_root` 确认代码根。
- 仅涉及共享组件库 → 选择 `scopes[]` 中 `kind: components` 的 scope（或名称为 `components` 的 scope）。
- 同时涉及多个 → 使用对应 scope 集合；无法判断时才使用 `all`。
- **fullstack 仓库**（`type=fullstack`）同时归入 backend scope 和 `frontend-{frontend_type}` scope；当 design 涉及 fullstack 仓库时，后端和前端 scope 均自动命中。
- **components 仓库**（`type=components`）归入 `components` scope；变更共享组件且影响消费方时，scope 应同时包含 `components` 与相关 frontend/backend scope。

**Step 2 — 执行 config.yaml 上下文机制**：按 `openspec/config.yaml` 的 `context` 块读取 `.ai-sdd/context/context-index.yaml`，以 Step 1 的 stage / scope 为过滤参数执行最小加载：先读取 `load_policy: always` 条目；再读取匹配 `stage/scope` 的 `stage-start` 条目；`on-demand` 条目仅在任务分层、测试策略、接口契约、数据或候选探索命中时读取。目录型上下文先读 `README.md`，再按 README 与证据需求读取具体文件。分层任务模板、测试阶段规范等 `stage: tasks` 条目属于 `on-demand` 时，不得因 stage 匹配而全量加载。

**Step 3 — 补充加载机制覆盖不到的内容**：若 `.ai-sdd/context/changes/{change-name}/README.md` 存在，先读取该 README，再按当前阶段和问题加载 `补充设计约束（design-constraints）.md` 等相关文件（若存在）

#### 1.4 读取已完成的全部前置 artifact

读取以下文件，后续 Phase 2（分解分析）和 Phase 3（骨架填充）中持续使用：

- `proposal.md`
- `specs/` 下所有 spec 文件
- `design.md`（**核心依据**，tasks 的每个任务都应可追溯到 design 的某个段落）

#### 1.5 获取 tasks 指令

```bash
openspec instructions tasks --change "<name>" --json
```

解析返回的 JSON，提取：

- `context`：项目约束（用于指导生成，**不写入产出物**）
- `rules`：tasks 阶段专属规则（用于约束，**不写入产出物**）
- `template`：输出结构模板（本技能将用强化骨架替代，但保留参考）
- `instruction`：附加指导
- `outputPath`：输出文件路径
- `dependencies`：依赖的已完成 artifact

---

### Phase 2: Design 分解分析

> 在生成 tasks 之前，系统化解析 design.md 的每个段落，提取所有实现点，为 Phase 3 的精准任务生成提供结构化输入，防止遗漏实现点。

#### 2.1 提取后端实现点（scope 包含 backend 时）

**scope → repo 参数映射**（GitNexus / 多仓库工具调用时使用）：从 `project-profile.yaml -> scopes[].repositories` 找到 scope 下的 repository name，再到 `repositories[].gitnexus_index` 解析 GitNexus `repo` 参数；缺少 `gitnexus_index` 时使用 repository `name`。多 repo scope 时对每个 repo 分别调用，且所有 GitNexus 调用都必须显式带 `repo`。`type=fullstack` 的仓库在 backend scope 中出现时，需读取其 `center_types[]`（每项含 `type: BSV|PSV` + `role`）以确定该仓库内各后端组件的角色，用于后续任务 Phase 分配。

逐段扫描 design.md "详细设计 — 后端服务层" 章节：

| 扫描段落 | 提取内容 |
|---|---|
| 对外接口层 | 每个接口名 + 方法名 + 入参/出参字段数 → 新建 or 修改 |
| 业务服务层 | 每个方法 + 编排步骤数 + 复用的已有能力列表 |
| 数据访问层（DAO/Repository 等） | 复用 vs 新增的查询方法 |
| 实体层 | 需新增/修改的实体 + 字段方法数 |
| 数据库层 | 是否涉及 DDL（新增/修改表/字段/索引） |

#### 2.2 提取 API 网关/路由实现点（scope 包含 backend 或任一前端时）

从 design.md "API 网关路由配置" 章节提取：

- 路由条数
- 每条路由：HTTP Path + Method + 对应接口方法

#### 2.3 提取前端实现点（scope 包含 frontend-h5 或 frontend-pc 时）

从 design.md "前端设计" 章节提取：

| 扫描段落 | 提取内容 |
|---------|---------|
| 路由与页面组件 | 页面/组件数量、目录结构、路由配置 |
| API 调用层 | API 函数数量 + 对应后端路由 |
| SDK 调用（如有） | SDK 能力 + 调用方式 |
| 页面交互 | 步骤数 / 子组件数 |
| 敏感信息处理（如有） | 脱敏字段列表 |

**fullstack 仓库前端扫描**：当 frontend scope 命中的是 `type=fullstack` 仓库时，前端代码扫描范围应限定在该仓库的前端子目录内（从 `frontend.{frontend_type}.source_root` 读取，与 `repositories[].path` 拼接；未配置时从仓库目录结构推断，如 `src/`、`webapp/`、`frontend/` 等常见前端根目录）。不得将整个 fullstack 仓库作为前端扫描范围。

#### 2.4 提取可复用接口清单

从 design.md "可复用接口清单" 章节直接提取：

- 服务层已有接口列表（方法名 + 归属类 + 用途 + 调用阶段）
- 对外接口层已有接口列表
- 前端 SDK/工具列表

**这是 Phase 3 中标注"复用已有接口"的数据源。**

#### 2.5 提取待确认项与决策

从 design.md 提取：

- "待确认项" 表格中的未解决项 → tasks 中需标注"依赖待确认项解决"
- "Decisions" 中对 tasks 拆分有影响的决策（如接口选型、分层选择）

#### 2.6 编制 Design Trace Matrix（强制）

在生成任何 tasks 之前，必须把 design.md 拆成原子追踪项。Trace Matrix 不写入 tasks 正文，但必须用于 Phase 3 生成和 Phase 4 自检。进入本步骤时按需读取 `assets/templates/tasks-trace-and-output.md` 的 `设计追踪矩阵（Design Trace Matrix）` 模板。

原子项粒度：一个接口方法、一个业务服务方法、一个 DAO 查询、一个实体/字段集合、一个表/字段/索引变更、一个路由、一个页面/组件、一个外部接口触发点、一个人类配置点、一个测试/验证要求、一个待确认决策。

字段规则：

- `trace_id` 按领域编号：`D-DB-*`、`D-ENTITY-*`、`D-DAO-*`、`D-BSV-*`、`D-TASK-*`、`D-CSF-*`、`D-PSV-*`、`D-ROUTE-*`、`D-FE-*`、`D-EXT-*`、`D-TEST-*`、`D-CONFIG-*`、`D-DECISION-*`。
- `design_source` 必须能定位到 design 的标题、表格或段落；若 design 有行号则写行号。
- `action` 必须区分 `add`、`modify`、`reuse-verify`、`config`、`test`、`none`、`deferred`，不得只写"处理"。
- `required_task = none` 仅允许用于明确非编码说明；仍需在 Phase 4 自检时确认 tasks 没有为它生成实现任务。
- `deferred` / 待确认项不得生成确定性实现任务，只能生成"确认/阻塞/条件实现"任务。

#### 2.7 编制 Design 分解摘要

将上述分析汇总为结构化摘要（不写入 tasks 文件，仅作为 Phase 3 的生成输入）：

```
Design 分解摘要
━━━━━━━━━━━━━━━
■ 数据库层
  - DDL 变更：{有/无}，涉及 {N} 张表
  - DML 变更：{有/无}

■ 实体层（实体层）
  - 新增：{N} 个实体/接口
  - 验证/复用：{N} 个已有实体

■ 数据访问层（DAO/Repository）
  - 新增：{N} 个查询方法
  - 复用：{N} 个已有方法

■ 业务服务层（业务服务层）
  - 新增接口：{N} 个，共 {M} 个方法
  - 修改接口：{N} 个
  - 复用已有能力：{N} 个方法

■ 对外接口层（对外接口层）
  - 新增：{N} 个接口，共 {M} 个方法
  - 修改：{N} 个接口

■ API 网关/路由
  - 路由条数：{N}

■ 前端
  - 页面/组件：{N} 个
  - API 调用：{N} 个函数
  - SDK 调用：{N} 个

■ 测试需求
  - 后端单元测试：{需要/不需要}

■ 待确认项：{N} 个未解决
```

---

### Phase 3: 分段生成 tasks（强化骨架填充）

> **核心设计**：不要一次性生成完整 tasks，而是**按 Phase 逐段填充**下方的强化骨架。每段生成后立即对照精度约束自查。强化骨架替代 openspec 默认的简单 checkbox 模板，扩展为 scope 自适应的分层结构。

#### 3.0 输出模板

进入本步骤时按需读取 `assets/templates/direct-tasks-output-template.md`，按当前 scope 动态裁剪 Phase。模板正文不得复制进上下文里；如项目分层、repo、center 或路径与模板示例不一致，以 `project-profile.yaml`、`design.md` 和当前工作区事实为准。

#### 3.0.1 验证任务 vs 实现任务判定规则

> **这是弱模型最常遗漏的处理**。对于每一层，根据 design.md 的描述判定：

- **design 表述为"复用已有 / 无需新增"** → 生成**验证任务**（操作类型=验证），确认已有实体/方法/表结构存在
- **design 表述为"新增 / 修改"** → 生成**实现任务**（操作类型=新增/修改）
- **无法确定** → 生成验证任务 + 条件实现任务（"验证不通过则新增"）

验证任务的价值：在编码阶段前发现 design 假设与代码现实的偏差。

#### 3.0.2 Design Trace 标注规则

每个 task 必须带 `Trace:` 字段，引用 Phase 2.6 的一个或多个 `trace_id`。这是防止 tasks 偏离 design 的硬约束。生成任务项时按需读取 `assets/templates/tasks-trace-and-output.md` 的 `任务项格式（Task Item Format）`。

规则：

- 同一 design 原子项可以被多个 task 覆盖，但每个需要实现/验证/配置/测试的 trace 至少被一个 task 覆盖。
- 每个 task 必须能反向追溯到 design；除"补充测试覆盖"外，不允许没有 trace 的任务。
- 测试任务必须引用被测试方法/接口的 trace，同时可追加 `D-TEST-*` trace。
- 如果为了工程完整性新增 design 未显式写出的任务（如必要的 runner、报告、验证脚本），必须标注 `Trace: D-TEST-*` 或 `Trace: D-CONFIG-*`，并在 Design Drift Report 中说明它是派生任务而非新增业务功能。
- 如果 trace 的 `action=none`，不得生成实现任务；只能在自检报告中确认"无需 task"。

#### 3.1 逐段生成规则

按以下顺序逐段生成。每段生成时**同时执行该段的精度自查**：

**段 1：任务 Phase 1 — 数据库层**

- 输入：Phase 2 分解摘要的"数据库层"部分
- 若"DDL 变更=无"：生成一个注释段 `> 本次变更不新增/修改数据库表或字段`，然后仅生成验证任务（确认已有字段存在性）
- 若涉及 DDL：严格按分层任务模板 Phase 1 格式生成任务，SQL 落盘到 `project-profile.yaml paths.ddl_directory`，DB 配置说明引用 `paths.db_config_location`，包含执行门禁
- **精度自查**：
  - ✅ 每个任务有"操作类型"（DDL/DML/验证）？
  - ✅ DDL 任务有 SQL 文件路径和执行门禁？
  - ✅ 每个任务有验收标准？

**段 2：任务 Phase 2 — 实体层**

- 输入：Phase 2 分解摘要的"实体层"部分
- 若无需新增实体：生成验证任务（确认已有实体的 getter/setter 方法覆盖度）
- **精度自查**：
  - ✅ 验证任务列出了要确认的所有方法名？
  - ✅ 实现任务有完整的字段方法清单（4 套方法如适用）？
  - ✅ 标注了"复用已有接口"？

**段 3：任务 Phase 3 — 数据访问层（DAO/Repository）**

- 输入：Phase 2 分解摘要的"数据访问层"部分
- 大部分场景为验证复用，仅有新增查询需求时才生成实现任务
- **精度自查**：
  - ✅ DAO 任务不包含业务逻辑？
  - ✅ 标注了"复用已有接口"或"通过业务服务层已有能力完成"？

**段 4：任务 Phase 4 — 业务服务层**

- 输入：Phase 2 分解摘要的"业务服务层"部分 + design.md 中业务服务层的编排流程。
- 每个方法任务必须包含完整方法签名、步骤化业务逻辑、事务控制、复用已有能力标注和验收标准。
- 精度自查：公共方法有签名？编排步骤充分？复用有来源？私有方法是否独立子任务？

**段 4T：任务 Phase 4-Task — 后台进程组件层（仅异步场景）**

- 仅当 design 的"同步/异步处理决策"判定为异步后台任务时生成。
- 每个组件任务必须标注实施仓库/center、调度框架既有 SPI/扩展接口、输入参数来源、幂等键、状态字段、成功/失败回写、异常分类和独立事务边界。
- 必须追加"配置任务：异步后台任务调度组件配置（按项目实际框架，如 ET / xxl-job / spring-scheduler / quartz 等）"，仅提示人类完成配置与调起验证，不生成配置 SQL、配置模板或配置表字段说明。
- 精度自查：组件是否只调用 BSV-CSF 层或 BSV-ServiceImpl？是否未调用 PSV 或前端相关接口？是否未设计/改造调度框架本身？

**段 5：任务 Phase 5 — 对外接口层**

- 每个接口任务包含接口名、方法签名、委托目标（业务服务层方法）、参数映射和返回结构。
- 若新增或修改 BSV 对外接口，追加"配置任务：BSV/CSF 服务配置"，仅提示人类完成配置与联调验证，不生成配置 SQL 或配置模板。
- **fullstack 仓库标注**：当实施仓库为 `type=fullstack` 时，BSV 任务标注为 `repo-name[BSV]`（标明组件角色），以区分同仓库内的 PSV 和前端组件。
- 精度自查：对外接口层是否不包含业务逻辑？每个接口是否都有委托目标？

**段 6：任务 Phase 6/7 — PSV 页面服务层**

- 每个 PSV-ServiceImpl 任务须列出调用的 BSV-CSF 接口及 serviceCode/网关编码。
- 每个 PSV-CSF/adapter 任务须列出接口方法、参数映射、返回结构和委托目标。
- 若新增或修改 PSV 对前端暴露接口，追加"配置任务：页面网关配置"，仅提示人类完成 serviceCode/API 映射配置与联调验证，不生成配置 SQL 或配置模板。
- **fullstack 仓库标注**：当实施仓库为 `type=fullstack` 时，PSV 任务标注为 `repo-name[PSV]`。注意：即使 PSV 与 BSV 位于同一 fullstack 仓库内，PSV→BSV 调用仍走 CSF（运行时独立部署，center 间调用不因同仓库而改变）。
- 精度自查：PSV 是否未复制 BSV 核心业务规则？是否未直接承载核心写库事务？

**段 7+：前端任务**（scope 包含 frontend-h5 或 frontend-pc 时）

- 输入：Phase 2 分解摘要的"前端"部分 + design.md 前端设计章节
- 按功能模块拆分（路由配置 → API 调用层 → 页面/组件 → 工具方法），不套用后端分层模板
- 每个页面/组件任务须标注"对接后端接口"（引用段 5 的接口名）
- **fullstack 仓库**：前端任务的"涉及文件"路径必须基于该仓库的前端子目录（`frontend.{frontend_type}.source_root` 与 `repositories[].path` 拼接）；fullstack 仓库的前端任务标注为 `repo-name[frontend]`，以区分同仓库的后端组件任务。
- **精度自查**：
  - ✅ 路由配置是独立任务？
  - ✅ API 调用层是独立任务（含函数签名 + 对应后端路由）？
  - ✅ 每个组件任务有功能描述 + 关键状态/交互说明？
  - ✅ 涉及敏感信息展示时有脱敏处理说明？
  - ✅ 对接后端接口引用了段 5 的具体接口方法？

**段 T-A：后端 Mock 单元测试任务**（涉及新增/修改对外接口时）

- **自动判断**：若段 5 或段 6 有"新增接口"或"新增方法"的任务 → 必须生成 T-A
- 严格按 `.ai-sdd/context/sdd/测试阶段规范（testing-phases）.md` 的格式生成
- T-A（Mock 单元测试）：覆盖所有公共方法的所有分支
- 必须包含"生成测试报告"子任务，报告落盘到 `paths.test_report_directory`
- 测试源码、仓库级用例清单、测试数据、runner 分别落盘到 `paths.test_source_directory`、`paths.test_cases_directory`、`paths.test_data_directory`、`paths.test_runner_directory`
- **精度自查**：
  - ✅ T-A 覆盖所有公共方法（不限写入类）？
  - ✅ 测试产物使用 `.ai-sdd/artifacts/changes/{change-name}/.../{repo}/`？
  - ✅ 有"生成测试报告"子任务？

#### 3.2 全文精度禁令（贯穿所有段落）

以下为**硬性禁止项**，在所有段落中均不得出现：

1. **禁止模糊任务**：任何"研究一下"、"看看怎么做"、"特殊处理"等表述，必须替换为具体操作描述。
2. **禁止缺失文件路径**：实现任务（非验证任务）必须有"涉及文件"字段，含精确路径（包路径+文件名）。无法确定路径时标注"TODO: 待确认文件路径"。
3. **禁止缺失方法签名**：业务服务层/对外接口层的方法任务必须有方法签名。无法确定时标注"TODO: 待确认签名"。
4. **禁止缺失验收标准**：每个任务必须有"验收标准"字段，且为可验证的具体描述（不是"功能正确"）。
5. **禁止编排仅一步**：业务服务层方法的"业务逻辑编排"至少 2 步（除非确实是单步委托），每步须引用具体方法或判断。
6. **禁止遗漏"复用已有接口"标注**：design 可复用接口清单中的每个方法，在被 tasks 引用时必须标注 `→ 复用已有接口：{类名.方法名()}`。
7. **禁止业务逻辑出现在对外接口层任务中**：对外接口层任务只允许"参数转换+委托"。
8. **禁止遗漏实施仓库/center**：每个后端任务必须标注实施仓库/center；多中心协作必须写清调用链。`type=fullstack` 仓库的任务须标注组件角色：`repo-name[BSV]`、`repo-name[PSV]` 或 `repo-name[frontend]`；同仓库 PSV→BSV 仍走 CSF。
9. **禁止自动生成人工配置细节**：页面网关、BSV/CSF、异步后台任务调度配置只生成轻量人类配置任务，不生成配置 SQL、配置模板或配置表字段说明。
10. **禁止写入旧测试路径**：OpenSpec 生成的 DDL、DB 配置、测试源码、测试数据、runner 和报告必须使用 `project-profile.yaml paths.*`。
11. **禁止无 Trace 任务**：每个任务必须引用 Design Trace Matrix 的 `trace_id`；无法追溯到 design 的任务必须删除或改为待确认。
12. **禁止语义漂移**：任务的操作类型、层级、仓库/center、方法签名、接口/路由、字段名、同步/异步模式、人类配置边界必须与对应 trace 一致；不一致时先修 tasks，不得只在自检报告中解释。

---

### Phase 4: 自检反思（Task Checklist + 质量锚点）

#### 4.1 Task Checklist 逐项自检

加载 `.ai-sdd/context/sdd/开发任务分解清单（task-checklist）.md`，**逐项对照当前 tasks 内容**。

对每个检查项，内部判定：✅通过 / ❌不通过 / ⚠️部分通过

**不通过或部分通过的项，必须立即修正 tasks 对应段落**，修正后再标记为通过。

#### 4.2 质量锚点对照

生成完成后，额外对照以下高质量 tasks 特征进行反思：

| #   | 质量锚点               | 自查问题                                                                            |
| --- | ---------------------- | ------------------------------------------------------------------------------------ |
| Q1  | **任务可执行**         | 每个任务是否到类/方法级别？是否有"涉及文件"路径？                                    |
| Q2  | **编排有步骤**         | 业务服务层每个方法是否有 ≥2 步的编排流程，且每步引用具体方法？                        |
| Q3  | **复用有标注**         | design 可复用接口清单中的方法在 tasks 中被引用时是否都标注了"复用已有接口"？          |
| Q4  | **验收可验证**         | 每个任务的验收标准是否具体可验证（不是"功能正确"等模糊描述）？                        |
| Q5  | **分层不越界**         | 对外接口层是否无业务逻辑？业务服务层是否控制事务？DAO 层是否无业务判断？              |
| Q6  | **依赖有链路**         | 后续任务 Phase 是否注明依赖前序 Phase 的具体任务？                                   |
| Q7  | **交叉引用完整**       | 验收标准是否引用具体 specs 文件？路由是否引用 design.md 段落号？                     |
| Q8  | **测试覆盖充分**       | 涉及新接口时是否有 T-A？测试产物是否使用 artifacts 路径？                            |
| Q9  | **验证任务不遗漏**     | "复用/无需新增"的层是否有对应的验证任务（而非直接跳过）？                             |
| Q10 | **DDL 有门禁**         | 涉及 DDL 时是否包含"征询用户同意"与"集成测试前执行"约束？                            |
| Q11 | **任务 Phase 注释完整** | 每个任务 Phase 是否有 `>` 块引用的范围说明？                                         |
| Q12 | **事务标注完整**       | 业务服务层每个方法任务是否标注了事务控制（查询=无事务 / 写入=控制事务）？             |
| Q13 | **Trace 完整**         | 每个任务是否都有 `Trace:`，且引用的 trace_id 存在于 Design Trace Matrix？             |
| Q14 | **正向覆盖完整**       | 每个 `required_task != none` 的 design trace 是否至少被一个 task 覆盖？               |
| Q15 | **反向无漂移**         | 每个 task 是否都能回到 design trace，没有新增 design 未授权的业务功能？              |
| Q16 | **语义一致**           | task 的 action、layer/phase、repo/center、target、方法签名、字段、路由是否与 trace 一致？ |
| Q17 | **待确认不越权**       | `deferred` / 待确认 trace 是否没有被写成确定性实现任务？                              |
| Q18 | **配置边界正确**       | `config` trace 是否只生成人类配置任务，没有生成配置 SQL 或配置表字段说明？             |

对不满足的锚点，再次修正 tasks。

#### 4.3 Design 双向追踪与偏差自检

将 Phase 2.6 的 Design Trace Matrix 与 Phase 3 生成的 tasks 做双向对照，必须先修正 tasks，再进入 Phase 5 展示。

| 检查类型 | 检查内容 | 失败处理 |
|---|---|---|
| 正向覆盖 | 每个 `required_task = implement/verify/config/test` 的 trace_id 是否至少出现在一个 task 的 `Trace:` 字段中 | 补任务，或把 trace 改为 `none/deferred` 并说明设计依据 |
| 反向追踪 | 每个 task 的 `Trace:` 是否都能在 Trace Matrix 中找到 | 删除任务，或补充为派生测试/配置 trace；不得保留无来源业务任务 |
| 操作类型一致 | trace 的 `action=add/modify/reuse-verify/config/test/deferred/none` 是否与 task 操作类型一致 | 修改任务类型；`none` 不得有实现任务，`deferred` 不得确定实现 |
| 分层一致 | trace 的 `layer/phase` 是否与 task 所在任务 Phase 一致 | 移动任务或改写任务 |
| 仓库/center 一致 | trace 的 `repo/center` 是否与 task 实施仓库/center 一致 | 修正仓库/center，跨中心调用写清调用链 |
| 符号一致 | 方法签名、类名、表名、字段名、路由、页面组件名是否与 trace 的 `target` 一致 | 修正命名或标 `TODO: 待确认` |
| 业务语义一致 | 同步/异步、事务边界、幂等、人工配置、外部接口触发点是否与 design 决策一致 | 修正任务，不得用 tasks 覆盖 design 决策 |
| 数量一致 | design 中接口/方法/路由/页面/字段/配置点数量是否与 tasks 覆盖数量一致 | 找出差额并补齐或标明非编码项 |

偏差分级：

- **HIGH**：无 trace 业务任务、遗漏实现 trace、把待确认项写成确定实现、仓库/center 或同步/异步模式错误。必须修正后才能展示给用户。
- **MEDIUM**：方法签名、字段、路由、任务 Phase、配置边界不一致。必须修正或标 `TODO: 待确认`。
- **LOW**：引用来源不够精确、验收标准缺少段落号。应补齐后再输出。

输出设计偏差报告（内部使用）：按 `assets/templates/tasks-trace-and-output.md` 的 `设计偏差报告（Design Drift Report）` 模板记录偏差。

`HIGH` 或 `MEDIUM` 未清零时，不得进入 Phase 5；必须回到 Phase 3 修正 tasks。

#### 4.4 输出自检报告（内部使用）

```
📋 自检报告
- Task Checklist：N/M 项通过，已修正 K 项
- 质量锚点：N/18 满足
- Design Trace 覆盖度：N 个 required trace 全覆盖（或 M 个遗漏已补充）
- Design Drift：HIGH 0 / MEDIUM 0 / LOW N（LOW 已补齐或记录）
- 修正内容摘要：
  - [修正1] ...
  - [修正2] ...
```

---

### Phase 5: 交互式确认与迭代（最多 5 轮）

#### 5.1 展示 tasks 与自检结果

向用户展示：

1. 完整的 tasks 内容
2. 自检报告摘要
3. Design Trace 覆盖度与 Design Drift Report 摘要
4. 需要用户关注的重点（如 DDL 执行、测试数据准备等交互点）

> Phase 5 中所有 ask-questions JSON 与提示文本统一定义在 `assets/templates/tasks-ask-questions.md`，本节按需读取并按上下文填充占位符。

#### 5.2 确认关键决策点

如果 tasks 中有需要用户决策的点（任务拆分粒度、测试范围等），按模板 §5.2 逐项确认。

#### 5.3 征求整体意见

按模板 §5.3 弹出 Tasks 审阅。

#### 5.4 迭代修正

- **"确认通过"**：进入 Phase 6
- **"需要修改"**：接收用户修改意见 → 更新 tasks → 回到 Phase 4 自检 → 再次展示确认
- **"重新生成"**：回到 Phase 3 重新生成（保留 Phase 2 分解分析结果复用）

**迭代次数硬限制：最多 5 轮**。达到上限后，将当前版本落盘并按模板 §5.4 提示用户手动编辑。

---

### Phase 6: 落盘 + 触发 ai-pre-code-review

#### 6.1 写入 tasks 文件

将最终 tasks 内容写入 `openspec instructions` 返回的 `outputPath`。

#### 6.2 验证落盘

确认文件已正确写入。

#### 6.3 查看 change 状态

```bash
openspec status --change "<name>"
```

#### 6.4 触发 ai-pre-code-review

按需读取 `assets/templates/tasks-ask-questions.md` 中的 §6.4 模板，使用 ask-questions 工具询问用户是否立即执行。若用户选择"立即执行"，调用 `ai-pre-code-review` 技能：它会用 GitNexus 验证 tasks 中的模块归属与影响范围，发现偏差后**生成修正草案并请用户逐项确认**，确认通过的才会写入 design.md / tasks.md。

#### 6.5 输出最终摘要

按需读取 `assets/templates/tasks-summary.md`，按 tasks 实际任务 Phase 编号与 scope 动态裁剪后输出。

---

## 重要规则

1. **Design 是唯一权威输入**：tasks 的每个任务都必须通过 `Trace:` 追溯到 Design Trace Matrix 中的 `trace_id`。不得添加 design 中未描述的业务功能。
   - **Design 双向追踪必须清零偏差**：进入用户确认前，required trace 必须全覆盖；无 trace 业务任务、遗漏实现 trace、仓库/center 错误、待确认项被确定实现等 HIGH/MEDIUM 偏差必须修正为 0。
2. **分层必须严格**：后端任务 Phase 顺序按项目分层自内而外（DB → 实体 → DAO → 业务服务 → 对外接口 → 路由），不可跳层或混排。
3. **方法级精度**：业务服务层和对外接口层的任务必须到方法级别（方法签名 + 编排步骤 + 事务控制）。
4. **复用标注不可省略**：design 可复用接口清单中的方法，在 tasks 中被引用时必须标注 `→ 复用已有接口：{类名.方法名()}`。
5. **验证任务不可省略**：即使某层"不需要新增"，也必须有验证任务确认 design 假设。
6. **测试任务自动生成**：涉及新增/修改对外接口时必须有 T-A，测试产物必须使用 `project-profile.yaml paths.*`。
7. **最多 5 轮迭代**：Phase 5 交互式迭代总次数不超过 5 轮。
8. **ai-pre-code-review 触发**：落盘后必须提示用户运行 ai-pre-code-review 做代码图谱校准。
