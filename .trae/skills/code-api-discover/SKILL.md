---
name: code-api-discover
description: 在 profile 定义的多仓库工作区中调研可复用 API 候选、选择接口/方法目标、对方法调用链做下钻、或检查 API 涉及哪些数据表时使用。覆盖前端/后端/跨中心各层级的可调用接口。
version: 2.0.0
updated: 2026-06-15

---

# API 接口重用调研（API Discovery）

根据需求调研各架构层次中可复用的 API 接口，输出候选清单，经用户确认后按 `references/api-drilldown.md` 子流程对目标方法深度下钻，并生成/更新本地 `api-drilldown` 文档与索引。

所有项目特定信息（架构层次、仓库、GitNexus repo 名等）运行时从工作区根 `project-profile.yaml` 现读现用。

## 产物边界（硬规则）

标准动作：**候选发现 → 用户确认 → 方法级 drilldown → 更新 api-drilldown 方法文档和层级 README**。

唯一允许写入 `.ai-sdd/context/` 的产物：

1. 用户确认执行 Step 6 后，为每个选中方法写入 `<api_drilldown_root>/<module>/<interface_fqcn>/<method>.md`。
2. 创建或更新 `<api_drilldown_root>/<module>/README.md` 的方法索引行。

**必须确保对应的方法独立文档已生成并存在，才可以在 `README.md` 中添加或更新方法清单；禁止只在 `README.md` 中添加方法清单，却不挖掘并生成该方法文档。**

候选清单只用于确认下钻目标，不是 context 事实。**不得**把 Step 1-5 的候选清单保存为 API 列表、API catalog、`context-index.yaml` 条目或通用 context 文档；也不得调用 `context-update` 消化候选清单。

用户选择"仅汇报"时，停在会话级汇报，**不写文件**。若用户额外要求保存候选清单，先说明这不是标准产物；经确认后只能写到当前 change 的 `.ai-sdd/requirements/<change-name>/discover-*.md`，不能写入 `.ai-sdd/context/`。

## 输入

| 参数 | 必选 | 说明 |
| ---- | ---- | ---- |
| 需求描述 | 建议 | 需求简述或文档路径，用于筛选相关接口 |
| 目标层次 | 可选 | 限定层次 alias 或 kind（必须来自 profile），默认全层次 |
| 仓库名称 | 可选 | 限定仓库名、路径或 GitNexus repo 名 |
| 接口/类名 | 可选 | 限定接口或类名，可为简称或 FQCN |
| 方法名 | 可选 | 限定具体方法名 |
| `--limit` | 可选 | 候选接口总量上限，默认 **100** |
| `mode` | 可选 | 下钻精度：`simple`（默认，仅查签名与文档，跳过递归追踪与 VO 验证）/ `deep`（完整调用链与数据表分析） |

## 前置检查

### MCP 工具可用性

读取任何配置前，先确认 GitNexus MCP 工具可调用（`mcp__gitnexus__query` / `mcp__gitnexus__context` / `mcp__gitnexus__cypher` 任一可用即可）。均不可用时立即停止并输出：

```
⛔ GitNexus MCP 工具不可用
   当前会话未检测到 mcp_gitnexus_* 工具。请确认：
   1. MCP 服务器已启动（mcp.json 中的 gitnexus 配置）
   2. IDE 已重新加载窗口以注册 MCP 工具
   3. `npx gitnexus status` 确认索引存在
```

### 配置文件

读取 `project-profile.yaml`，提取：

| 字段 | 用途 |
| ---- | ---- |
| `project.name` | 报告与本地文档元数据 |
| `repositories[]`（`type=backend`） | 每个仓库的 `name`、`path`、可选 `gitnexus_index/gitnexus_repo`（代码根以 `path` 为准） |
| `architecture.backend_layers[]` | 全部架构层次（`name`/`alias`/`kind`） |
| `tools.gitnexus.available` | 必须为 `true`，否则立即退出 |
| `context_overrides.api_catalog_path` | 已有 API 目录；对应层次在 Step 2/3 **跳过 GitNexus query/Cypher**，本地索引命中的接口仍纳入候选并标 `[本地已下钻]` |
| `context_overrides.api_drilldown_paths` | 已下钻文件路径，本地去重、检索和候选补充的主要来源 |

GitNexus 未启用（`tools.gitnexus.available != true`）时立即停止，提示用户先启用并运行索引分析。

### 定向输入模糊存在性校验（硬门禁）

用户给出明确范围或对象（仓库名/路径/GitNexus repo 名、层次 alias、接口名、类名、DAO/Service/组件名、方法名）时，**必须先做模糊存在性校验**，通过后才能进入 Step 1/2/3：

1. **仓库校验**：仅在 `repositories[]` 的 `name`/`path`/`gitnexus_index`/`gitnexus_repo` 做精确、大小写不敏感、子串、连字符/下划线归一化匹配。无命中立即停止，不得改为扫描全部仓库。
2. **层次校验**：仅在 `backend_layers[]` 的 `name`/`alias`/标准层级目录名匹配。无命中立即停止，不得改为全层次调研。
3. **接口/类名校验**：先在已限定仓库和层次内查本地 `api_drilldown_paths` 的 README 和方法文档，再用受限仓库调 GitNexus（`mcp__gitnexus__query` 或按 `Interface/Class/Function/Method.name CONTAINS` 的 Cypher）。无命中立即停止。
4. **方法名校验**：给出接口/类名时只在该接口内查方法；只给方法名时只在已限定仓库/层次内查。无命中立即停止。
5. **多候选处理**：模糊命中多个同级候选且无法按 FQCN/仓库/层次唯一化时，停止并列最多 10 个候选让用户确认；不得自行扩大到无关仓库、层次或所有接口族。
6. **范围锁定**：校验通过后，Step 1/2/3 只能用校验出的规范仓库、层次、接口/类名和方法名，不得扩回默认全仓库、全层次。

失败时输出固定格式：

```
⛔ 定向输入未命中，已停止 API Discovery
   输入：<用户给出的仓库/层次/接口/方法>
   已检查范围：<配置仓库/限定层次/本地索引/GitNexus repo>
   结果：未检索到匹配项
   可选候选：<最多列 10 个；否则填 无>
```

## 确定调研层次与仓库

### 层次过滤

从 `backend_layers[]` 过滤可调研层次：

- **排除** `kind: db/entity/dao/task`；以及 `description` 含"仅转发"/"纯转发"或 `kind: gateway` 且无业务逻辑描述的层次。
- **保留** `kind: service/gateway`（有业务编排逻辑）。

可调研层次数记为 `L`（运行时动态计算）。

### 仓库范围

遍历所有 `type=backend` 仓库（及 `type=fullstack` 中含 CSF/服务接口的后端模块），各自独立调研。**跳过** `type=components` 仓库（共享组件库无 CSF 对外接口；组件导出与消费关系用 `code-arch-scan` 或 GitNexus 依赖分析）。每个仓库先解析 GitNexus `repo`：优先 `gitnexus_index`，其次 `gitnexus_repo`；缺失时用 `list_repos` 检查同名索引，唯一则用 `name`，不唯一则优先用工作区根 + `repositories[].path` 的绝对路径并做一次轻量 `context/query` 验证。无法消歧时停止并要求补 profile，禁止静默扫描同名错误仓库。

### 层次目录名推理（用于 drilldown 的 `--module`）

1. 优先取匹配层次的 `alias`；无则 `name`；仍为空则 `kind`。
2. 值含 `/` 时只取前半段；空白和路径分隔符规范化为安全目录名。
3. **api-drilldown 根目录**：`context_overrides.api_drilldown_paths[0]`（解析到 `.ai-sdd/context/` 下，如 `system/api-drilldown/`）；未配置则默认 `.ai-sdd/context/system/api-drilldown/`。
4. 文档路径固定 `<root>/<module>/<interface_fqcn>/<method>.md`；`module` 只能来自 profile 派生值，不得写死项目层次名。
5. 在候选清单中为每个接口标注标准层级 `module`。
6. 子域接口按 profile 的层级 alias/name/kind 和源码路径归入相应标准层级目录，不按子域命名硬编码新目录。

## 步骤

### Step 1：本地索引去重检查

以本地 `api_drilldown_paths` 为主要事实来源和去重依据：

1. 将 `context_overrides.api_drilldown_paths` 解析到 `.ai-sdd/context/` 下。
2. 先读总 `README.md` 和层级 `README.md` 建立接口索引。
3. 扫描方法文档 `<层级>/<接口FQCN>/<方法名>.md`，记录 `接口FQCN + 方法名`，标 `[本地已下钻]`。
4. 本地索引用于去重与候选补充，方法级事实仍需打开方法文档确认。

### Step 2：高频接口抽样（各层次分别执行）

对每个调研层次，向对应仓库查询高频调用：

```
mcp__gitnexus__query({ query: "<layer_alias> 接口", repo: "<resolved_gitnexus_repo>" })
```

**兜底**：返回空结果（含中文关键词无命中）时改用 Cypher 按接口名模式查找：

```
mcp__gitnexus__cypher({
  query: "MATCH (n) WHERE any(label IN labels(n) WHERE label IN ['Interface','Class','Function','Method']) AND (n.name CONTAINS '<profile-layer-alias>' OR n.filePath CONTAINS '<profile-layer-source-root>') RETURN n.name, n.filePath ORDER BY n.name LIMIT 50",
  repo: "<resolved_gitnexus_repo>"
})
```

Cypher 结果按业务相关度人工排序作候选池；名称明显为 Demo/Test/Stub 的排除。

从结果抽取候选后，对候选调 `mcp__gitnexus__context({name, repo})` 获取调用关系；**每层最多对前 `min(每层配额×2, 20)` 个候选调用 context()**，其余标"调用数未确认"。能取得 `incoming.calls` 时按数量排序，优先跨模块调用；否则按返回顺序和业务相关度排序。

**每层配额**：`floor(limit * 0.6 / L)` 个；总高频候选不超过 `limit * 0.6`。

### Step 3：需求相关接口调研

**用户未提供需求描述时跳过本步骤**，40% 配额全部归入 Step 2（每层配额上调至 `floor(limit / L)`，总量仍不超 limit）。

从需求描述提取 3-5 个核心业务关键词，对每个关键词执行 `mcp__gitnexus__query({ query: "<keyword>", repo })`，同时在本地 `api_drilldown_paths` 的 README 和方法文档中按关键词检索。本地索引命中优先于 GitNexus 语义候选；GitNexus 用于补充未下钻或索引描述不足的候选。

按需求相关度排序，需求相关候选不超过 `limit * 0.4`。所有结果合并去重，`[待下钻]` 总量不超过 `--limit`；`[本地已下钻]` 仅展示、不计配额。

### Step 4：整理候选清单

合并 Step 2 + Step 3，为每条记录补充字段：层次（架构层 alias）、仓库（repository name）、类名（FQCN）、方法名、业务描述（优先本地索引/方法文档，必要时从 GitNexus 补充）、来源（`高频`/`需求相关`/`两者`）、module（从 profile 层次派生）、状态（`[本地已下钻]`/`[待下钻]`）。

### Step 5：展示候选清单，等待用户确认

按 `assets/templates/discovery-output.md` 的 **Step 5** 骨架展示候选清单并等待确认。此步骤只在回复中展示，不写入文件，不更新 context。

用户必须按模板确认 `全部下钻`、具体编号、`仅汇报` 或 `重新调研 <关键词>` 后才能继续；`仅汇报` 直接进入 Step 7，且不保存候选清单。

### Step 6：执行 drilldown

用户确认 `全部下钻` 或具体编号后，**必须按需读取 `references/api-drilldown.md` 子流程，对每个选中接口完整执行其步骤 1–7**（不得批量跳过或用摘要替代）。每个接口的输入参数：

```
- 方法名：<method_name>
- 接口/类名：<class_name>
- repo：<resolved_gitnexus_repo>
- 写入根目录：<api_drilldown_root>（取自 context_overrides.api_drilldown_paths[0]，默认 .ai-sdd/context/system/api-drilldown/）
- module：<标准层级>
- mode：用户输入的 mode（默认 simple）
```

每完成一个，按 `assets/templates/discovery-output.md` 的 **Step 6** 骨架输出进度。

### Step 7：调研总结

按 `assets/templates/discovery-output.md` 的 **Step 7** 骨架输出总结。若未执行 Step 6，仅汇报候选统计和"未落盘"状态。

## 约束

- **GitNexus 必须可用**，否则退出。
- **API 查找以本地索引为主**：优先读 `api-drilldown` 总/层级 README 和方法文档；不依赖在线注册库做去重或候选发现。
- **必须等待用户确认**再执行 Step 6，不自动全量下钻；**本地已下钻接口不重复下钻**（除非用户明确要求强制更新）。
- **输出目录固定三段结构** `<api_drilldown_root>/<module>/<interface_fqcn>/<method>.md`，根目录由 `context_overrides.api_drilldown_paths[0]` 解析（默认 `.ai-sdd/context/system/api-drilldown/`），不按项目固定层次名创建平行目录。
- **代表性抽样**：高频接口按 GitNexus 排名估算，不穷举全部方法。

## 完成前自检

结束前确认三件事：范围校验未被绕过；未确认则未下钻；写入文件仅限方法文档和层级 README。
