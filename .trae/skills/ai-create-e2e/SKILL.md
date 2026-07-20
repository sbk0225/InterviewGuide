---
name: ai-create-e2e
description: "AI 增强的 E2E 用例与工具集生成技能：根据当前 OpenSpec change 的 proposal/specs、代码库结构、context/engineering 测试策略与 E2E 最佳实践，生成完整 E2E 用例清单、接口链路、测试数据、手工验证清单和可选 Playwright 脚本草稿。用于 'ai create e2e'、'生成 E2E'、'创建端到端用例'、'E2E 工具集'、'根据 change 写 E2E 案例' 等场景。"
argument-hint: "<change-name> [--automation|--manual-only]"
version: 2.0.0
updated: 2026-06-15

---

# AI 创建 E2E 用例与工具集（ai-create-e2e）

基于 OpenSpec change 的 proposal/specs、项目上下文、真实代码结构和测试策略，生成可审核、可执行、可追溯的 E2E 用例与配套工具制品。所有产物默认落盘到 `project-profile.yaml -> paths.e2e_directory`，不写入业务仓库。全程中文交互。

---

## 触发方式

- `/ai-create-e2e <change-name>`
- `/ai-create-e2e <change-name> --automation`
- `/ai-create-e2e <change-name> --manual-only`
- “生成 E2E” / “创建 E2E 用例”
- “生成 E2E 工具集”

---

## 输入参数

| 参数 | 必填 | 说明 | 默认值 |
|---|---|---|---|
| `change-name` | 否 | 目标 OpenSpec change 名称；省略时交互式选择 | — |
| `--automation` | 否 | 生成 Playwright 自动化脚本草稿与运行说明 | 默认不生成脚本 |
| `--manual-only` | 否 | 只生成 Markdown 用例、数据、接口链路和手工验证清单（无脚本） | 省略 `--automation` 时的默认行为，无需显式传入 |

若用户**未传入** `--automation` 参数，遵循 `.ai-sdd/context/engineering/测试策略与规范（testing-strategy）.md`：**默认生成 E2E 用例清单，不自动生成 Playwright 脚本**。如用户说"工具集""脚本草稿""自动化""Playwright"但**未传入 `--automation`**，先用 ask-questions 工具确认是否生成脚本草稿；确认后脚本草稿也只落盘到 `paths.e2e_directory`。**若用户已显式传入 `--automation` 参数，直接进入脚本草稿生成流程，无需 ask-questions 二次确认**。

---

## 输出产物

所有产物默认写入 `project-profile.yaml -> paths.e2e_directory` 解析后的目录。当前项目画像中的配置为：

```text
.ai-sdd/artifacts/changes/{change-name}/e2e/
```

该路径示例只代表当前画像文件快照；实际执行时必须重新读取 `project-profile.yaml`，以 `paths.e2e_directory` 为唯一来源，替换 `{change-name}` 后落盘。若技能文档中的示例路径与画像配置不一致，优先使用画像配置，并在最终回复中说明差异。

必生成：

| 文件 | 内容 |
|---|---|
| `README.md` | 本次 E2E 资产索引、适用范围、执行顺序、人工确认点 |
| `e2e-cases.md` | E2E 用例矩阵，覆盖主流程、异常流、边界流、回归/冒烟候选 |
| `interface-chain.md` | 前端页面/组件 → API 调用 → PSV → BSV/中心能力的链路映射 |
| `test-data.md` | 脱敏或虚构测试数据、前置条件、Mock/下游返回样例、待确认数据 |
| `manual-validation.md` | 手工验证步骤、观察点、证据采集要求、无法自动化风险 |
| `coverage-trace.md` | proposal/specs 场景到 E2E 用例的追溯矩阵 |

按需生成：

| 文件/目录 | 触发条件 |
|---|---|
| `automation-plan.md` | 用户要求评估自动化可行性，或存在可稳定自动化的页面主流程 |
| `playwright-drafts/` | 用户明确要求或确认生成 Playwright 脚本草稿 |
| `fixtures/` | 自动化草稿需要结构化 fixture 或 Mock 数据时 |

禁止默认写入：

- 前端仓库 `docs/testing/e2e/`
- 业务仓库 `test/`、`test/report/`
- 任何生产账号、真实手机号、身份证、token、生产连接串

模板资源：生成上述制品时优先使用 [README 模板](./assets/README-template.md)、[E2E 用例模板](./assets/e2e-cases-template.md)、[接口链路模板](./assets/interface-chain-template.md)、[测试数据模板](./assets/test-data-template.md)、[手工验证模板](./assets/manual-validation-template.md)、[覆盖追溯模板](./assets/coverage-trace-template.md)；若用户确认生成自动化草稿，再使用 [自动化计划模板](./assets/automation-plan-template.md)。

---

## 全流程概览

```text
选择 change
  |
  v
Phase 1: 前置校验与上下文加载
  |
  v
Phase 2: 从 proposal/specs 提取 E2E 场景
  |
  v
Phase 3: 代码现实校准（页面、路由、接口链路、仓库归属）
  |
  v
Phase 4: 设计 E2E 用例矩阵与数据准备
  |
  v
Phase 5: 生成配套工具制品（执行说明、链路图、验证清单、可选脚本草稿）
  |
  v
Phase 6: 自检、交互确认、落盘
```

---

## Phase 1：前置校验与上下文加载

### 1.1 确认目标 change

若用户提供 `change-name`，直接使用。

若未提供，运行：

```bash
openspec list --json
```

使用 ask-questions 工具让用户选择活跃 change。推荐项优先级：

1. proposal/specs 已完成，design/tasks 未必完成的 change。
2. 最近修改的 change。
3. 名称与用户描述最匹配的 change。

### 1.2 校验 OpenSpec 制品

运行：

```bash
openspec status --change "<change-name>" --json
```

检查：

| 条件 | 处理 |
|---|---|
| change 不存在 | 终止，提示先创建 change |
| proposal 不存在或未完成 | 终止，提示先运行 `ai-proposal-change` |
| specs 不存在或未完成 | 终止，提示运行 `ai-proposal-change` 生成 proposal + specs（specs 子流程已并入 `ai-proposal-change`，无需单独运行 specs 流程） |
| design/tasks 存在 | 可读取作为辅助上下文，但不得把它们作为唯一依据 |


### 1.3 加载必需上下文

读取：

- `project-profile.yaml`
- `openspec/changes/<change-name>/proposal.md`
- `openspec/changes/<change-name>/specs/` 下所有 spec 文件
- `openspec/changes/<change-name>/design.md`（若存在）
- `openspec/changes/<change-name>/tasks.md`（若存在）
- `.ai-sdd/context/context-index.yaml`
- `.ai-sdd/context/engineering/测试策略与规范（testing-strategy）.md`
- `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md`
- `.ai-sdd/context/sdd/开发任务分解清单（task-checklist）.md`

若 `.ai-sdd/context/changes/<change-name>/` 存在，优先读取其中 README 或与测试、原型、设计约束相关的文档。

### 1.4 推断 scope 与仓库

从 proposal/specs/design 中抽取影响范围。**禁止在本技能中硬编码仓库名清单或 scope 推断表**；运行时按以下顺序解析：

1. 读取 `project-profile.yaml` 的 `scopes[]`；若 profile 未显式声明，则按 `repositories[].type` 派生（scope 名为 backend / frontend-h5 / frontend-pc / components；`type=fullstack` 的仓库同时归入 backend + frontend-{frontend_type}，规则见 `_shared/sdd-profile-runtime.md`）。得到 scope 名称、kind、description 及 `repositories[]`。
2. 读取 `project-profile.yaml -> repositories[]`，得到每个仓库的 `name`、`type`、`framework`，以及（type=backend 时）`center_type`（BSV/PSV）与 `role`，（type=fullstack 时）`frontend_type`（h5|pc）、`frontend_framework`（Vue|React|JSP+jQuery|Tapestry+jQuery|WADE）、`frontend_source_root` 与 `center_types[]`（每项含 type: BSV|PSV + role），或（type=components 时）`role`（描述组件库能力）。
3. 把上述信息组合成一张「scope/center → repository」候选表（运行时生成，不写入文档），与 proposal/specs/design 中提到的页面、业务能力、中心名词逐一匹配。
4. 无法判断时进入交互式询问，不得擅自选定仓库。

GitNexus 工具调用必须指定 `repo` 参数：`repo` 取自命中仓库的 `gitnexus_index`（缺省则取 `name`）。禁止在本技能中预先列出具体 repo 字符串。

### 1.5 前端范围判断与产物策略

根据 scope 推断结果确定产物策略：

- **涉及前端页面（含 `frontend-pc` 或 `frontend-h5`）**：生成完整 E2E 工具集（`e2e-cases.md` + `interface-chain.md` + `test-data.md` + `manual-validation.md` + `coverage-trace.md`），按需生成 Playwright 草稿。
- **仅共享组件库（scope 含 `components` 且无前端 scope）**：生成 `manual-validation.md`（含消费方联调清单、导出面/版本兼容性检查），不生成 `e2e-cases.md` 和 Playwright 草稿。若 design 列出消费方，在验证清单中逐仓库列出需回归的引用点。
- **纯后端变更（scope 不含任何前端或 components 类型）**：**采用接口级验证模式**（固定行为，由 scope 静态判定，非运行时切换），生成 `interface-chain.md` + `manual-validation.md`，不生成 `e2e-cases.md` 和 Playwright 草稿。向用户说明："本次 change 无前端页面改动，已切换为接口级手工验证模式，生成 interface-chain.md 和 manual-validation.md。"
- **任何情况都提供有用产物**：不终止流程，始终向前推进。

### 1.6 E2E 目录已有产物检查

完成上下文加载后，独立检查 `paths.e2e_directory`（替换 `{change-name}`）是否已有产物：

```bash
find "<resolved-e2e-directory>" -maxdepth 1 -type f 2>/dev/null | head -5
```

- 若目录为空或不存在：正常继续。
- 若目录已有文件：使用 ask-questions 工具询问：
  - **覆盖重写**：删除旧文件，全量重新生成。
  - **追加新版本**：在已有文件末尾追加版本段落，不删除原有内容。
  - **取消**：终止流程，保留现有产物。

---

## Phase 2：从 proposal/specs 提取 E2E 场景

### 2.1 提取业务能力与用户路径

从 proposal/specs 中提取：

- 新增或修改的业务能力。
- 用户角色、权限、入口页面、操作步骤。
- 系统状态变化、订单/工单/成员关系/规则校验等结果。
- 前置条件：用户状态、产品订购状态、关系类业务对象（如家庭网/虚拟网；具体业务对象按本省 `.ai-sdd/context/business/` 中领域术语为准，不同省份可能使用不同名称）、权限、区域、渠道。
- 明确的异常与边界：缺参、重复操作、成员数量上限、无权限、下游失败、规则不通过。

形成“候选 E2E 场景池”，每条至少包含：

```text
场景 ID / 场景名称 / 来源 spec / 用户入口 / 业务动作 / 预期状态变化 / 涉及仓库 / 风险等级
```

### 2.2 按 E2E 类型分类

必须覆盖：

- 主流程：用户可完成核心业务闭环。
- 异常流：规则校验失败、接口失败、无权限、必填缺失等可观察失败。
- 边界流：数量、状态、时间、重复提交、空数据。
- 回归流：本次变更可能影响的已有页面或关键接口。
- 冒烟候选：最小路径，可供 QA 快速确认页面与接口未断。

### 2.3 控制用例粒度

用例粒度规则：

- 一个用例只验证一个清晰业务结果。
- 同一页面不同规则分支拆成不同用例。
- 不把多个无依赖操作堆在一个超长用例中。
- 对复杂链路使用“主用例 + 数据准备 + 后置检查”结构。
- 不写“检查是否正常”，每个预期结果必须可观察、可判定。

---

## Phase 3：代码现实校准

目标：让 E2E 用例贴近真实页面、路由、接口和仓库结构。

### 3.1 前端现实校准

若 scope 涉及 `frontend-pc` 或 `frontend-h5`：

1. 查找页面入口、路由、组件、API 调用文件。
2. 识别页面操作控件、表单字段、查询条件、按钮、弹窗、状态展示。
3. 记录真实文件路径和模块归属，路径必须带仓库前缀。
4. 若找不到页面或路由，标注为“待确认”，不得臆造路径。

优先使用：

- `search_subagent` 做只读代码探索。
- `rg` / `grep_search` 查找页面标题、serviceCode、接口名、路由名。
- GitNexus 查询真实流程，调用时必须指定对应 `repo`。

### 3.2 后端接口链路校准

根据 specs/design 中的接口、serviceCode、SV 方法名，识别：

- 前端 API 方法与请求参数。
- PSV 对外接口与输出模型。
- PSV 调用的 BSV/下游中心接口。
- 后端中心归属：V2.1 起取自 `project-profile.yaml -> repositories[*]` 中 `type=backend` 且含 `center_type` 的条目，以及 `type=fullstack` 且含 `center_types[]` 的条目（运行时动态枚举，不在本技能中硬编码具体中心名）。
- 关键状态字段或规则校验点。

若使用 GitNexus：

```text
gitnexus_query({query: "<业务关键词或接口名>", repo: "<repo>"})
gitnexus_context({name: "<类名或方法名>", repo: "<repo>"})
```

不得省略 `repo` 参数。

### 3.3 数据与环境约束校准

识别：

- 是否需要特定用户状态、订购状态、成员关系、区域、渠道。
- 是否依赖外部系统、网关配置、DB 配置或人工准备。
- 是否可用 Mock 数据替代。
- 是否存在敏感数据风险。

所有样例数据必须脱敏或虚构。未知枚举、字典、配置值统一列入“待确认数据”，不得自行编造。

---

## Phase 4：设计 E2E 用例矩阵

### 4.1 e2e-cases.md 必填字段

用例字段以 [E2E 用例模板](./assets/e2e-cases-template.md) 中的「字段定义」节为准；本 SKILL 不在此处重复字段表，避免与模板偏离。生成用例时直接读取模板，按 Phase 4.2 / 4.3 准则填充。

### 4.2 覆盖准则

最低覆盖要求：

- 每个用户可见核心能力至少 1 条主流程。
- 每个关键业务规则至少 1 条异常或边界用例。
- 每个新增/修改的前端入口至少 1 条冒烟候选。
- 每个新增/修改的接口链路至少被 1 条用例覆盖。
- 每个高风险数据状态变化至少有后置检查。

若无法达到，必须在 `coverage-trace.md` 中列出缺口和原因。

### 4.3 E2E 最佳实践

用例设计遵循：

- 用户视角优先，按真实业务动作组织步骤。
- 断言稳定可观察结果，避免依赖易变样式或非业务文案。
- 数据隔离，避免多个用例共享会互相污染的状态。
- 对异步结果写清等待条件、刷新点和最终状态。
- 对外部依赖写清 Mock、人工配置或不可自动化原因。
- 把高价值主路径标记为冒烟候选，把脆弱路径保留为手工验证。

### 4.4 生成 e2e-cases.md

完成用例矩阵设计后，使用 [E2E 用例模板](./assets/e2e-cases-template.md) 生成 `e2e-cases.md`，并写入 `<resolved-e2e-directory>/e2e-cases.md`：

- 按"主流程 → 异常流 → 边界流 → 回归/冒烟候选"分组排列。
- 每条用例包含 4.1 中全部必填字段，无法确认的字段写"待确认"，不得留空。
- 在文件末尾追加统计摘要：总用例数、P0/P1/P2 分布、冒烟候选数、待确认项数。

---

## Phase 5：生成配套工具制品

### 5.1 README.md

包含：

- 本次 E2E 范围。
- 产物列表与用途。
- 推荐执行顺序。
- 自动化脚本是否生成及原因。
- 未覆盖风险与人工确认点。

### 5.2 interface-chain.md

按需读取 [interface-chain 模板](./assets/interface-chain-template.md)，按其结构组织链路、仓库前缀、类/文件路径与待确认节点。

### 5.3 test-data.md

按需读取 [test-data 模板](./assets/test-data-template.md)，按其结构组织数据集字段与待确认项。

### 5.4 manual-validation.md

记录无法或暂不自动化的检查：

- 外部系统联调。
- 网关/菜单/权限配置。
- 真实 DB 或运维配置。
- 异步任务最终一致性。
- 需人工截图或日志证据的检查。

### 5.5 coverage-trace.md

基于 Phase 2 提取的候选场景池与 Phase 4 生成的用例矩阵，生成覆盖追溯文档：

- 每条 proposal/spec 场景映射到一个或多个用例 ID；若无覆盖，标注"未覆盖 — 缺口 GAP-xxx"及风险等级。
- 每个新增/修改的接口链路被哪些用例覆盖。
- 汇总覆盖缺口表，列出原因与建议。
- 使用 [覆盖追溯模板](./assets/coverage-trace-template.md)。

### 5.6 automation-plan.md（可选）

当用户要求自动化评估或生成脚本草稿时，先产出自动化计划：

- 适合自动化的用例列表。
- 暂不适合自动化的用例及原因。
- 推荐选择器策略：优先稳定语义、表单字段、业务按钮；避免易变 DOM 层级。
- fixture 与 Mock 策略。
- 本地运行前置条件。

### 5.7 Playwright 草稿（可选）

在以下情况下生成：（1）用户显式传入 `--automation` 参数；（2）用户通过 ask-questions 确认生成。要求：

- 生成到解析后的 e2e 目录下的 `playwright-drafts/` 子目录（即 `<resolved-e2e-directory>/playwright-drafts/`）。
- 标明“草稿，不默认纳入 CI”。
- 不写入前端仓库测试目录。
- 不硬编码真实账号、token、生产 URL。
- 若无法确认启动命令或 URL，保留 TODO 并在 README 中列为待确认。

---

## Phase 6：自检、交互确认、落盘

### 6.1 自检清单

落盘前逐项检查：

- [ ] 已读取 proposal 和 specs，且每个关键场景都有追溯。
- [ ] 已读取测试策略与工作区布局规范。
- [ ] 已读取 `project-profile.yaml`，并将实际落盘目录与 `paths.e2e_directory` 解析结果核对一致。
- [ ] 产物路径使用 `paths.e2e_directory`，不带 `{repo}`；当前画像示例为 `.ai-sdd/artifacts/changes/{change-name}/e2e/`。
- [ ] 用例标注了前端仓库、后端中心、接口链路和数据准备。
- [ ] 主流程、异常流、边界流、回归/冒烟候选覆盖合理。
- [ ] 步骤与预期结果可执行、可观察、可判定。
- [ ] 测试数据脱敏或虚构，未知枚举/配置已列为待确认。
- [ ] 未生成 CSF 集成冒烟、真实 DB 自动集成测试、生产环境调用。
- [ ] 未默认写入业务仓库或前端仓库测试目录。
- [ ] 若生成 Playwright 草稿，已获得用户确认或用户明确要求。

### 6.2 交互确认

保存前，如果存在以下情况，使用 ask-questions 工具询问：

- 是否覆盖已有 E2E 产物。
- 是否生成 Playwright 草稿。
- 无法确认目标前端仓库或页面入口。
- 关键测试数据/枚举/权限需要用户补充。

问题要少而具体，每次最多 3 个。

### 6.3 落盘规则

1. 解析 `project-profile.yaml -> paths.e2e_directory`，替换 `{change-name}`。
2. 校验解析后的目录是 change 级目录，不包含 `{repo}`；当前项目画像应解析为 `.ai-sdd/artifacts/changes/<change-name>/e2e/`。
3. 若画像路径与技能文档示例不一致，使用画像路径，不使用文档示例硬编码路径。
4. 创建目录。
5. 使用 `apply_patch` 或文件创建工具写入新产物。
6. 若修改已有产物，保留用户未要求覆盖的内容；必要时追加版本段落。
7. 完成后运行只读检查，其中 `<resolved-e2e-directory>` 必须是第 1 步解析出来的真实目录：

```bash
find "<resolved-e2e-directory>" -maxdepth 3 -type f | sort
```

### 6.4 完成输出

最终回复包含：

- 生成的文件列表。
- 覆盖的核心 E2E 场景数量与类型分布。
- 自动化脚本是否生成及原因。
- 待确认项。
- 建议下一步：执行人工评审、补齐测试数据、或在实现后运行 `ai-verify-change`。

---

## 失败与降级策略

| 问题 | 处理 |
|---|---|
| GitNexus 不可用 | 使用 `rg` / `grep_search` / 代码阅读降级，记录准确性风险 |
| 找不到前端页面 | 不编造路径，生成“待确认页面入口”并询问用户 |
| specs 缺少用户路径 | 从 proposal 推断候选场景，并在 `coverage-trace.md` 标注“需求需补充” |
| 无法确认测试数据 | 使用虚构占位数据，列入 `test-data.md` 待确认 |
| 自动化条件不足 | 只生成 `automation-plan.md`，不生成脚本草稿 |

---

## 质量门槛

产物必须满足：

1. **可追溯**：每条用例能追溯到 proposal/specs 的具体能力或场景。
2. **可执行**：步骤按真实页面/接口顺序描述，前置条件清晰。
3. **可判定**：预期结果包含页面、接口或状态变化的明确断言。
4. **可维护**：用例按业务能力分组，ID 稳定，数据集单独维护。
5. **合规安全**：无真实敏感数据，无生产连接信息，无未经确认的真实调用。
6. **工程一致**：路径、仓库名、产物目录符合 `project-profile.yaml` 与 `.ai-sdd/context/` 规范。

若任一质量门槛不满足，不得宣称完成；必须在最终回复中列出缺口和修复建议。