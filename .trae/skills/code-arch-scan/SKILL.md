---
name: code-arch-scan
description: 在 profile 定义的多仓库代码库中扫描、审查、生成或更新架构文档时使用，特别适用于多后端中心、前端应用、网关、服务注册、配置表、动态路由或间接集成路径的系统。
version: 2.0.0
updated: 2026-06-15

---

# Code Architecture Scan

对 `project-profile.yaml` 描述的多仓库系统做架构扫描，生成或更新 `.ai-sdd/context/system/architecture/` 下的 Mermaid 架构文档。**由 profile 和源码证据驱动，不得写死任何项目名、仓库名、中心名、业务名或技术栈。**

## 核心原则

1. **Profile 优先**：仓库、显示名、类型、中心/层级、源码路径、GitNexus repo 参数均从 `project-profile.yaml` 派生。
2. **证据优先**：每个节点和边都记录证据来源（profile、源码路径、配置文件、GitNexus 结果、依赖清单、SQL/表配置、构建文件）。
3. **间接关系优先建模**：无直接代码调用不等于无关系。必须检查网关路由、服务注册、配置表、动态组件、规则配置、共享表、消息队列、批处理任务等间接组装路径。
4. **泛化优先**：只用 profile 中出现的名称；示例用 `<repo>`、`<frontend-repo>`、`<backend-center>` 等占位符。
5. **不臆造链路**：无法确认的关系写为候选边或待确认项，不画成确定调用链。
6. **不覆盖人工知识**：更新时保留已有人工补充，只改动本次证据支撑的段落或新增文件。

## 前置检查

### 1. 工作区与 profile

从工作区根读取 `project-profile.yaml`（不存在则停止并请用户提供路径），构建仓库表：

| 派生字段 | 规则 |
| --- | --- |
| `repo_name` | `repositories[].name` |
| `repo_path` | `repositories[].path`，相对工作区根 |
| `repo_type` | `repositories[].type`，如 `backend`、`frontend-*`、`components` |
| `repo_language` / `repo_framework` / `repo_role` | 对应字段，可为空 |
| `center_type` | `repositories[].center_type`，可为空时不臆造；`type=fullstack` 仓库改用 `center_types[]`（每项含 `type: BSV|PSV` + `role`） |
| `gitnexus_repo` | 优先 `gitnexus_index`，其次 `gitnexus_repo`；缺失时先消歧再决定是否用 `name` |

`architecture.backend_layers[]`、`frontend`、`database`、`paths`、`context_overrides` 存在即用、缺失即跳过。

GitNexus repo 消歧规则：

1. profile 显式提供 `gitnexus_index` / `gitnexus_repo` → 直接使用。
2. 未提供且可调用 `list_repos` → 检查索引中是否存在同名仓库。
3. 同名唯一 → 用 `repositories[].name`。
4. 同名不唯一 → 用工作区根 + `repositories[].path` 的绝对路径作 `repo`，并用一次轻量 `context`/`query` 验证。
5. 绝对路径不可用 → 停止完整扫描，要求补 `gitnexus_index`/`gitnexus_repo`；不得静默使用有歧义的仓库名。

### 2. GitNexus

完整扫描需要 GitNexus 查询能力（`query`/`context`/`cypher`/`impact`/`detect_changes`/`rename` 等，实际工具名以会话为准）。

- 每次调用必须显式传 `repo: <gitnexus_repo>`。
- 不可用时停止完整扫描；仅在用户明确同意时做"文件系统只读盘点"并标记为 partial。
- 本技能只生成文档，不对业务符号跑 impact。若需改代码/重命名/改接口，必须切换到编码/重构流程并先做 impact。

### 3. 输出目录

默认输出 `.ai-sdd/context/system/architecture/`（不存在可创建）。已有内容做增量更新：新增节点建新文档，已确认变化的节点更新，无法确认的历史内容保留并标注待复核。

## 执行流程

```text
Step 0: 读取 profile，建立仓库/层级/源码根/GitNexus repo 映射
Step 1: 逐仓库探索入口、模块、配置、数据访问、外部依赖
Step 2: 发现直接关系与间接关系，形成 evidence matrix
Step 3: 选择适用视角，生成顶层图和递归下钻文档
Step 4: 校验泛化性、证据覆盖和 Mermaid 语法，输出变更摘要
```

## Step 1：仓库探索

对每个仓库执行最小探索，不按固定项目结构臆断。

### 通用探索

1. 读构建/包管理文件：`pom.xml`、`build.gradle`、`package.json`、`pyproject.toml`、`go.mod`、`Cargo.toml` 等，按实际存在读取。
2. 列源码根：优先 profile 源码根；否则按语言/框架常见目录探测（`src/`、`src/main/java/`、`app/`）。
3. 查核心入口：`gitnexus_query({repo, query: "入口 路由 API service adapter controller handler gateway", limit: 10})`
4. 查配置与动态装配：`gitnexus_query({repo, query: "配置 路由 serviceCode gateway registry mapping xml properties yaml json 表配置 动态 分发", limit: 10})`
5. 查数据与外部交互：`gitnexus_query({repo, query: "DAO mapper SQL table entity model database queue topic job task external integration", limit: 10})`

### 前端仓库额外探索（`repo_type` 以 `frontend` 开头）

- 路由、菜单、页面入口、动态组件注册。
- API client/request wrapper/proxy 配置。
- 页面到 service code、接口路径、网关路径的映射。
- mock、环境配置、构建代理配置。

### 后端/中心仓库额外探索（`repo_type=backend`/`fullstack` 或 profile 标记为服务端）

- 对外入口：controller、adapter、service endpoint、RPC provider、消息消费者、定时任务。
- 业务层：service、manager、engine、processor、handler（以源码证据为准）。
- 数据层：DAO、mapper、repository、BO/entity/model、SQL、表配置。
- 远程依赖：RPC client、HTTP client、service factory、registry、配置中心引用。
- 动态分发：service code、operation code、scene code、rule/action mapping、流程/任务配置表。

`repo_type=fullstack` 仓库额外注意：

- 内含前端（h5/pc）+ PSV + BSV 组件，运行时独立部署，center 间调用走 CSF。
- 后端中心信息从 `center_types[]` 读取（每项含 `type` BSV/PSV 与 `role`）；前端组件类型从 `frontend_type`（h5|pc）读取。
- 架构图标注为"多层组件共存但运行时分离"。
- scope 派生：同时归入 backend scope + frontend-{frontend_type} scope。

### 共享组件库额外探索（`repo_type=components`）

- 导出面：package.json exports / Maven module 公开包 / index 文件导出清单。
- 消费方关系：哪些仓库通过 import / dependency 引入本组件库。
- 版本管理：changelog、版本号策略、发布配置。
- 架构图标注为"构建期依赖，无运行时远程调用"。
- scope 派生：归入独立 components scope。

## Step 2：关系发现

跨仓库关系分"确定边"（有可定位证据）和"候选边"（标注置信度和缺失证据）。

| 关系类型 | 证据来源 | Mermaid 边标签 |
| --- | --- | --- |
| `direct-call` | GitNexus 调用链、import、RPC/HTTP client、接口实现 | `调用` / `HTTP` / `RPC` |
| `gateway-route` | 前端代理、网关路由、service code 映射、入口配置 | `网关路由` |
| `service-registry` | 注册中心、服务工厂、provider/consumer 配置 | `服务注册` |
| `db-config-dispatch` | 配置表、SQL 初始化、字典表、规则表、流程表 | `配置分发` |
| `shared-data` | 多仓库访问同一表/库/实体主键 | `共享数据` |
| `message-event` | topic、queue、event、producer/consumer 配置 | `消息事件` |
| `batch-task` | job、task、scheduler、ET/批处理配置 | `批处理触发` |
| `external-system` | URL、SDK、外部服务配置、接口契约 | `外部集成` |

置信度：`HIGH`（源和目标实现都能定位）/ `MEDIUM`（源端配置能定位，目标端仅靠名称、编码或 profile 角色匹配）/ `LOW`（仅命名相似、注释、历史文档或不完整配置）/ `UNKNOWN`（证据不足，不画成确定边）。

**特别处理**：前端与后端、中心与中心可能无直接调用；若关系来自网关、配置表或服务注册，边必须标成对应关系类型，不能写成普通直接调用。

## Step 3：选择视角

"存在即分析，不存在不强加"。详细策略见 `references/perspective-guide.md`。

| 视角 ID | 生成条件 | 目的 |
| --- | --- | --- |
| `overall-architecture` | 始终生成 | 多仓库全景、层级和主要关系 |
| `module-capability` | 仓库数 >= 2 或有 role/center_type | 仓库/中心能力清单 |
| `entry-route-map` | 存在前端、网关、API 或入口配置 | 页面、接口、网关和入口映射 |
| `dynamic-dispatch-map` | 发现 service code、配置表、规则、注册中心、动态组件 | 动态组装与分发关系 |
| `request-lifecycle` | 能找到至少一条端到端证据链 | 请求/事件从入口到服务/数据的链路 |
| `data-ownership` | 存在数据库、DAO、mapper、repository 或 SQL | 数据归属、共享表和访问方向 |
| `dependency-map` | 仓库数 >= 2 | 编译依赖、运行时依赖、共享依赖 |
| `external-integrations` | 发现外部 URL、SDK、MQ、第三方服务 | 外部系统关系 |
| `frontend-page-map` | 存在前端仓库 | 页面、路由、组件和接口关系 |
| `batch-event-orchestration` | 发现任务、调度、MQ、事件消费者 | 后台任务和事件编排 |

指定 `--perspective` 时只处理指定视角及其必要支撑证据。

## Step 4：文档生成

按 `assets/templates/arch-doc-templates.md` 组织视角 README、节点下钻文档和 Mermaid 顶层调色板。

### 递归下钻停止条件

- 达到 `--depth`（默认 3）。
- 节点是外部系统、单文件适配器、简单包装、纯配置项。
- 继续拆分不能增加架构理解，只会罗列文件。
- 证据不足以支撑内部结构（此时写待确认项）。

### Mermaid 规范

- 节点 ID 用 kebab-case，与子目录名一致。
- 节点标签两行：`显示名\n路径或 profile 类型`。
- 边必须带标签，区分直接调用、网关路由、配置分发、共享数据、消息事件等。
- 大图超过 10 个节点时拆分或下钻。
- 候选关系用虚线，并在关系证据表标注置信度。

## Step 5：架构扫描自检

所有视角文档生成完毕后执行，基于代码对已生成文档做快速二次校验，发现遗漏的节点/关系、错误置信度和结构性盲点。

### 5.1 覆盖度检查

| 检查项 | 自检方式 |
| --- | --- |
| Profile 仓库全覆盖 | 每个仓库至少出现在一个视角节点清单；缺失仓库标注原因（无索引、`--repo` 限制等） |
| 孤立节点 | 无入边/出边的节点确认是否因间接关系（消息、配置）未画入；确实孤立则进待确认项 |
| 前端→后端连接 | 存在前端仓库时至少有一条经网关/代理/配置的连接；完全断连须说明理由 |
| 动态分发节点 | `dynamic-dispatch-map` 触发时，分发器（网关、工厂、规则引擎）必须作为独立节点，不能只画两端 |

### 5.2 关系置信度复核

对图中每条 `HIGH` 边抽检 2-3 条做快速代码验证（`gitnexus_context({name, repo})` 或 `gitnexus_query`）。证据实际不足则降为 MEDIUM 并更新关系证据表。

### 5.3 间接关系补查

对四类间接关系各做一次针对性查询，确认是否已覆盖（已覆盖即通过；未覆盖且有证据则补写到关系证据表）：

| 关系类型 | 补查查询 |
| --- | --- |
| 共享数据表 | `gitnexus_query({query: "DAO mapper SQL table entity shared", repo})`（每个后端仓库，检查是否多仓库写同一表） |
| 配置分发 | `gitnexus_query({query: "serviceCode operationCode sceneCode route dispatch config", repo})` |
| 消息/事件 | `gitnexus_query({query: "topic queue producer consumer listener event", repo})` |
| 批处理/定时 | `gitnexus_query({query: "job task scheduler cron ET batch", repo})` |

### 5.4 Mermaid 一致性

检查：节点 ID 与子目录名一致（用于下钻链接）；超过 10 节点的图已拆分或有下钻入口；候选关系（虚线）已在关系证据表标注置信度。

### 5.5 自检输出

在每个视角 README 末尾追加「架构自检记录」段落，结构见 `assets/templates/arch-doc-templates.md`。

## 参数

| 参数 | 必选 | 说明 |
| --- | --- | --- |
| `--profile` | 可选 | profile 路径；默认 `project-profile.yaml` |
| `--repo` | 可选 | 限定仓库名，必须来自 profile |
| `--perspective` | 可选 | 限定视角 ID，多个用逗号分隔 |
| `--depth` | 可选 | 下钻深度，默认 3，建议 1-5 |
| `--dry-run` | 可选 | 只输出计划和待写文件，不写入 |
| `--include-low-confidence` | 可选 | 是否把 LOW 候选关系写入图；默认只写入证据表 |

## 完成前自检

1. SKILL 和输出文档没有写死非 profile 读出的仓库名、中心名或项目名。
2. 每个 GitNexus 调用都用了 `gitnexus_repo`。
3. 每条边都有关系类型、置信度和证据。
4. 动态网关、配置表、服务注册、共享表、消息、批处理已被检查；未发现也在范围说明中写明。
5. 只读扫描没改代码；若改了，已转入对应编码流程并做 impact/detect_changes。
6. Mermaid 语法可渲染，节点 ID 与子目录一致。
