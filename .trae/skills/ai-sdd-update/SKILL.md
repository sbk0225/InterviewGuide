---
name: ai-sdd-update
description: 已初始化 SDD 工作区增量更新（schema/profile diff → 重渲 → context）。CLI 已完成 Phase 0。profile 仅 Phase 3 可改；不触碰 raw、requirements、openspec/changes。
version: 2.0.0
updated: 2026-06-15

---

# ai-sdd-update

入口：`aispec update [.] [--no-sync] [--local]`（须已完成 `aispec init`）。

| 参数 | 含义 |
|------|------|
| `--no-sync` | 跳过 Phase 0，不覆盖 `<tool>/skills/` 下包资产 |
| `--local` | 跳过 Phase 0、Phase 3，从 Phase 4 起；输出 `[跳过] --local 模式，不做 Schema Diff` |

**Phase 0**（CLI 已完成，Agent 不执行）：将包内 `skills`、`.schemas`、`templates`、`render.py` 同步到 `<tool>/skills/`。未同步时在 Phase 7 摘要注明即可。

---

## Phase 1：前置检查

| 检查项 | 通过条件 | 不通过时 |
|--------|----------|----------|
| `project-profile.yaml` 存在 | 文件存在 | 终止：`请先运行 aispec init` |
| `aispec` CLI 可用 | `aispec --version` 成功 | 终止：`请先运行 npx aispec init` |
| `.ai-sdd/.installed-version` 存在 | bootstrap 已完成 | 终止：`请先运行 aispec init` |
| 已初始化指标（任一） | `AGENTS.md` / `openspec/config.yaml` / 任一 MCP 配置存在 | 全无 → 提示用 `ai-sdd-init` |

---

## Phase 2：备份

```bash
TS=$(date +%Y%m%d%H%M%S)
BACKUP=".ai-sdd-update-backup-${TS}.tar.gz"
tar -czf "$BACKUP" \
  AGENTS.md CLAUDE.md openspec/config.yaml \
  .vscode/mcp.json opencode.json .cursor/mcp.json .mcp.json .trae/mcp.json \
  project-profile.yaml 2>/dev/null

echo "✅ 备份创建：$BACKUP"
```

---

## Phase 3：Schema Diff

`--local` 跳过。执行顺序：**3.1**（差集）→ 有则 **3.2/3.3** → **3.4**（changelog，始终执行；仅读 `prompt_profile`，禁止推理）。`--no-sync` 时 `.schemas` 可能偏旧，若无 `schema-changelog BEGIN` 须在摘要提示补同步。

### 3.1 字段结构对比

1. 读取 `<tool>/skills/.schemas/project-profile.schema.yaml`，遍历顶层及嵌套键（跳过纯注释示例块），收集合法字段路径。
2. 读取 `project-profile.yaml` 的实际字段路径。
3. 差集（`schema_changelog_ack` **不参与**新增/废弃判定，交由 3.4）：
   - **新增字段** = schema 有、profile 无
   - **废弃字段** = profile 有、schema 无（排除用户自定义键）

### 3.2 新增字段处理

对每个 3.1 新增字段：

1. 从 schema 的 `description`、`default`、`examples` 推理**建议值**。
2. 结合项目已有配置（如 `repositories[]` 的命名风格、已有 `tools` 开关）进一步推断。
3. 向用户展示：

```
## Schema 新增字段（需确认）

| 字段路径 | 类型 | 建议值 | 来源 |
|---------|------|--------|------|
| tools.new_tool.enabled | boolean | false | schema default |
| architecture.observability | string | "none" | schema default + 项目无相关配置 |
```

4. 用户逐项确认（可修改建议值）或整批跳过。
5. 确认后写入 `project-profile.yaml`（精确插入到对应节，保持 YAML 缩进风格）。

### 3.3 废弃字段处理

对每个废弃字段，向用户展示：

```
## Profile 中的废弃字段（schema 已不再定义）

| 字段路径 | 当前值 | 建议操作 |
|---------|--------|---------|
| tools.old_config | "xxx" | 建议删除 |
```

用户确认后从 `project-profile.yaml` 删除对应行（保留 YAML 结构完整）。

### 3.4 schema-changelog

1. grep `schema-changelog BEGIN` … `END`；无块 → `[WARN] schema 无 changelog，跳过 3.4`，摘要提示先 `aispec update` 同步包资产。
2. 去 `#` 后解析：`version`、`prompt_profile`（true/false，缺省=false）、`profile_adjust_hint`、`changes[]`（仅 `affects` / `summary`）。
3. `schema_changelog_ack` 与 `version` **一致** → `[OK] changelog 已确认`，跳过后续。
4. **不一致** → 必须进入 3.4.1，**本回合禁止**写入 `schema_changelog_ack` 或修改 profile（须等用户回复后再执行 3.4.2）。

**禁止**：根据 profile 内容推断「无需调整」；禁止未展示选项或未获用户明确选择就写 ack。

#### 3.4.1 展示（必须停在此处）

```
## Schema 变更说明

changelog 版本：<version>（当前 ack：<ack 或「未设置」>）

| # | affects | summary |
|---|---------|---------|
| 1 | … | … |
```

若 `prompt_profile: true`，**原样**附上 `profile_adjust_hint`，并 **必须** 询问（不得跳过）：

```
⚠️ 本版本需要您检查 project-profile.yaml

<profile_adjust_hint 全文>

请选择：
A) 需要调整 profile（说明后由 Agent 协助修改，再写 ack）
B) 已检查，无需调整（仅写 ack）
C) 暂不处理（不写 ack，下次 update 仍提示）
```

若 `prompt_profile` 为 false 或缺省：

```
请选择：
A) 已了解，写 ack
B) 暂不处理（下次 update 仍提示）
```

**本步结束后停止 Phase 3.4**，等待用户下一条消息；不得在同一回合执行 3.4.2。

#### 3.4.2 执行（仅用户回复后）

| 用户选择 | 行为 |
|---------|------|
| A（且 prompt_profile） | 按 hint 协助改 profile → 用户确认或提出修改意见 → 写 ack = version |
| B（且 prompt_profile） | 不改 profile → 写 ack = version |
| C | 不写 ack，结束 3.4 |
| A（无 prompt_profile） | 写 ack = version |
| B（无 prompt_profile） | 不写 ack |

禁止跳过用户确认环节；并根据用户反馈作出后续行为。
ack 写在 profile 顶层，与 `schema_version` 相邻。

### 3.5 收尾

- 无新增/废弃字段，且 ack 已对齐 changelog（或无可解析 changelog）→ 输出 `[OK] schema 无需调整`
- 有变化项：完成 3.2–3.4 所有确认后，Phase 3 结束；Phase 4 会自动将 profile 的本次改动纳入变化清单，无需重启流程

---

## Phase 4：Profile Diff —— 发现变化

对比 `.ai-sdd/.last-update-profile.yaml`（基线）与当前 `project-profile.yaml`，生成**变化清单**供 Phase 5 渲染和 Phase 6 context 修改使用。

**基线不存在时（init 后首次 update）**：视为全量变化，所有关键节均标记为"已变化"，Phase 6 对全部扫描范围做检查，摘要中注明"首次 update，无基线，全量扫描"。

### 4.1 关键节变化判定

逐节读取并比较下列字段，输出变化摘要：

| profile 节 | 变化信号 |
|-----------|---------|
| `repositories[]` | 新增 / 删除 / 改名（`name` 字段） |
| `repositories[*].type` | 值变化（含 Phase 3.4 changelog 引导的调整） |
| `repositories[*].{center_type, center_types, role, frontend_type, frontend_framework, frontend_source_root}` | 值变化 |
| `schema_changelog_ack` | 值变化（仅记录，不触发 context 扫描） |
| `architecture.backend_layers[]` | 增删 / 改 `alias` / 改 `kind` |
| `database.type` | 值变化 |
| `scopes[]`（profile 显式声明时；缺省由 render 从 `repositories[].type` 派生） | 增删 / 改 `kind` |
| `tools.api_registry_mcp.endpoint` | 从空变非空 / 从非空变空（启用/禁用切换） |
| `tools.mcp_clients.*` | 开关变化（新增/删除 client） |

### 4.2 变化摘要输出格式

```
## Profile 变化摘要（当前 vs 基线）

- repositories：新增 [new-repo]，删除 [old-repo]
- backend_layers："service-layer" alias 从 "SVC" 改为 "Service"
- tools.mcp_clients：新增 cursor，删除 opencode
- 无变化节：database, frontend, api_registry_mcp, scopes
```

无任何变化时输出 `[OK] profile 与基线一致，无需更新 context`；**Phase 5 仍无条件执行**（render.py / config 模板可能已随 CLI 升级）。

---

## Phase 5：重渲染 config + 补充新增骨架

> **始终执行，不依赖 profile 是否有变化。** 无条件重渲可自动处理四类升级：
> - **render.py 升级**（Phase 0 同步了最新 scripts/render.py）
> - **profile 修改**（Phase 3 schema diff 或用户手动改动）
> - **config 模板升级**（Phase 0 同步了最新 `.templates/config/`）
> - **context / ai-sdd-tree 新增骨架**（仅补充缺失文件/目录，已有内容绝不覆盖）

根据**当前 profile** 与**当前模板**重渲所有模板化产物，同时补充新增骨架：

```bash
aispec render --config --context --ai-sdd-tree
```

### 5.1 渲染范围

| 文件 | 条件 | 来源模板 |
|------|------|----------|
| `AGENTS.md` | 始终 | `<skills>/.templates/config/AGENTS.md.tpl` |
| `CLAUDE.md` | 始终 | `<skills>/.templates/config/CLAUDE.md.tpl` |
| `openspec/config.yaml` | 始终 | `<skills>/.templates/config/openspec-config.yaml.tpl` |
| `.vscode/mcp.json` | `mcp_clients.copilot: true` | `<skills>/.templates/config/mcp/vscode-mcp.json.tpl` |
| `opencode.json` | `mcp_clients.opencode: true` | `<skills>/.templates/config/mcp/opencode.json.tpl` |
| `.cursor/mcp.json` | `mcp_clients.cursor: true` | `<skills>/.templates/config/mcp/cursor-mcp.json.tpl` |
| `.mcp.json` | `mcp_clients.qoder: true` 或 `mcp_clients.claude: true` | `<skills>/.templates/config/mcp/qoder-mcp.json.tpl` |
| `.trae/mcp.json` | `mcp_clients.trae: true` | `<skills>/.templates/config/mcp/trae-mcp.json.tpl`（**不含 type 字段**） |

> **删除处理**：若 `mcp_clients.cursor` 从 true 改为 false，render.py 不会写入 `.cursor/mcp.json`。若旧文件仍存在，在渲染后提示用户手动删除（Phase 7 验证时检查残留 MCP 文件）。trae 同理。

### 5.2 渲染前展示 diff

```bash
aispec render --check --config --context --ai-sdd-tree
```

输出说明：
- `[DIFF]`：config 产物有变化，将被覆盖（已备份）
- `[SKIP]`：context 骨架文件 / ai-sdd-tree 已有文件，**绝不覆盖**；缺失的文件与子目录会递归补齐（例如已有空 `.ai-sdd/scripts/` 仍会写入 `gitnexus-patches/`）
- `[NEW]` / `[MISS]`：模板中新增的骨架文件 / 子目录，将被补充写入

展示 diff 后询问确认。

### 5.3 写入规则

| 类型 | 行为 |
|------|------|
| config 产物（AGENTS.md / CLAUDE.md / openspec/config.yaml / MCP） | 直接覆盖（已备份） |
| `.ai-sdd/context/` 骨架 `.md`（模板新增，工作区无对应文件/目录） | **仅新增**：写入 `[写入]` |
| `.ai-sdd/context/` 骨架 `.md`（工作区已有文件或同名目录） | **绝不覆盖**：`[SKIP]` |
| `.ai-sdd/` 子目录（模板新增，工作区不存在） | **仅新增**：整体 copytree |
| `.ai-sdd/` 子目录（工作区已存在） | **绝不覆盖**：`[SKIP]` |
| `<skills-dir>/.templates/**` | **绝不写入** —— 只读源 |
| `project-profile.yaml` | **绝不写入** |
| `openspec/changes/**` | **绝不写入** |

---

## Phase 6：context 智能修改

基于 Phase 4 已识别的变化，扫描受影响的 context 文件并**直接修改**（而非仅提建议）。本 Phase 无需重新做 profile diff，直接用 Phase 4 的变化清单驱动。

### 6.0 context-index 格式与使用指引同步

> **始终执行**，与 profile 是否变化无关。目的是让工作区 `context-index.yaml` 的**格式规范和使用指引**与当前 SDD 模板版本对齐，但**不触碰**项目专属的条目内容。

#### 6.0.1 读取对比源

| 源 | 路径 |
|----|------|
| 模板（当前 SDD 版本） | `<skills>/.templates/context/context-index.yaml` |
| 工作区实际文件 | `.ai-sdd/context/context-index.yaml` |

#### 6.0.2 差异判定

从以下两个维度判断是否存在**结构或使用上的变化**，**忽略项目专属内容**（条目 path / summary 的具体值、业务举例等）：

**A. 头部使用指引（`#` 注释块，第一个 YAML 条目之前）**

对比两份文件头部注释，检查是否有：
- 新增了字段定义块（如新增了某个 key 的说明）
- 现有字段的语义或使用约束变更（描述变化、新增约束）
- 整块注释被删除或重组

忽略：项目专属的业务举例文字（通常在文末几行），此类差异属于工作区定制，不视为模板升级。

**B. 条目字段集（entry-level schema）**

收集模板中所有条目实际使用的字段名集合，与工作区条目字段名集合取差集：
- 有新字段出现在模板条目中而工作区条目普遍缺失 → 属结构升级
- 有旧字段在模板中已不再使用 → 属废弃提示

#### 6.0.3 差异展示与处理

**无结构/使用差异**：输出 `[OK] context-index 格式与使用指引已是最新`，继续 6.1。

**有差异时**，输出摘要：

```
## context-index 格式/使用指引差异（模板 vs 工作区）

A. 头部注释：[新增 / 变更 / 删除] <具体说明，例如：新增了某字段的使用约束>
B. 条目字段：[新增字段 <field>，<N> 个条目缺失] / [废弃字段 <field>，<N> 个条目仍存在]
```

询问用户：

```
更新选项：
  A) 智能更新（替换头部注释 + 按变化自动补全/清理条目字段）
  B) 仅更新头部注释
  C) 仅补全/清理条目字段
  D) 跳过（我自己处理）
```

#### 6.0.4 执行更新

**头部注释更新**：用模板头部注释整体替换工作区头部注释块；若工作区头部末尾有项目专属定制说明（可通过与模板对比识别多出的行），**追加保留**在新头部之后，不丢弃。

**条目字段补全/清理**：
- **新增字段**：对缺失该字段的条目，在对应位置插入字段及占位值，并提示用户补充实际内容
- **废弃字段**：列出仍存在废弃字段的条目，询问用户是否删除

> **保护规则**：只操作 `context-index.yaml` 这一个文件；不修改任何 context `.md` 文件；不改变现有条目的 `path` / `summary` / `scope` / `stage` / `load_policy` 具体值。

### 6.1 触发规则

| Phase 4 发现的变化 | 扫描 + 修改范围 |
|-------------------|----------------|
| `repositories[]` 新增 / 删除 / 改名 | `.ai-sdd/context/` 全量扫描（重点 `architecture-overview/*`、`data/*`） |
| `repositories[*].type` 变化 | `architecture-overview/*`、`engineering/*` |
| `repositories[*].{center_type, center_types, role, frontend_type}` 变化 | `system/*`、`data/*` |
| `architecture.backend_layers[]` 增删 / 改 alias / 改 kind | `system/系统整体架构*`、`sdd/核心业务分层模型*`、`sdd/编码实现检查清单*`、`sdd/开发任务分解清单*` |
| `database.type` 变化 | `engineering/*`、`data/*`、`sdd/数据库设计*` |
| `scopes[]` 显式覆盖增删 / 改 kind | `engineering/*` |
| `frontend.{h5,pc}.framework` 变化 | `engineering/前端*`、`design/` 相关 context |
| `tools.api_registry_mcp.endpoint` 启用/禁用切换 | `system/系统接口目录*`、`engineering/*` |

Phase 4 无任何变化 → 跳过 **6.1–6.2**，但 **6.0 仍然执行**（格式同步与 profile 变化无关）。

### 6.2 修改动作

对每个触发的扫描范围：

1. 用 read_file / grep 找出引用旧值的行。
2. 整理待修改清单，**向用户展示**：
   ```
   ### 待修改
   - .ai-sdd/context/system/系统整体架构.../README.md
     L23: "MySQL" → "Oracle"（database.type 变更）
     L45: "old-repo" → "new-repo"（repository 改名）
   ```
3. 询问用户：`A) 自动修改（直接写入）` / `B) 跳过（我自己改）`
4. 选 A → 逐文件执行修改并回显变更行；选 B → 记录到摘要，不写入。

### 6.3 Profile 派生 Context 占位符处理

读取并执行 `<skills>/_shared/profile-aware-context-rendering.md`：

1. 扫描 `.ai-sdd/context/` 中的 `{{to-be-ai-rendered:...}}` 标记，以及旧版 `待 ai-sdd-init 根据 project-profile...` profile 占位符。
2. 若存在标记，读取 `project-profile.yaml`，必要时参考已渲染的 `AGENTS.md` 仓库表。
3. 只替换占位符所在行或所在单元格，不重写整份 context 文件，不处理普通 `待补充`。
4. 替换完成后再次扫描，确保没有 profile 派生占位符残留。

### 6.4 Context 分发补充规则

读取并执行 `<skills>/_shared/context-distribution-rules.md`：

1. 从 `<skills>/.templates/context/_meta/context-distributed-rules.yaml` 读取规则文件；文件不存在时跳过本环节。
2. 按规则 `path_glob` 扫描 `.ai-sdd/context/`，列出命中文件并对照 `project-profile.yaml` 的 `match.fields` 逐条评估。
3. **默认 dry-run**：先打印"建议删除 / 跳删除"清单 + 判定证据，等用户输入 `y` 才执行 `rm`；`n` 或回车视为跳过。
4. 执行后输出汇总（命中规则数、命中文件数、用户选择、实际删除数、任何 WARN）。

> **安全约束**：本环节严禁自动 `rm`。`skip_if_modified=true` 是规则默认值，对已被用户/AI 改写的骨架文件默认跳过删除并 WARN。详见共享规则文档。

### 6.5 基线更新

Phase 6 结束后（无论 A/B），将当前 profile 写为新基线：

```bash
cp project-profile.yaml .ai-sdd/.last-update-profile.yaml
```

---

## Phase 7：验证与摘要

```bash
# 占位符残留
grep -rn '{{[A-Z_]*}}' AGENTS.md CLAUDE.md openspec/config.yaml \
  .vscode/mcp.json opencode.json .cursor/mcp.json .mcp.json .trae/mcp.json 2>/dev/null

# Profile 派生 context 占位符残留（应为 0）
if grep -rnF "{{to-be-ai-rendered:" .ai-sdd/context; then
  echo "✗ 存在未处理的 profile 派生 context 占位符"
  exit 1
elif grep -rnF "待 ai-sdd-init 根据 project-profile" .ai-sdd/context; then
  echo "✗ 存在未处理的 legacy profile 派生 context 占位符"
  exit 1
else
  echo "✓ 无 profile 派生 context 占位符残留"
fi

# 已禁用的 MCP 客户端残留文件检查（如 mcp_clients.cursor 改为 false 但 .cursor/mcp.json 仍存在）
# 检查并提示用户手动删除

# YAML / JSON 语法
python3 -c "import yaml; yaml.safe_load(open('openspec/config.yaml').read())"
for f in .vscode/mcp.json opencode.json .cursor/mcp.json .mcp.json .trae/mcp.json; do
  [ -f "$f" ] && python3 -m json.tool "$f" >/dev/null
done

# 保护边界（非 git 仓库时静默跳过）
git diff HEAD --name-only -- .ai-sdd/raw/ openspec/changes/ project-profile.yaml 2>/dev/null || true
```

### 摘要

```markdown
## SDD Update 摘要

### 包资产同步（Phase 0，由 aispec CLI 执行）
- sdd_version：<from> → <to>（或 "未变 / 已跳过 (--no-sync 或 --local)"）

### Schema Diff（Phase 3）
- 新增字段：<count 或 "无">
- 废弃字段：<count 或 "无">
- schema-changelog：<version> / ack：<ack> / 待确认条目：<count 或 "无">
- profile 修改：<yes/no>

### Profile 变化（Phase 4）
- 变化节：<list 或 "无变化">
- 首次 update / 增量 update：<说明>

### 渲染结果（Phase 5）
| 文件 | 状态 |
|------|------|
| AGENTS.md / CLAUDE.md / openspec/config.yaml | ✅ 已更新 / 无变化 |
| MCP 配置（按启用项） | ✅ 已更新 / ⚠️ 有残留待删除 |
| context 新增骨架 | ✅ 已补充 <count> 个 / 无新增 |
| .ai-sdd/ 新增子目录 | ✅ 已补充 <count> 个 / 无新增 |

### Context Index 格式同步（Phase 6.0）
- 头部注释：✅ 已更新 / 无变化 / 用户跳过
- 条目字段同步：✅ 已补充/清理 <count> 个 / 无差异 / 用户跳过

### Context 修改（Phase 6.1–6.2）
- 受影响文件：<count>
- 自动修改：<count> 处 / 用户跳过：<count> 处

### Context 分发补充规则（Phase 6.4）
- 命中规则：<count> 条 / 命中文件：<count> 个
- 评估摘要：<dry-run 结论一行>
- 用户选择：✅ 确认删除 N 个 / ❌ 取消 / ⏭️ 跳过（无规则 / 无命中）
- 实际删除：<count> 个 / 跳删除（已改写）：<count> 个 / WARN：<count> 条

### 备份
- 文件：`.ai-sdd-update-backup-<ts>.tar.gz`
- 恢复：`tar -xzf <backup> <path>`

### 验证
- 占位符残留：✅ 无
- YAML/JSON 语法：✅ 通过
- 保护边界：✅ `.ai-sdd/raw/` / `openspec/changes/` 未变动（`project-profile.yaml` 仅允许 Phase 3 经用户确认后修改）
```

---

## 重要规则

1. **全程中文交互**。
2. **统一入口** — 通过 `aispec render` 渲染；`<skills>/.templates/` 仅读不写。
3. **拒绝干净环境** — 已初始化指标全无 → 提示用 `ai-sdd-init`。
4. **保护边界绝不破** — `.ai-sdd/raw/` / `openspec/changes/` / context `.md` 只由 Phase 6 修改，且须经用户确认。`project-profile.yaml` 只由 Phase 3 经用户确认后修改。
5. **必备份必展示 diff** — 始终展示 Phase 5 的 diff，不得跳过。
6. **Phase 4 驱动 Phase 6.1–6.2** — 不重新 diff profile；Phase 6.0 始终执行。
7. **Phase 3.4** — 只读 changelog 的 `prompt_profile` / `profile_adjust_hint`，**禁止推理**；`prompt_profile: true` 时必须展示 hint 并等用户选 A/B/C 后才能写 ack；**禁止**未获用户回复就改 `schema_changelog_ack`。
8. **Phase 6.4 Context 分发补充规则严禁自动删除** — 必须先 dry-run 打印清单 + 判定证据，等用户显式输入 `y` 才执行 `rm`；`skip_if_modified=true` 是规则默认值，对已改写的骨架文件默认跳过删除并 WARN。
