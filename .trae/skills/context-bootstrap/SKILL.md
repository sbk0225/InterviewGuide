---
name: context-bootstrap
description: 在 profile 定义的工作区中引导、扫描或丰富 `.ai-sdd/context/` 时使用，覆盖 source-reuse、scenario-mining、architecture-scan、code-discover、document-ingest 等模式。
version: 2.0.0
updated: 2026-06-15

---

# Context Bootstrap version 06050150

把初始 `.ai-sdd/context/` 补成可用上下文。默认只修改 `.ai-sdd/context/**` 和 `.ai-sdd/artifacts/context-bootstrap/**`；不改源码、profile、OpenSpec 或原始需求资料。

## 快速分派

先从 CLI 参数或用户输入识别模式。只执行命中的模式；不要跨模式混跑。

| 模式 | 触发 | 子流程/子技能 | 主要输出 |
| --- | --- | --- | --- |
| `source-reuse` | 有成熟来源工作区、复用旧 context | 读取 `references/source-reuse.md` | 通用业务/工程/SDD/安全上下文；相似架构下的技术架构候选 |
| `scenario-mining` | 挖掘场景、入口、playbook、code-pattern（`--entry [file]`；示例见工作区根 `scenarios.example.yaml`） | 本节 `## scenario-mining` + `references/scenario-mining.md` | `system/设计手册/`、`system/代码模式/` |
| `architecture-scan` | 架构扫描、系统全景、调用关系 | 唤起 `code-arch-scan` 后回填合并 | 已合并到 `context/system` 的架构文档；下钻详情仅作补充 |
| `code-discover` | API/接口/DAO/表/数据模型发现 | 唤起 `code-api-discover`、`code-table-discover` | `system/api-*`、`data/` |
| `document-ingest` | 把文档目录（缺省 `.ai-sdd/raw/`）导入 context | 把目录/文件清单一次性唤起 `context-update` | 经 `context-update` 合并到 business/data/system/engineering/security 等已有条目 |

无法判断模式时，停止并要求用户指定 `source-reuse`、`scenario-mining`、`architecture-scan`、`code-discover` 或 `document-ingest`。

## 通用前置

0. 检查初始 prompt 中是否含 `【用户补充说明 --prompt】` 字段（由 `aispec context bootstrap --prompt <text>` 注入）。若有，提取内容并在整个执行流程中优先参考——它可能包含来源/目标差异描述、架构挖掘注意点、playbook 生成要求、特殊迁移约束等；各子模式的 reference 文件会进一步说明如何使用它。
1. 读取目标 `project-profile.yaml`（**工作区根**，路径 `<目标工作区>/project-profile.yaml`，**不是** `.ai-sdd/project-profile.yaml`）、`.ai-sdd/context/context-index.yaml` 和 `.ai-sdd/context/` 目录结构。`source-reuse` 时来源 profile 为 `<来源工作区>/project-profile.yaml`；若 CLI prompt 含【CLI 已解析的工作区路径】，以其绝对路径为准。
2. 确认目标 GitNexus 可用于涉及代码证据的模式；若不可用，停止代码/架构事实写入。
3. 创建报告：`.ai-sdd/artifacts/context-bootstrap/<timestamp>-<mode>-report.md`。
4. 证据分级：

| 等级 | 来源 | 可写法 |
| --- | --- | --- |
| A | 目标 profile、源码、配置、GitNexus/API 查询 | 可写目标事实，标证据 |
| B | 目标目录名、文件名、注释、构建文件 | 写线索/候选/待确认 |
| C | 来源 context 的可泛化规律 | 写通用原则；目标事实需补证 |
| D | 命名推断、相似项目类比 | 只进报告或待确认 |
| X | 密钥、账号、生产地址、真实个人信息 | 不写入 context |

## 通用合并

1. 先按 `context-index.yaml` 定位已有条目。
2. 目标已有单文件：合并到合适章节。
3. 目标已有目录：先读 `README.md`，再更新最匹配子文件；没有子文件时新增。
4. 没有合适条目：新增文件或目录，并同步 `context-index.yaml`。
5. 目录型 context 必须维护 `README.md` 的文件清单和加载建议。
6. 新增或改变加载条件时，同步 index 的 `summary`、`scope`、`stage`、`load_policy`、必要 `triggers`。
7. 单文件超过约 500 行或主题发散时，优先转目录；影响较大时只记录拆分建议。

较大批量变更建议先落到 `.ai-sdd/artifacts/context-bootstrap/<timestamp>-<mode>-staging/`，检查后再同步；小范围明确修改可直接更新 context 与 index。

## `scenario-mining`

从指定入口或自动发现的代码路径中挖掘可复用的 **design playbook**（设计手册）和 **code-pattern**（代码模式），写入 `system/设计手册（design-playbooks）/` 和 `system/代码模式（code-patterns）/`。

详细子流程规则见 `references/scenario-mining.md`；本节定义执行框架和核心约束。

### 执行顺序

1. **识别子模式**：CLI 传了入口文件 → `entry-guided`；未传文件 → `open-discovery`。
2. **读取 scenarios.yaml**（仅 entry-guided）：按 `references/scenario-mining.md` §§1-3 完整解析（字段含义、action 锚点规则、match_condition 优先级）。
3. **逐入口下钻**：entry-guided 按 `references/scenario-mining.md` 的 Entry Guided / Repo-Only 挖掘策略处理；open-discovery 按 Open Discovery 节产出候选后逐一下钻（视为等效 scenario）。用 GitNexus 追踪调用链，记录证据，完成泛化抽象。
4. **跨场景聚类**（多 scenario 时）：所有 scenario 独立处理后，按 `references/scenario-mining.md` 聚类与数量规则做关联挖掘。
5. **生成 playbook 与 code-pattern**：按 `assets/templates/playbook-template.md` 和 `assets/templates/code-pattern-template.md` 生成；playbook 与 code-pattern 之间必须建立双向引用。
6. **质量检查与写入前 review**：先通过 `references/scenario-mining.md` 的「前置自省：通用性正面标准」自问——不通过则回到步骤 3 补充跨调用证据后重新生成；通过后逐项检查全局质量门禁（Q1-Q4）、模板检查点（P1-P9 / C1-C10）和写入前 review 清单。
7. **合并到 context**：按通用合并规则写入 `system/设计手册/` 和 `system/代码模式/`，同步 README 和 context-index。

### 门禁

1. 必须先读取 `references/scenario-mining.md` 获取完整规则细节。
2. 仅有 repo 的 entrypoint 不得要求用户补充，必须自主发现入口。
3. 纯命名推断不进正式 context；必须有真实代码证据支撑。
4. 单一项目特例不升级为通用模式；泛化时去除项目身份、具体编码、生产配置。
5. **调研过程中发现的代码、注释、参数约定、调用规则、字段映射、返回结构不具有天然通用性**——不得直接当作通用知识写入产物；必须对比多个 callers/callees 验证跨场景一致性后，归纳为占位变量形式的通用约定。必须使用的硬编码值须附带含义说明和替换/裁剪指南。
6. **entry-guided 模式下，每个 scenario 必须独立生成 playbook/code-pattern，禁止跨 scenario 合并。**
7. 每个产物必须先通过「前置自省：通用性正面标准」自问，再通过全局质量门禁（Q1-Q4）和模板检查点（P1-P9 / C1-C10）后才可写入 context。

## `architecture-scan`

`architecture-scan` 不在本技能内手写扫描细节，必须唤起并遵守 `code-arch-scan`。但 `code-arch-scan` 是证据生产/视角下钻子技能，不是最终交付边界；本模式完成的硬条件是把子技能输出回填并合并到目标 `.ai-sdd/context/system/` 的正式上下文。

执行顺序：

1. 定位当前 skills 根目录下的 `code-arch-scan/SKILL.md`；读取其 `references/perspective-guide.md`。
2. 将目标 profile、仓库清单、GitNexus repo 消歧、动态网关/配置/共享表/消息/批处理发现交给 `code-arch-scan` 处理。
3. 接收 `code-arch-scan` 的视角输出、节点证据、关系证据、置信度和待确认项。
4. 读取目标已有 `context/system` 架构类文档和目录 README，按下表选择合并目标。
5. 将子技能输出改写为正式 context 段落、表格、Mermaid 或引用，合并到选中的 system 文档。
6. **code-arch-scan 的全部内容必须合并到 `system/` 下**，禁止保留或新建 `system/architecture/` 目录作为下钻/补强入口；如需保留完整视角图或递归下钻细节，将其作为跳转/引用挂到对应 system 文档内或 `system/` 下新建的架构文档中。
7. 在报告中记录“子技能输出 -> 合并目标 context -> README/index 更新状态”。

优先写入已有 system 上下文：

| code-arch-scan 输出 | 首选目标 |
| --- | --- |
| `overall-architecture` | `system/系统整体架构（architecture-overview）.md` |
| `module-capability` | `system/系统模块与能力视图（system-structure-capability）.md` |
| `entry-route-map`、`dynamic-dispatch-map`、`request-lifecycle` | `system/系统交互关系与调用链（integration-map）.md` |
| `data-ownership` | 相关 `data/` 条目；system 只保留摘要和跳转 |
| `dependency-map` | `system/系统整体架构（architecture-overview）.md` 或新增 architecture 子文档 |
| `external-integrations`、`batch-event-orchestration` | `system/系统交互关系与调用链（integration-map）.md` |
| `frontend-page-map` | 前端相关 system 文档；无合适目标则新增 |

没有合适目标时，**直接在 `system/` 下新建架构文档**，不得新建 `system/architecture/` 等子目录：

```text
.ai-sdd/context/system/<中文（english）>.md
```

- 文件名格式必须是 `中文（english）>.md`，例如 `系统部署与运维视图（deployment-and-operations）.md`。
- 新建文档必须在 `.ai-sdd/context/context-index.yaml` 注册为单文件条目（非目录型），并按需补充 `summary`、`scope`、`stage`、`load_policy`、`triggers`。
- 单一文档承载可加载的架构摘要、视角索引、合并说明和加载建议；不得再生成 `<perspective-id>/README.md` 等下钻目录。
- 输出中的每条边保留关系类型、置信度和证据；动态配置关系不得改写为直接调用。

若 system 文档已有 `source-reuse` 架构段落，不覆盖；追加“目标代码证据/architecture-scan 补证”并列冲突表：来源表述、目标证据、处理方式。

### `architecture-scan` 合并门禁

1. 禁止在生成 `system/architecture/` 子目录（含 `<perspective-id>/README.md` 或多个下钻文件）后结束；`system/architecture/` 目录及其下钻文件**不得作为最终交付物**保留。
2. `code-arch-scan` 的每个适用视角都必须映射到 `system/` 下一个正式 system 合并目标（已有 system 文档优先；没有合适合并目标时按“新建单文件并注册”流程在 `system/` 下创建 `中文（english）>.md`）；若某视角只适合保留为下钻详情，必须在合并目标中写摘要和跳转链接。
3. 对已有 `architecture-overview`、`system-structure-capability`、`integration-map` 等 system 文档的工作区，至少更新其中一个正式文档；本次合并的所有产物都必须落在 `system/` 下，不得落在 `system/architecture/**` 或其它子目录。
4. 合并时保留关系类型、置信度和证据；不得把动态网关、配置分发、服务注册、共享数据误写成直接调用。
5. 最终报告和最终回答必须列出：`code-arch-scan` 输出视角、已合并到的 system 文件（含本次新建的 `中文（english）>.md`）、README/context-index 更新情况；如出现任何 `system/architecture/**` 残留，立即标记为违规并清理。

## `code-discover`

`code-discover` 只做分派和合并，不复刻子技能逻辑。

1. API 与接口下钻：唤起 `code-api-discover`。
2. DAO/BO/IValue/Engine/Mapper/表发现：唤起 `code-table-discover`。
3. 若只要求 API 或只要求数据层，只执行对应子技能。
4. 子技能要求候选确认时可以暂停；确认前只写预览和报告。
5. 将子技能输出合并到：
   - `.ai-sdd/context/system/api-catalog/`
   - `.ai-sdd/context/system/api-drilldown/`
   - `.ai-sdd/context/data/`
6. 同步相关目录 `README.md` 与 `context-index.yaml`。

## `document-ingest`

`document-ingest` 把文档目录里的原始资料整体交给 `context-update` 子技能消化进 `.ai-sdd/context/`。本模式只做“目录清点 + 一次性委托 + 汇总报告”，**必须委托 `context-update`**，不得在本技能内另写转换、理解、分类、合并、索引逻辑。

### 输入

| 输入 | 说明 |
| --- | --- |
| 文档目录（可选） | 用户或 CLI `--docs [dir]` 指定；缺省时默认 `.ai-sdd/raw/` |

- 指定目录但不存在：停止并提示。
- 缺省且 `.ai-sdd/raw/` 为空或不存在：停止并提示用户先把文档放入 `.ai-sdd/raw/`，或用 `--docs <dir>` 指定其它目录。
- 本模式基于文档、不依赖代码证据；“通用前置”第 2 步（GitNexus 可用性）不适用，可跳过；报告中“GitNexus 查询效果”标 `N/A`。

### 执行顺序

1. 清点目标目录（含子目录）下的待处理文档，列出文件清单（文件名、格式、是否需转换）。无文件时停止并在报告说明。
2. 把整个目录（或文件清单）**一次性**委托 `context-update`：
   - 定位当前 skills 根目录下的 `context-update/SKILL.md`，按其完整步骤执行。
   - **无需逐个文件循环调用**；`context-update` 的全部规则（合并策略、保真规则、拆分规则、索引同步、遗漏自检等）完整适用，本技能不重复约束。
3. `context-update` 在合并计划处要求确认时，按其交互暂停；确认前只写预览与报告。
4. 处理完成后，把"文档 → `context-update` 合并目标 → index/README 更新状态"汇总进本模式报告的"子技能输出"表。

### 门禁

1. 必须委托 `context-update`，不得在本技能内另写转换/分类/合并流程。
2. 与项目开发无关的文档由 `context-update` 跳过；本模式报告汇总跳过文档与原因。
3. 最终报告与最终回答必须列出：处理的文档清单、各自合并到的 context 文件、跳过的文档与原因、`context-update` 标记的"建议新建/待人工确认"项。

## GitNexus 降级

GitNexus `query` 空结果不代表无链路。按顺序降级：`query -> context -> impact -> rg 文件/符号搜索 -> 源码核对`。降级结果写入报告；只有命名线索时，不进入正式事实正文。

所有 GitNexus 调用必须指定从 profile 或子技能消歧后的 `repo` 参数。

## 最终自检

完成前检查：

1. 只修改允许范围。
2. 无证据事实没有进入正式 context。
3. 旧项目身份、特定省份、特定仓库名没有被写成通用事实。
4. `architecture-scan` 已唤起 `code-arch-scan`，且子技能输出已**全部**合并到 `system/` 下（已有 system 文档优先，没有合适合并目标时新建 `system/<中文（english）>.md` 并注册到 `context-index.yaml`）；不允许保留或新建 `system/architecture/**` 子目录。
5. `code-discover` 已唤起对应 `code-*-discover` 子技能。
6. `scenario-mining` 已按本节与 reference 执行：entry-guided 已消费 scenarios.yaml（含 `match_condition`、repo-only 入口）；open-discovery 未误读 yaml；候选 review 完成，未把单一特例升级为通用模式；调研链路上的代码/注释已通过跨调用验证后才归纳为通用约定；生成的 playbook/code-pattern 已通过前置自省（通用性正面标准）、模板检查点（P1-P9 / C1-C10）和全局质量门禁（Q1-Q4），裁剪指南、不适用场景、协同引用均已到位；硬编码值附带含义说明与替换指南；代码骨架保持极简，未复制源码实现到 context。
7. `source-reuse` 已按 `references/source-reuse.md` 完成 business/sdd/engineering/security 逐文档评估；报告含执行摘要（高/中置信度分组）与用户重点检查清单。
8. `document-ingest` 已把目录/文件清单一次性委托 `context-update`，未逐个文件循环调用，也未在本技能内另写转换/分类/合并流程。
9. `README.md`、`context-index.yaml`、报告同步完成。
10. `context-index.yaml` 中所有 `path` 存在。

## 报告模板

```markdown
## 前置检查
| 检查项 | 结果 | 说明 |
| --- | --- | --- |

## 模式输入与分析摘要
| 维度 | 输入/证据 | 发现 | 处理策略 |
| --- | --- | --- | --- |

## GitNexus 查询效果
| 查询 | 结果 | 降级/核对动作 |
| --- | --- | --- |

## 本次生成/修改的上下文
| 类型 | 路径 | 变更摘要 | 证据来源 | 可信度 |
| --- | --- | --- | --- | --- |

## 子技能输出
| 模式 | 子技能 | 子技能输出 | 合并到的正式 context | 待确认 |
| --- | --- | --- | --- | --- |

## 未写入正式 context 的候选内容
| 内容 | 原因 | 建议 |
| --- | --- | --- |

## 需要人工补充或确认
| 问题 | 影响 | 建议补充方式 |
| --- | --- | --- |
```

结束时说明已更新的 context 文件、仅写入报告的内容、仍需人工确认的信息。
