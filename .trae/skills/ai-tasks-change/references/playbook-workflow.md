# Playbook Tasks Workflow — Tasks 生成增强包装器

> `ai-tasks-change` 专用 playbook 模式流程。仅当有效 `sdd.design-mode=playbook` 时加载。使用本文中的任何 repo/path/scope/tool 示例前，必须先读取 `_shared/sdd-profile-runtime.md`，并从 `project-profile.yaml`、`AGENTS.md` 和当前工作区解析项目事实。本文保留的硬编码 repo 名只作为示例，不是权威来源。

---

## 核心原则

1. **唯一生成器**：`tasks.md` 由 `openspec-continue-change` 生成；后续步骤只做增强后处理。
2. **增强内容四类**：① Design Trace 映射（正式 design/contracts 的 `D-*` 注入每个实现任务）；② 代码模式路径引用提示（Context Hints，只写文件路径/分类指针，不加载正文，apply 阶段才加载）；③ 缺失的 Mock 测试任务、E2E 用例清单规范和人工配置提醒补充；④ 代码现实 review 后的 refine。
3. **完整性靠覆盖门禁保证**：内部建立 Design Implementation Ledger，确保 design 中每个 `D-*` 实现义务都被映射为实现任务、测试任务、配置任务、待确认任务或 no-code 说明。
4. **tasks 是清单，不是设计副本**：不复制字段表、接口契约、流程长段落、代码样例或设计论证；这些内容留在 `design.md`、`contracts.md`、设计手册和代码模式中。
5. **设计证据短引用**：每个实现 task 只保留简短 `Trace:`，指向 `D-*`、design 章节或 contracts 章节；兼容已有 `refs:` 但新写内容优先使用 `Trace:`；不写"Design 证据"长段。
6. **测试任务必须存在但不自动化 E2E**：生成 Mock 单元测试、必要本地验证、人工验证清单；涉及前端页面/组件/路由/API 改动时，补充 E2E 用例清单规范到 `project-profile.yaml paths.e2e_directory`。禁止自动生成 E2E 执行任务和脚本，除非用户明确要求。
7. **配置任务只提醒人工闭环**：页面网关、CSF/serviceCode、后台调度任务、MQ、短信模板、开通与计费系统联调等配置只写人工配置/联调提醒，不生成生产配置 SQL 或模板。

## 前置条件

1. `proposal.md`、`specs/`、`design.md` 必须已完成；若 design 未完成，停止并提示先运行 `ai-design-change` 且使用 `sdd.design-mode=playbook`。
2. 新建 tasks 时，tasks artifact 必须处于 `ready` 状态，即 OpenSpec 确认下一步应生成 tasks.md；否则停止并提示先完成当前 ready artifact。
3. 如果 `tasks.md` 已存在且 tasks artifact 已是 `done`，允许执行“仅增强/修复现有 tasks”，但不得绕过 design/contracts Trace review。
4. 如果正式 `design.md` 缺少 `Implementation Trace Matrix` 或 `contracts.md` 缺少 Trace 引用，先从 design 建立临时 Ledger，并在输出摘要中提示应回补 playbook design 产物。

---

## 流程

### 1. 选择 change 与校验

若用户未提供 change-name，运行：

```bash
openspec list --json
```

让用户选择目标 change。随后运行：

```bash
openspec status --change "<name>" --json
```

校验 proposal/specs/design/tasks 状态。若 design 未完成，停止并提示先运行 `ai-design-change` 且使用 `sdd.design-mode=playbook`。若 `tasks.md` 不存在且 tasks artifact 不处于 `ready` 状态，停止并提示先完成当前 ready artifact；若 `tasks.md` 已存在，允许用户选择仅增强。

校验仓库/路径映射：任务中的代码路径和 GitNexus repo 优先使用工作区 `AGENTS.md` / `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md`；`project-profile.yaml -> repositories[]` 提供仓库名、路径与 `gitnexus_index` 映射。若出现仓库目录名与 `gitnexus_index` 不一致（例如带 `-master` 等后缀差异），按当前真实目录和 AGENTS 映射写 tasks，并在 review 摘要中记录。

若 `tasks.md` 已存在，询问用户选择：
- **重新生成**：继续执行步骤 2（重新调用 `openspec-continue-change`）
- **仅增强**：跳过步骤 2，直接从步骤 3 开始对现有 `tasks.md` 执行增强后处理

### 2. 委托 openspec-continue-change 生成 tasks.md

调用 `openspec-continue-change` 技能并传入 `<change-name>`，由其按 OpenSpec 规范和模板生成完整 `tasks.md`。

调用完成后确认 `openspec/changes/{change-name}/tasks.md` 已创建。若生成的不是 tasks artifact，停止并报告原因。

### 3. 最小上下文加载

固定参数：

- `stage = tasks`
- `scope` 从 design 影响范围推断：`backend`、`frontend-h5`、`frontend-pc`、`components` 或组合。`type=fullstack` 的仓库同时归入 backend scope 和 `frontend-{frontend_type}` scope；当 design 涉及 fullstack 仓库时，后端和前端 scope 均自动命中。`type=components` 的仓库归入 `components` scope；变更共享组件且影响消费方时，应同时命中 `components` 与相关 frontend/backend scope。

加载顺序：

1. 读取 `.ai-sdd/context/context-index.yaml`。
2. 读取 `load_policy: always` 条目。
3. 读取 stage/scope 命中的 `stage-start` 条目。
4. 按设计内容命中 on-demand 条目；目录型上下文先读 README/索引，只有任务拆分或 review 需要证据时才读具体文件。
5. 若 `.ai-sdd/context/changes/{change-name}/README.md` 存在，先读 README，再按任务命中加载专属约束。
6. 读取 `.ai-sdd/context/sdd/开发任务分解清单（task-checklist）.md` 用于最终 review。

约束：

- `design-playbooks/` 优先继承 design 中已命中的 playbook；只有任务拆分、配置边界或 review 出现缺口时才读取具体 playbook。
- `code-patterns/` 默认只读 README/候选路径，不读取具体模式正文；具体模式正文留给 apply 阶段。
- `api-drilldown/` 默认只读 README/层级索引；只有 design Trace 缺证据或任务需要接口候选时才读取具体方法文档。
- Mock 测试任务需要读取 `.ai-sdd/context/sdd/测试阶段规范（testing-phases）.md`。

### 4. 建立内部 Design Implementation Ledger

从 `design.md` 的 `Implementation Trace Matrix`、`contracts.md` Trace 引用、change 专属上下文中提取实现义务。Ledger 只作为内部工作表，默认不写入 `tasks.md`。

Ledger 字段：

| 字段 | 说明 |
|---|---|
| `id` | 来自正式 design/contracts 的 `D-DB-*`、`D-BO-*`、`D-DAO-*`、`D-BSV-*`、`D-CSF-*`、`D-PSV-*`、`D-FE-*`、`D-TASK-*`、`D-RULE-*`、`D-CONFIG-*`、`D-TEST-*`、`D-DECISION-*` |
| `source` | `design.md` 章节/表格/决策编号，必要时加 `contracts.md` |
| `obligation` | 一句话实现义务 |
| `action` | `add` / `modify` / `reuse-verify` / `config` / `test` / `deferred` / `no-code` |
| `owner` | repo + layer，例如 `<repo_name> / <layer_alias>`。`type=fullstack` 仓库须标注组件角色：`repo-name[PSV]`、`repo-name[BSV]` 或 `repo-name[frontend]`，以区分同仓库内不同组件的任务归属 |
| `task_mapping` | 对应 task 编号，或 `deferred/no-code` 原因 |

规则：

- 待确认项只能映射为确认/阻塞/条件任务，不能映射成确定实现。
- design 里只是背景说明、非开发结论的内容映射为 `no-code`，不得生成任务凑数。
- 若某实现义务无法找到 owner 或 action，先列为待确认，不猜测。
- 不新增 design 中不存在的 `D-*` id；发现缺失义务时，使用 `UNMAPPED(design §x)` 内部标记并在 review 摘要中要求回补 design Trace。

### 5. 注入增强信息

读取已生成的 `tasks.md`，对照 Ledger 执行以下三类注入：

#### 5.1 D-* Trace 注入

- 对每个实现任务行，若缺少 `Trace:` 或 `refs:` 字段，根据 Ledger 补充对应 D-* 引用（`D-DB-*`、`D-DAO-*`、`D-BSV-*`、`D-CSF-*`、`D-PSV-*`、`D-FE-*` 等）。
- 新增或重写任务优先使用 `Trace:`；已有 `refs:` 可保留，但必须包含正式 `D-*`。
- 已有 Trace/refs 的任务，检查是否遗漏关键 Ledger 条目，补充缺失引用。
- 不修改任务行的其他内容（描述、验收条件）。

#### 5.2 Context Hints 补充/完善

若 `tasks.md` 缺少 `Context Hints` 表格，或已有表格不完整，补充如下格式：

```markdown
## Context Hints

| 任务组 | Design refs | 设计手册候选 | 代码模式候选 | 其他证据 |
|---|---|---|---|---|
| Phase N | `D-BSV-01` | `设计手册/<文件名>` | `代码模式/<分类>/` | API/catalog/change context |
```

**规则**：

- 设计手册候选和代码模式候选只写文件路径或目录分类（如 `代码模式/csf-service/`），**不加载具体文件正文**；apply 阶段才加载。
- 路径从 `.ai-sdd/context/system/` 下的 README 推断合适候选；不确定时写 `apply 阶段按 README 判定`。
- Context Hints 按 Phase/任务组粒度写，不对每个子任务重复写。

#### 5.3 Mock 测试、E2E 用例清单和配置提醒补充

对照 Ledger 中 `action = test` 和 `action = config` 的条目，检查 `tasks.md` 是否已覆盖：

- 缺少 Mock 单元测试任务的，在"测试与验证"节补充（见步骤 6 规则）。
- 涉及前端页面/组件/路由/API 改动且缺少 E2E 用例清单规范时，补充“E2E 用例清单规范”制品任务，落盘到 `paths.e2e_directory`；不生成 E2E 自动化脚本或执行任务。
- 缺少人工配置提醒的，在"人工配置与联调"节补充。
- 若"待确认项"节缺失 Ledger 中 `deferred` 条目，补充对应待确认任务行。

### 6. Mock 测试任务规则

按测试阶段规范生成简短测试任务：

- BSV 对外接口新增/修改：`BSV Mock 单元测试`。
- PSV 对外接口新增/修改：`PSV Mock 单元测试`。
- ET/后台组件或核心业务服务新增/修改：对应 Mock 单元测试，至少覆盖正常路径、幂等/分支路径、异常路径。
- 测试路径按 `project-profile.yaml paths.*` 或仓库既有测试路径；不确定时写为 artifacts 下测试任务，apply 阶段再确认落点。

禁止：

- 自动 E2E 执行任务、E2E 自动化脚本。
- 以“生成测试报告”替代真实测试任务。

### 6.5 E2E 用例清单规则（前端命中）

若 design/tasks 涉及前端页面、组件、路由或 API 调用改动，必须补充一条 E2E 用例清单规范任务：

- 产物路径使用 `project-profile.yaml paths.e2e_directory`。
- 字段至少包含：ID、用例名称、所属产品、所属模块、用例等级、用例类型、前提条件、用例步骤、预期结果、关联需求、自动化覆盖、是否 UI 用例、是否冒烟用例、创建/更新时间。
- 任务性质是“用例清单规范/人工验证资产”，不是自动化测试执行。
- 用户未明确要求时，不生成 E2E 脚本、不新增自动化执行任务。

### 7. Review + Refine

落盘前执行三段 review：

#### 7.1 Trace Coverage Review

- Ledger 中每个 `add/modify/reuse-verify/config/test/deferred/no-code` 是否有映射。
- 每个实现 task 是否有 repo/layer/交付物/验收/Trace 或 refs。
- tasks 是否存在大段 design 复制、字段契约复制、代码样例复制。
- `Context Hints` 是否只列候选，不展开具体模式正文。
- 前端改动是否有 E2E 用例清单规范，且没有 E2E 自动化执行任务或脚本。
- 待确认项是否未写成确定实现。
- 人工配置任务是否没有生成生产配置 SQL/模板。

#### 7.2 Code Reality Review

- 使用 `ai-pre-code-review` 或等价 GitNexus/源码轻量调研，确认任务中的 repo、层次、目标类/方法、接口/配置入口与真实代码结构一致。
- 只读必要文件、GitNexus query/context 或 README，不在 tasks 阶段展开完整代码模式正文。
- 发现偏差时修正 tasks 或降级为待确认任务；不得把真实代码未确认的内容写成确定实现。

#### 7.3 Policy Review

- 按 `.ai-sdd/context/sdd/开发任务分解清单（task-checklist）.md` 自检。
- 检查测试/SQL/E2E/runner/report 路径是否符合 `project-profile.yaml paths.*`。
- 检查人工配置任务只写提醒、负责人、来源 Trace 和联调验证方式，不生成生产配置值。

发现问题后 refine 一轮；仍无法解决的放入 `待确认项` 或最终摘要。

---

## 输出要求

最终只输出：

- `tasks.md` 路径。
- 模式：`新建 tasks（openspec-continue-change 生成）+ 增强` / `仅增强现有 tasks`。
- 注入统计：D-* Trace 注入数、Context Hints 补充行数、新增测试任务数、新增 E2E 用例清单规范数、新增配置提醒数。
- Review 统计：Trace 覆盖、代码现实校准、Policy review 的问题数与修正数。
- 覆盖结论：Ledger 是否全部映射；若否，列出未映射项。
- E2E 结论：前端命中时已补充用例清单规范；未生成自动化脚本/执行任务。
- 下一步建议：使用 `ai-apply-change` 且保持 `sdd.design-mode=playbook` 进入编码。
