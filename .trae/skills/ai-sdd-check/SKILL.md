---
name: ai-sdd-check
description: "对当前项目的 SDD 工作空间与 AI Coding 环境进行一次性健康检查。用于“自检环境”、“检查 .ai-sdd/openspec/gitnexus/mcp 是否就绪”、“开始新 change 前做预检”、“排查 OpenSpec/GitNexus/MCP 不可用”等场景。会检查目录结构、OpenSpec CLI、GitNexus 安装与索引、openspec/config.yaml、AGENTS.md、.ai-sdd/context 索引以及 GitNexus/API Registry MCP 可用性，并输出下一步动作。"
version: 2.0.0
updated: 2026-06-15

---

# SDD AI Coding 环境自检（ai-sdd-check）

对 SDD 工作空间与 AI Coding 环境做全面诊断，识别配置缺失、工具未就绪、索引过期等问题，输出带优先级的修复动作清单。**只读检查，不自动修复**。全程中文。

---

## 触发方式

- "自检环境"
- "检查 sdd 环境"
- "sdd self check"
- "环境是否就绪"
- "gitnexus/openspec 是否可用"
- 开始新 change 前的前置检查

---

## 检查项总览

| # | 检查项 | 严重级别 | 检查方式 |
|---|--------|---------|---------|
| C0 | 基础工具（Node.js / Python / Git） | `[ERROR]` | 终端命令 |
| C1 | SDD 目录结构 | `[ERROR]` | 文件系统检查 |
| C2 | OpenSpec CLI 安装与初始化 | `[ERROR]` | 终端命令 + 文件系统 |
| C3 | GitNexus CLI 安装与可用性 | `[WARNING]` | 终端命令 |
| C4 | GitNexus 各仓库索引状态 | `[WARNING]` | 文件系统 + CLI |
| C5 | openspec/config.yaml 指令检查 | `[ERROR]`/`[WARNING]` | 文件读取 + 规则验证 + slug 残留 |
| C6 | AGENTS.md / CLAUDE.md 指令检查 | `[ERROR]`/`[WARNING]` | 文件读取 + 规则验证 + slug 残留 |
| C7 | .ai-sdd/context 索引文件检查 | `[WARNING]` | 文件读取 + 结构验证 |
| C8 | GitNexus MCP 工具可用性 | `[ERROR]` | MCP 工具调用 |
| C9 | API Registry MCP 工具可用性 | `[INFO]` | MCP 工具调用 |
| C10 | SDD Skills 完整性检查 | `[ERROR]`/`[WARNING]` | 文件系统检查 |
| C11 | OpenSpec 外部依赖技能检查 | `[INFO]`/`[WARNING]` | 文件系统检查 |
| C12 | project-profile.yaml 完整性与一致性 | `[ERROR]`/`[WARNING]` | 文件读取 + 与真实环境核对 |
| C13 | MCP 配置文件（按开发工具定向） | `[ERROR]`/`[WARNING]` | 文件系统 + JSON 校验 |
| C14 | Git 管理范围检查 | `[WARNING]` | git 命令 |
| C15 | aispec CLI 与工作区 SDD 版本一致性 | `[WARNING]` | 终端命令 + 文件读取 |

**严重级别说明**：
- `[ERROR]`：❌ 阻断级——必须修复才能正常使用 SDD 功能
- `[WARNING]`：⚠️ 警告级——不阻断，但建议修复
- `[INFO]`：ℹ️ 信息级——可选功能，缺失不影响核心流程

---

## 与 `aispec check` 命令的分工

`aispec check`（确定性命令）与本技能共享同一套检查目标，但分工明确，**不重复实现机械逻辑**：

| | `aispec check`（默认） | 本技能 `ai-sdd-check`（= `aispec check --deep`） |
|---|---|---|
| 运行方式 | 纯 Node.js，无需 agent/MCP/登录 | 需 agent CLI + MCP |
| 覆盖 | 机械项：文件存在、占位符/slug 残留、YAML/JSON 语法、git 保护边界 | C0–C15 全量，含语义/可用性/新鲜度判断 |
| 输出 | CI 退出码（0/1）+ 命中清单 | 分级修复动作清单（人类可读报告） |

本技能既可由用户直接触发，也可由 `aispec check --deep` 拉起。机械检查的**单一事实来源是 `aispec check`**——见下方前置步骤 P0。

---

## 前置步骤 P0：运行 `aispec check`（机械检查事实来源）

为避免机械检查逻辑在命令与技能两处双写漂移，**先运行一次 `aispec check` 并捕获其输出**，作为后续 C1 / C5 / C6 / C13 / C14 中机械部分（文件存在性、占位符/slug 残留、YAML/JSON 语法、git 保护边界）的事实来源：

```bash
aispec check        # 或 aispec check -C <工作区目录>
```

- 退出码 `0` = 机械项全部通过；`1` = 存在机械问题（输出已列出具体文件与命中片段）。
- 将其结果原样并入本次报告的对应机械项；本技能在此之上**只叠加** `aispec check` 无法覆盖的判断：GitNexus/MCP 可用性（C8/C9）、索引新鲜度（C4）、config/AGENTS 规则语义有效性（C5/C6 规则内容部分）、context-index 结构（C7）、skills 完整性（C10/C11）、profile 字段语义（C12）、版本一致性（C15）等。
- 若 `aispec check` 不可用（未安装 aispec / 非 SDD 工作区），降级为按下方各 C 项自行执行机械扫描，并在报告中注明"未复用 aispec check"。

---

## 详细步骤

### C0: 基础工具（Node.js / Python / Git）

所有后续检查的前提。在终端依次执行：

```bash
node --version    # 期望 >= v16
npm --version
python3 --version # 期望 > 3.11（即 3.12 及以上）
git --version
```

**判定规则**：
- `✅` 三者均输出版本号且满足最低版本
- `⚠️` 版本过低（Node < 16 / Python ≤ 3.11）但命令可用
- `❌` 任一命令不存在

**Python 命令策略**：所有 SDD 技能和文档命令统一使用 `python3`。若 `python3` 不存在或版本 < 3.12，输出 `[ERROR]`，并提示用户升级或安装；不得依赖可能不存在或可能指向 Python 2 的 `python` 别名。

失败时给出对应安装建议（macOS：`brew install node python git`；Windows：访问官方下载页；Linux：发行版包管理器）。

---

### C1: SDD 目录结构

> 机械部分（核心文件是否存在）已由 P0 的 `aispec check` 覆盖；本项在其结果上补充对子目录结构与可选目录的判定。

检查以下目录和文件是否存在：

```
.ai-sdd/
  context/
    context-index.yaml      ← L1 索引，必须存在
  requirements/             ← 可选，不存在不报错
  raw/                      ← 可选
openspec/
  config.yaml               ← 必须存在
  changes/                  ← 必须存在（可为空）
AGENTS.md                   ← 必须存在（workspace 根目录）
```

**判定规则**：
- `✅` `.ai-sdd/context/context-index.yaml` 存在
- `✅` `openspec/config.yaml` 存在
- `✅` `openspec/changes/` 目录存在
- `✅` 根目录 `AGENTS.md` 存在
- `⚠️` `.ai-sdd/raw/` 或 `.ai-sdd/requirements/` 不存在（提示可选，不影响功能）
- `❌` 以上必须项任一不存在

---

### C2: OpenSpec CLI 安装与初始化

**C2a 安装**：

```bash
openspec --version
```

- `✅` 命令成功执行，输出版本号
- `❌` 命令不存在或报错；追加 `npx openspec --version`：
  - `⚠️` 仅 npx 可用（未全局安装，功能可用但需每次加 npx 前缀）
  - `❌` npx 也失败

**C2b 可执行**：

```bash
openspec list
```

- `✅` 能列出 changes（或返回空列表）
- `❌` 执行报错（安装损坏或配置问题）

**C2c 已初始化**（必须）：

核心约束：必须已经在本工作区执行过 `openspec init`，否则后续 SDD 流程无法落地。

```bash
test -d openspec/specs && echo OK || echo MISSING
test -d openspec/changes && echo OK || echo MISSING
```

- `✅` `openspec/specs/`、`openspec/changes/` 均存在
- `❌` 任一缺失 → 提示用户在工作区根目录执行 `openspec init`

---

### C3: GitNexus CLI 安装与可用性

```bash
gitnexus --version
```

- `✅` 命令成功执行，输出版本号
- `❌` 命令不存在或报错

若失败，追加检查：

```bash
npx gitnexus --version
```

- `⚠️` 仅 npx 可用
- `❌` npx 也失败

再追加：

```bash
gitnexus list
```

- `✅` 能列出已索引仓库
- `❌` 执行报错

---

### C4: GitNexus 各仓库索引状态

先读取 `project-profile.yaml` 中的 `repositories` 列表（以此为准，不要写死数量），逐一检查每个仓库：

> 仓库集合动态来自 `repositories[].name`（GitNexus repo 名）、`repositories[].path`（目录）、`repositories[].type`（角色）、`repositories[].framework`（后端语言/框架）、`repositories[].frontend_framework`（fullstack 前端框架）。

对每个仓库：

1. **检查 `.gitnexus/` 目录是否存在**
   - `❌` 目录不存在 → 从未分析，需运行 `npx gitnexus analyze`

2. **读取 `meta.json`，检查关键字段**：
   - `stats.symbols`：符号数量，应 > 0
   - `stats.relationships`：关系数量，应 > 0
   - `indexedAt`：最后分析时间，与当前时间对比
   - `stats.embeddings`：嵌入向量数量（0 表示无嵌入，提示但不报错）

3. **新鲜度判断**：
   - `✅` 最近 7 天内分析过
   - `⚠️` 7-30 天未分析（建议重新分析）
   - `❌` 超过 30 天或无 `indexedAt` 字段

4. **使用 MCP 工具交叉验证**（若 C8 通过）：
   ```
   mcp__gitnexus__list_repos()
   ```
   确认 `project-profile.yaml` 中所有仓库均在已索引列表中。

---

### C5: openspec/config.yaml 指令检查

读取 `openspec/config.yaml`，检查以下关键项：

**结构完整性**：
- `✅` 存在 `schema` 字段
- `✅` 存在 `context` 字段（非空）
- `✅` 存在 `rules` 字段，且包含子项：`proposal` / `specs` / `design` / `tasks` / `apply`
- `❌` 缺少以上任一字段

**内容有效性（对 rules 各阶段）**：
- `✅` 每个阶段规则数 ≥ 1 条
- `✅` `rules.specs` 中包含 context-index.yaml 加载指令
- `✅` `rules.design` 中包含分层归属决策（数据库/中心/同步异步）；**当前 scope 含 frontend-* / fullstack 仓库时**，再校验"前后端交互规则"；**纯 backend 仓库时可豁免**
- `✅` `rules.tasks` 中包含分层任务拆分规则
- `✅` `rules.apply` 中包含 GitNexus impact 检查规则
- `⚠️` 任一阶段规则为空列表（功能可用但约束缺失）

> scope 判定参考 `project-profile.yaml -> repositories[].type` 聚合：
> - 含 `frontend-pc` / `frontend-h5` / `fullstack` → 启用"前后端交互规则"校验
> - 全部 `backend` / `components` → 该项自动通过，不再误报

**上下文加载机制**：
- `✅` `context` 字段中包含 `.ai-sdd/context/context-index.yaml` 的加载指引
- `✅` `context` 字段中包含 scope 判定规则
- `⚠️` 加载机制描述模糊（提示但不报错）

**未渲染 slug / 项目残留扫描**（`{{...}}` 占位符与 YAML 语法已由 P0 的 `aispec check` 覆盖，此处补充 runtime-expand 与路径残留等深度扫描）：
- 用以下正则扫描 `openspec/config.yaml` 全文：
  - `<!--\s*runtime-expand:` → `[ERROR]` 存在未渲染的 runtime-expand 占位
  - `\{\{\s*[A-Z_][A-Z0-9_]*\s*\}\}` → `[ERROR]` 存在未替换的模板变量
  - `\{\{[^}]+\}\}` 中包含 `slug` / `placeholder` / `TODO` 字样 → `[WARNING]`
- 路径残留检查：将文件内出现的所有形如 `xxx/` 仓库路径与 `project-profile.yaml -> repositories[].path` 比对：
  - `⚠️` 出现 profile 中不存在的仓库路径名（疑似从其他项目模板残留）

---

### C6: AGENTS.md / CLAUDE.md 指令检查

读取工作区根目录 `AGENTS.md`，检查以下关键项：

**多仓库配置**：
- `✅` 包含 `project-profile.yaml` 中所有仓库的 `repo` 参数说明（以 `repositories[].name` 列表为准）
- `✅` 包含“MUST 在所有 GitNexus 工具调用中指定 repo 参数”的强制规则
- `✅` 包含“编辑前运行 gitnexus_impact”的规则
- `✅` 包含“提交前运行 gitnexus_detect_changes”的规则
- `❌` 以上任一关键规则缺失

**工具快速参考**：
- `✅` 包含 `project-profile.yaml` 中所有仓库的工具调用示例（带 repo 参数）
- `⚠️` 示例中缺少某个仓库（功能可用，但 AI 可能遗漏）

**Skills 注册**：
- `✅` 本工作区的 skills 目录下的技能已在 AGENTS.md 或 skills 索引中注册（或通过 `.github/skills/` 目录自动发现）

**CLAUDE.md（若存在）**：
- 路径：工作区根目录及各子仓库根目录
- 检查同 AGENTS.md：仓库 repo 参数表、impact/detect_changes 强制规则
- `⚠️` 与同目录 AGENTS.md 内容存在明显矛盾（如 repo 列表不一致）
- 若项目仅使用 Claude Code，CLAUDE.md 缺失为 `[ERROR]`；其他工具仅 AGENTS.md 即可

**未渲染 slug / 项目残留扫描**（对 AGENTS.md 与 CLAUDE.md 同时执行；基础 `{{...}}` 占位符已由 P0 的 `aispec check` 覆盖，此处补充 runtime-expand 与残留指令深度扫描）：
- `<!--\s*runtime-expand:` → `[ERROR]` 存在未渲染占位
- `\{\{[^}]+\}\}` → `[ERROR]` 存在未替换模板变量
- 残留指令：扫描其他项目专有名词（如出现非本项目 `project-profile.yaml -> repositories[].name` 中的项目代号），→ `[WARNING]` 疑似模板残留
- 路径合理性：所有形如 `xxx/.gitnexus/` 或仓库目录引用必须在 `project-profile.yaml -> repositories[]` 中能找到对应项 → 否则 `[WARNING]`

---

### C7: .ai-sdd/context 索引文件检查

读取 `.ai-sdd/context/context-index.yaml`，检查：

**文件格式**：
- `✅` 为有效 YAML，可正常解析
- `❌` YAML 语法错误

**条目完整性**：
每条记录应包含以下字段：
- `path`：文档路径（必须）
- `summary`：摘要描述（必须，非空）
- `scope`：单值或数组；元素须为 `backend` / `frontend-h5` / `frontend-pc` / `components` / `all` 之一（必须）。注意：`fullstack` 不是合法 scope 值；type=fullstack 的仓库通过 `derive_scopes` 派生为 `backend` + `frontend-{frontend_type}`，其关联文档的 scope 应使用派生后的值。`components` 是合法 scope 值，用于共享组件库相关文档
- `stage`：包含 `proposal` / `specs` / `design` / `tasks` / `apply` 中至少一个值（必须）

**检查规则**：
- `✅` 所有条目均包含必须字段
- `✅` `scope` 值均合法
- `✅` `stage` 值均合法
- `✅` 条目数 ≥ 5（基本覆盖）
- `⚠️` 某些条目 `summary` 过短（< 10 字）
- `⚠️` 路径以 `/` 结尾的子目录条目，检查对应 `README.md` 是否存在
- `❌` 存在必须字段缺失或值非法的条目

---

### C8: GitNexus MCP 工具可用性

调用以下 MCP 工具验证可用性：

```
mcp__gitnexus__list_repos()
```

- `✅` 工具调用成功，返回仓库列表
- `❌` 工具不可用（MCP server 未启动、连接失败等）

若成功，进一步验证：从 `project-profile.yaml -> repositories[]` 中取第一个仓库（`repositories[0].gitnexus_index`，缺省取 `name`）作为探测目标：

```
mcp__gitnexus__query({ query: "test", repo: "<repositories[0].gitnexus_index>" })
```

- `✅` 返回查询结果（即使为空）
- `⚠️` 返回"index stale"警告（索引过期，需重新分析）
- `❌` 工具报错

---

### C9: API Registry MCP 工具可用性

调用以下 MCP 工具验证可用性（新版 MCP 不提供「列出全部」工具，需传入一个轻量关键词探测）。按 `project-profile.yaml -> tools.api_registry_mcp.*` 获取 endpoint。

```
<api_registry_search_command>(keyword="ping", top_k=1)
```

- `✅` 工具调用成功，返回结果或「未找到」提示（表明服务联通）
- `❌` 工具不可用、超时或报错

若成功，可记录返回的候选数量作为参考信息。若 profile 未启用 API Registry MCP，本项输出 `[INFO] 未启用`，不作为错误。

---

### C10: SDD Skills 完整性检查

验证所有 SDD 技能是否已正确安装到 `.github/skills/` 及其他工具目录：

**10a. 运行时构建期望技能名单**（禁止在本技能中硬编码 skill 数量或名单）：

1. 优先读取 `.ai-sdd/.installed-version`（若存在），其中 `tools` 字段可确认激活的工具目录（如 `qoder` → `.qoder/skills/`、`cursor` → `.cursor/skills/`）；
2. 以激活工具目录（如 `.github/skills/`、`.cursor/skills/`）为准，扫描其中所有非 `_shared/`、非 `openspec-*` 的子目录名作为期望集合。

> `.installed-version` 文件格式（由 `aispec init/update` 写入，定义见 `cli/lib/installer.js::writeInstalledMetadata`）：
>
> ```text
> sdd_version: <semver>
> installed_at: <ISO8601>
> tools: <space-separated, 如 cursor qoder>
> ```

**10b. 检查命令**：

```bash
ls .github/skills/ | grep -vE '^(_shared|openspec-)' | sort
```

Windows PowerShell：

```powershell
Get-ChildItem .github/skills -Directory |
  Where-Object { $_.Name -notmatch '^(_shared|openspec-)' } |
  Sort-Object Name |
  Select-Object -ExpandProperty Name
```

将命令结果与 10a 的「期望集合」比对，输出差异（缺失 / 多余 / 名称不匹配）。技能分组在生成报告时按各 SKILL.md frontmatter 的 description 关键词或目录前缀（`ai-sdd-*` / `ai-*-change` / `context-*` / `code-*`）动态推断，禁止在本技能内写死分组明细。

**10c. 多工具目录一致性**（以 `.github/skills/` 为基准，与其他激活工具目录比对）：

从 `.ai-sdd/.installed-version -> tools` 字段推断激活工具（如 `cursor`、`qoder`），对各激活工具的 skills 目录与 `.github/skills/` 比对。

Linux/macOS：

```bash
diff -rq .github/skills/ .cursor/skills/ 2>/dev/null && echo "一致" || echo "存在差异"
```

Windows PowerShell：

```powershell
$left  = Get-ChildItem .github/skills -Recurse -File | ForEach-Object { $_.FullName.Substring((Resolve-Path .github/skills).Path.Length) }
$right = Get-ChildItem .cursor/skills -Recurse -File | ForEach-Object { $_.FullName.Substring((Resolve-Path .cursor/skills).Path.Length) }
if ((Compare-Object $left $right).Count -eq 0) { "一致" } else { "存在差异" }
```

**判定规则**：
- `[ERROR]` ❌ 期望集合中的任一技能在激活工具目录中缺失——提示运行 `aispec init --tools=<tool>` 重新分发技能，或 `aispec update` 同步最新资产
- `[WARNING]` ⚠️ 各激活工具目录（如 `.cursor/`、`.mcp.json` 对应的 `.qoder/`）与 `.github/skills/` 存在差异

---

### C11: OpenSpec 外部依赖技能检查

OpenSpec skills 不属于 SDD 通用技能集（通用技能集大小由 C10 的运行时期望集合决定），作为外部依赖检查。若项目使用 OpenSpec skill 插件，检查激活的工具目录（按存在性匹配 `.github/skills/` / `.claude/skills/` / `.cursor/skills/` / `.qoder/skills/`）中 `openspec-*` 前缀的子目录数量：

```bash
ls <skills-root>/ | grep -E '^openspec-' | sort
```

> 预期集合**完全动态**：不在本 SKILL 中预设任何具体技能名，全部以「目录中实际存在的 `openspec-*` 前缀目录」为准。

**判定规则**：
- `[INFO]` 未安装 OpenSpec skills，但 OpenSpec CLI 可用：核心 SDD 流程仍可通过 CLI/AI 执行（已发现 0 个 openspec-* 目录）。
- `[WARNING]` AGENTS.md / 工作区 SKILL 引用了某个 `openspec-*` skill 名，但对应目录在所有激活工具目录中均缺失。
- `[INFO]` 已安装：列出实际发现数量与名单，例如 `N 个 openspec-* skills 就绪：<comma-separated names>`。

---

### C12: project-profile.yaml 完整性与一致性

读取工作区根目录 `project-profile.yaml`，按以下维度核对。

**C12a 文件存在性与可解析性**：
- `[ERROR]` ❌ 文件不存在
- `[ERROR]` ❌ YAML 语法错误，无法解析

**C12b 必备字段完整性**（对照 `../.schemas/project-profile.schema.yaml`，相对本技能文件所在目录）：
- `✅` `schema_version == "2.1"`（V2.1 推荐；render.py 对未知版本仅 WARN 不阻断，字段迁移由 `ai-sdd-update` Phase 3 负责）
- `✅` `project.name` 存在且非空（兼容 `project.code` / `project.code_name` 字段，若 schema 实际使用其它命名以 schema 为准）
- `✅` `repositories[]` 至少一项；每项含 `name` / `path` / `gitnexus_index`；`type` ∈ {`backend`, `frontend-h5`, `frontend-pc`, `fullstack`, `components`}；type=backend 的仓库应含 `center_type` 与 `role`
- `✅` type=fullstack 的仓库：`center_types` 为列表且每项含 `type`（值只能为 `BSV` 或 `PSV`）；`frontend_type` 可选（值为 `h5` 或 `pc`）；成分合计 ≥ 2（`(有 frontend_type 则计 1) + len(center_types)`，与 schema 一致；例：h5+PSV 需 1 项 center_types，纯 PSV+BSV 需 2 项且可不填 frontend_type）
- `✅` type=components 的仓库：不得含 `center_type` / `center_types` / `frontend_type`；`role` 可选（描述组件库能力）
- `✅` `architecture.backend_layers[]` 存在
- `✅` `tools.gitnexus.available` 存在；`tools.api_registry_mcp.endpoint` 字段存在（可为空串）
- `ℹ️` `scopes[]` 若缺失为正常（render.py 按 `repositories[].type` 派生）；显式声明时至少一项
- `ℹ️` `paths.*` 若缺失为正常（render.py 走 DEFAULT_PATHS）；显式覆盖时按下方 C12d 检查
- `❌` 任一必备字段缺失

**C12c 未渲染 slug 检查**：
- 用正则扫描全文：
  - `\{\{\s*[A-Z_][A-Z0-9_]*\s*\}\}` → `[ERROR]` 仍含未替换的模板变量
  - `<TODO>` / `<PLACEHOLDER>` / `<FILL_IN>` 等占位符 → `[WARNING]`

**C12d 与真实环境核对**：
- 对 `repositories[].path` 中的每一项：
  - `❌` 目录在工作区根下不存在
  - `⚠️` 目录存在但不是 git 仓库（无 `.git`，且未在父级 git 中作为子目录纳管）
- 对 `paths.*` 中所有显式路径（含 `test_report_directory`、`e2e_directory`、`ddl_directory` 等）：
  - `⚠️` 路径不存在
- 对 `architecture.backend_layers[].name`：
  - 若 layer 名为常见后端目录约定（如 `controller` / `service`）但 `repositories[].path` 中未见任何匹配子目录，输出 `⚠️ 后端分层与实际目录可能不匹配`，仅给提示，不阻断

---

### C13: MCP 配置文件（按开发工具定向）

按当前工作区使用的 AI Coding 工具组合检查 MCP 配置文件。开发工具集合**按工作区目录探测**（是否存在 `.vscode/`、`.cursor/`、`opencode.json`、`.mcp.json`、`.trae/` 等），并与 `project-profile.yaml -> tools.mcp_clients` 开关对照。

**MCP 配置位置规范**（每个工具一份，对照 `project-profile.yaml -> tools.mcp_clients`）：

| 工具（mcp_clients 键） | 配置文件 | 根字段 | server 类型 |
|---|---|---|---|
| `copilot` | `.vscode/mcp.json` | `servers` | stdio / http |
| `cursor` | `.cursor/mcp.json` | `mcpServers` | stdio（command/args，无 type）/ http（url/headers，无 type） |
| `qoder` / `claude` | `.mcp.json`（共享） | `mcpServers` | stdio / http |
| `opencode` | `opencode.json`（项目根） | `mcp` | type: `local` / `remote` |
| `trae` | `.trae/mcp.json` | `mcpServers` | stdio（command/args/env）/ http（url/headers）；**不含 type 字段** |

**对每个启用的工具执行**：

1. **存在性**：对应配置文件存在 → `✅`；缺失 → `[ERROR]` ❌
2. **JSON 合法性**：可解析 → `✅`；语法错误 → `[ERROR]` ❌（基础 JSON 语法已由 P0 的 `aispec check` 覆盖，此处直接复用其结果）
3. **关键 server 注册**：必须包含 `gitnexus`；若 `tools.api_registry_mcp.endpoint` 非空（V2.1 起的启用判据），必须包含 `api-registry`（或 `sv-api`）
   - `❌` 缺失 `gitnexus` → 阻断
   - `⚠️` 缺失 `api-registry`（profile 已声明 endpoint 时）
4. **type 与字段匹配**（按上表）：
   - opencode 本地 stdio 必须 `type:"local"` + `command` 为数组
   - opencode 远程必须 `type:"remote"` + `enabled:true`
   - cursor / trae 的 http 配置仅含 `url`（+ 可选 `headers`），**不含 `type`**（与 render.py 一致）
   - `⚠️` type/字段不规范（仍可能可用，但易引发兼容问题）
5. **未渲染 slug 扫描**：同 C12c

**多工具一致性**：
- 启用了多个 AI 工具时，对各 `mcp.json` 的 `gitnexus` server endpoint/command 做粗对比 → 不一致时 `⚠️`

---

### C14: Git 管理范围检查

> P0 的 `aispec check` 已覆盖 git 保护边界（`openspec/changes/` 未授权改动）；本项在其基础上补充"核心制品是否纳入 git 管理"的范围核对。

**核心约束**：以下各项必须纳入 git 管理（在工作区根 git 仓库或对应子仓库内）：

1. 所有源代码目录（`project-profile.yaml -> repositories[].path`）
2. `.ai-sdd/`（含 `context/` / `requirements/` / `raw/`，但 `.ai-sdd/raw/` 可视项目策略选择忽略）
3. `openspec/`（`config.yaml` / `specs/` / `changes/`）
4. 工作区根 `AGENTS.md` / `CLAUDE.md`（位于工作区根，**不在 `openspec/` 子目录内**）

**检查方式**（在工作区根目录执行）：

```bash
# 是否为 git 仓库
git rev-parse --is-inside-work-tree

# 检查目标路径是否被 git 跟踪（任一文件被跟踪即视为已纳入）
git ls-files --error-unmatch openspec/config.yaml >/dev/null 2>&1 && echo OK || echo NOT_TRACKED
git ls-files --error-unmatch .ai-sdd/context/context-index.yaml >/dev/null 2>&1 && echo OK || echo NOT_TRACKED

# 对每个 repositories[].path 子目录（若为独立 git 仓库则切入）
for repo in <repos>; do
  ( cd "$repo" && git rev-parse --is-inside-work-tree >/dev/null 2>&1 && echo "$repo: GIT" || echo "$repo: NOT_GIT" )
done

# 是否存在大量未追踪的源码文件（提示）
git status --porcelain | grep -E '^\?\?' | head -20
```

**判定规则**：
- `❌` 工作区根不是 git 仓库（除非每个 repository 都是独立 git） → 给出 `git init` 建议
- `❌` `openspec/config.yaml` 未被 git 追踪
- `❌` `.ai-sdd/context/context-index.yaml` 未被 git 追踪
- `⚠️` 任一 `repositories[].path` 不是 git 仓库且不在父 git 管理之下
- `⚠️` `git status` 显示大量 `??` 文件（>50 个）且包含源码扩展名 → 提示是否应执行 `git add`
- `ℹ️` `.ai-sdd/raw/` 未追踪：可接受（用户可能策略性忽略原始资料）

**.gitignore 健康度**：
- `⚠️` `.gitignore` 中显式忽略了 `openspec/` 或 `.ai-sdd/context/`（与核心约束冲突）

---

### C15: aispec CLI 与工作区 SDD 版本一致性

校验当前 `aispec` 包的版本与工作区 `.ai-sdd/.installed-version` 中记录的 `sdd_version` 是否一致。不一致通常意味着 CLI 已升级，但工作区的 `skills/.schemas/.templates/.scripts` 还是旧版。

```bash
# 当前 aispec CLI 版本
aispec --version 2>/dev/null || echo "MISSING"

# 工作区记录的 sdd_version
grep '^sdd_version:' .ai-sdd/.installed-version 2>/dev/null | awk '{print $2}'
```

**判定规则**：
- `❌` `aispec` 命令不存在 → 提示安装：`npm i -g aispec`
- `❌` `.ai-sdd/.installed-version` 缺失 → 工作区未正确初始化，提示运行 `aispec init`
- `✅` 两个版本号一致
- `⚠️` 不一致 → 工作区资产落后于 CLI；提示运行：`aispec update .`（会自动同步 skills 与 `.schemas/.templates/.scripts`，并刷新 `installed_at`）

> 注意：`aispec update .` 的 Phase 0 默认会强制覆盖 4 类资产（skills + .schemas + .templates + .scripts/render.py）。若用户曾经在本地手改过 `.qoder/skills/**` 下的技能或资产并想保留，应改用 `aispec update . --no-sync`，但需自行承担"本地版本可能落后于 CLI"的风险。

---

### 检查结果汇总

按需读取 `assets/templates/check-report.md`，按其中的"汇总表 / 问题明细 / 下一步动作"三段结构输出。汇总表的行按本 SKILL 的 C0–C15 实际检查结果填充。

---

## 重要规则

1. **全程中文**：所有输出、提示都使用中文。
2. **非破坏性**：本技能只做检查，不自动修复任何配置或文件。
3. **复用 `aispec check`**：机械检查以 P0 的 `aispec check` 结果为单一事实来源，本技能不重复实现其逻辑，只在其上叠加语义/可用性/新鲜度判断；`aispec check` 不可用时降级自检并注明。
4. **MCP 工具失败不中断**：C8/C9 的 MCP 调用失败直接记录为 `❌`，继续执行其他检查项，不抛出异常。
5. **顺序执行**：P0 → C0 → C15 依次检查，无需等待用户输入，全部完成后一次性输出报告。
6. **修复建议具体可执行**：每条修复动作必须包含具体命令或操作步骤，不得给出"请检查配置"类模糊建议。
7. **区分警告与错误**：`⚠️` 不影响基本功能，`❌` 会导致相关功能不可用，在动作清单中分级展示。
