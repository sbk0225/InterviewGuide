---
name: ai-sdd-init
description: SDD 工作区**干净环境**首次初始化（V2.1）。检测 bootstrap → 工作区扫描 → 生成 project-profile.yaml（schema 2.1）→ 调用 aispec render --all 渲染配置与 context 骨架 → 接收 raw 文档。**已初始化的环境请改用 ai-sdd-update**。
version: 2.0.0
updated: 2026-06-15

---

# ai-sdd-init — SDD 工作区首次初始化

## 触发

"ai sdd init" / "执行 ai-sdd-init" / "首次初始化本工作区"

---

## Preset 模式（aispec init --preset 触发时）

当用户通过 `aispec init --preset <name>` 初始化工作区时，**CLI（`init.js`）已自动完成**以下操作，**本技能无需介入**：

1. 从 `profiles/<name>.zip` 释放 `project-profile.yaml` 到工作区根
2. 释放 `context/` 到 `.ai-sdd/context/`（预置内容，无需骨架渲染）
3. 执行 `aispec render --config`（仅渲染 AGENTS/CLAUDE/MCP/openspec/config.yaml）
4. 保存 `.last-update-profile.yaml` 基线

**如果用户在已 preset 初始化的工作区中手动触发本技能**，执行下方 Phase 0.5 快速通道；命中后不进入 Phase 1 的干净环境检查（详细判定见 Phase 0.5）。

---

## Phase 0.5：preset 模式快速通道（在 Phase 1 之前执行）

**位置**：preset 检测放在 Phase 1"干净环境"检查**之前**，避免 preset 模式下 `openspec/config.yaml` 已存在而误触发"非干净环境"提示。

**判定条件**：若同时满足以下各项，说明 CLI 已完成 preset profile/context/config 初始化，**跳过 Phase 1–4**，直接进入 Phase 5，然后继续执行 Phase 6–8：

- `project-profile.yaml` 已存在于工作区根
- `.ai-sdd/context/context-index.yaml` 已存在
- `openspec/config.yaml` 已存在
- `.ai-sdd/.last-update-profile.yaml` 已存在
- `.ai-sdd/.installed-version` 已存在

**说明**：以上条件验证的是 CLI preset 路径已完成的稳定产物，而不是仅凭 profile/context 猜测 preset 身份。Phase 5 重复落档是幂等操作；Phase 7 仍需执行，因为 CLI preset 路径不会调用 `openspec init --tools`。若仅部分文件存在，不命中快速通道，继续 Phase 1 并按非干净环境规则处理。

---

## Phase 1：前置检查

| 检查项 | 通过条件 | 不通过时 |
|--------|----------|----------|
| `aispec` CLI 可用 | `aispec --version` 成功 | 终止：`npx aispec init` |
| `.ai-sdd/.installed-version` 存在 | 文件存在（bootstrap 已完成） | 终止：`aispec init --tools=<tool>` |
| `<skills>/.schemas/project-profile.schema.yaml` 存在 | `<skills>` = 本技能目录的上一级（如 `.qoder/skills/`） | 终止：`aispec init` 重新分发 |
| Python + PyYAML | `python3 -c "import yaml"` 成功；**版本须 > 3.11**（3.12+） | 终止：升级 Python 3 或 `python3 -m pip install pyyaml` |
| 干净环境 | `AGENTS.md` / `CLAUDE.md` / `openspec/config.yaml` / 任一 MCP 配置全无 | 询问用户：继续覆盖 / 改用 `ai-sdd-update` / 中止 |

---

## Phase 2：工作区扫描

1. 列出工作区根目录子目录，识别代码仓库（`.git/` / `package.json` / `pom.xml` / `build.gradle`）。
2. 若有 `.gitnexus/` 目录，优先用 GitNexus 查询架构辅助 profile 推断。
3. 用户提供初始文档（`--input <path>` 或对话粘贴）时暂存路径，Phase 6 落 raw。

输出"扫描发现"摘要给用户确认。

---

## Phase 3：生成或复用 project-profile.yaml

### 3.1 路径

| 路径 | 触发条件 | 行为 |
|------|----------|------|
| 复用 | `project-profile.yaml` 已存在 | 读取并展示概要，询问是否修改 |
| preset | 安装时用 `--preset` | 同上 |
| 新建 | 无 preset 且无现有 profile | 结合扫描结果与 schema 引导用户填写 |

### 3.2 询问方式

先读取 `<skills>/.schemas/project-profile.schema.yaml`（`<skills>` 为本技能目录的上一级，如 `.qoder/skills/`），结合 Phase 2 扫描结果，**自行判断哪些字段已能推断、哪些需要用户确认**，用最自然的方式组织问题：

- **能推断的字段**（如仓库路径、语言、类型）：直接展示推断结论，一并让用户整体确认或纠正，不必逐字段追问。
- **需要决策的字段**（如 design-mode、center_type/role、工具链配置）：单独提问，说明选项含义，接受自然语言回答。
- **可选且有合理默认的字段**（如 database、architecture.backend_layers）：整组展示默认值，用户可整体接受或指出需要修改的部分。

**禁止**把所有字段平铺为逐一追问的流水线；目标是让用户感觉在和一个了解项目的架构师对话，而不是在填表格。

需用户确认时，可自行选用 **AskUserQuestion** 或**终端自然语言**提问；若 `AskUserQuestion` 返回 `User dismissed dialog` 或空回答，改在对话中继续问，不要中止流程。

### 3.3 字段约束（必须遵守，不受提问方式影响）

**固定值，无需询问：**
- `schema_version: "2.1"`（固定，与 render.py SUPPORTED_SCHEMA_VERSIONS 一致）

**需要用户决策的关键字段：**
- `sdd.design-mode` — direct / playbook（说明区别后让用户选）
- `repositories[].center_type` / `role` — **仅 type=backend 仓库**，BSV（业务服务）/ PSV（页面服务），role 用一句话描述该服务职责
- `repositories[].frontend_type` — **仅 type=fullstack 仓库**，h5 | pc（可选）；有此字段时该仓库同时派生进 backend + frontend-{type} scope
- `repositories[].center_types` — **仅 type=fullstack 仓库**，列表，每项含 `type: BSV|PSV` + `role`；与 `frontend_type` 合计至少 2 种成分（即 fullstack 仓库必须包含 ≥2 种逻辑角色，否则应拆为 backend / frontend 单一仓库）
  - **关键约束**：fullstack 仅表示代码在一个仓库管理，运行时仍独立部署，PSV/BSV 之间仍走 CSF 调用，不能直接 import
- `repositories[].role` — **type=components 仓库**用一句话描述组件库能力（如 UI 组件、工具库、业务组件）
  - **关键约束**：components 表示可被多仓库通过构建期依赖直接引用（import/包引用）的共享模块，无 CSF/HTTP 远程调用语义；不得填写 `center_type` / `center_types` / `frontend_type`
- `tools.mcp_clients.*` — 与 `aispec install --tools` 对齐，未安装的默认关闭

**不询问、不写入（render.py 自动派生）：**
- `scopes[]` — 由 `repositories[].type` 派生；仅当用户主动要求自定义时才显式声明

**始终写入（即使与默认值相同）：**
- `paths.*` — 整块展示 schema 中的默认值，用户确认后原样写入；ai-tasks-change / ai-apply-change 等技能直接读 profile，缺失则得到空值

所有字段收集完成后，展示完整 YAML 供用户终审，确认后写入 `project-profile.yaml` 并做 YAML 语法校验，确保首行 `schema_version: "2.1"`。

### 3.4 fullstack 仓库采集指引

当扫描或用户声明某仓库 `type: fullstack` 时，按以下步骤追加采集：

1. **`frontend_type`**（可选）— 询问该仓库是否包含前端代码；若包含，确认类型 `h5` 或 `pc`。
2. **`frontend_framework`**（仅当 frontend_type 非空）- 前端框架枚举：`Vue` | `React` | `JSP+jQuery` | `Tapestry+jQuery` | `WADE`。前端语言由 render 推导（JSP+jQuery/Tapestry+jQuery->java，Vue/React/WADE->javascript），无需填写。
3. **`frontend_source_root`**（仅当 frontend_type 非空）- 前端源码根目录（工作区相对路径，如 `hall-center/web/`）。
4. **`center_types`**（列表）- 逐一采集该仓库包含的后端中心：每项含 `type: BSV|PSV` 和 `role`（一句话职责）。后端框架共享仓库级 `framework`，无需逐个配置。
5. **成分约束校验** - `frontend_type`（算 1 种）与 `center_types` 条目数合计 ≥ 2；不满足时提示用户改用 `backend` 或 `frontend-*` 类型。
6. **架构提示** - 说明 fullstack 仅代表代码同仓库管理，运行时各中心仍独立部署，PSV ↔ BSV 之间走 CSF 远程调用，禁止直接 import。

示例 YAML 片段（fullstack 仓库）：

```yaml
repositories:
  # 全栈仓库：前端 + 多中心后端在同一 Git 仓库
  - name: "hall-center"
    path: "hall-center"
    type: "fullstack"
    language: "java"
    framework: "CSF/AppFrame"       # 后端框架枚举：CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task
    display_name: "客户订单中心"
    frontend_type: "h5"          # 可选；有则同时派生 frontend-h5 scope
    frontend_framework: "Vue"    # 前端框架枚举：Vue | React | JSP+jQuery | Tapestry+jQuery | WADE
    frontend_source_root: "hall-center/web/"  # 前端源码根目录
    center_types:
      - type: "PSV"
        role: "页面服务层，承接前端受理请求"
      - type: "BSV"
        role: "业务服务层，管理订单全生命周期"
```

### 3.5 components 仓库采集指引

当扫描或用户声明某仓库 `type: components` 时，按以下步骤追加采集：

1. **`role`**（推荐）— 一句话描述组件库类型与能力（如「可复用 UI 表单/列表组件」）。
2. **禁填校验** — 确认未填写 `center_type` / `center_types` / `frontend_type`。
3. **架构提示** — 说明 components 仓库通过构建期依赖被消费方直接引用（import/包引用），不经过 CSF/HTTP 远程调用；变更时需评估对消费方的影响。

示例 YAML 片段（components 仓库）：

```yaml
repositories:
  - name: "shared-ui"
    path: "shared-ui"
    type: "components"
    language: "javascript"
    framework: "Vue"
    display_name: "共享 UI 组件库"
    role: "可复用表单、列表、弹窗等 UI 组件，供 PC/H5 前端直接 import"
```

---

## Phase 4：一次性渲染

```bash
cd <workspace-root>
aispec render --all
```

### 4.1 `--all` 做的事

| 步骤 | 内容 | 输出 |
|------|------|------|
| 配置 | 读 `<skills>/.templates/config/`，按 `tools.mcp_clients` 渲染 | `AGENTS.md`、`CLAUDE.md`、`openspec/config.yaml`、各 MCP 配置（最多 5 个：copilot/cursor/qoder|claude/opencode/trae） |
| context 骨架 | 读 `<skills>/.templates/context/`，原样复制各骨架 `.md`（仅新增：已存在的文件或同名目录均跳过，不覆盖） | `.ai-sdd/context/` 全套 + `context-index.yaml` |
| ai-sdd-tree | 读 `<skills>/.templates/ai-sdd-tree/`，补齐 `lib/tools/template/raw/requirements/artifacts`（仅新增：已存在子目录跳过，不覆盖） | `.ai-sdd/` 子目录树 |

### 4.2 Profile 派生 Context 占位符处理

读取并执行 `<skills>/_shared/profile-aware-context-rendering.md`：

1. 扫描 `.ai-sdd/context/` 中的 `{{to-be-ai-rendered:...}}` 标记，以及旧版 `待 ai-sdd-init 根据 project-profile...` profile 占位符。
2. 读取 `project-profile.yaml`，必要时参考已渲染的 `AGENTS.md` 仓库表。
3. 只替换占位符所在行或所在单元格，不重写整份 context 文件，不处理普通 `待补充`。
4. 替换完成后再次扫描，确保没有 profile 派生占位符残留。

### 4.3 输出检查

```bash
# 占位符残留（应为 0）
grep -rn '{{[A-Z_]*}}' AGENTS.md CLAUDE.md openspec/config.yaml \
  .vscode/mcp.json .cursor/mcp.json opencode.json .mcp.json .trae/mcp.json \
  .ai-sdd/context/ 2>/dev/null || echo "✓ 无占位符残留"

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

# YAML / JSON 语法
python3 -c "import yaml; yaml.safe_load(open('openspec/config.yaml').read())"
for f in .vscode/mcp.json .cursor/mcp.json opencode.json .mcp.json .trae/mcp.json; do
  [ -f "$f" ] && python3 -m json.tool "$f" >/dev/null && echo "✓ $f"
done
```

### 4.4 Context 分发补充规则

读取并执行 `<skills>/_shared/context-distribution-rules.md`：

1. 从 `<skills>/.templates/context/_meta/context-distributed-rules.yaml` 读取规则文件；文件不存在时跳过本环节。
2. 按规则 `path_glob` 扫描 `.ai-sdd/context/`，列出命中文件并对照 `project-profile.yaml` 的 `match.fields` 逐条评估。
3. **默认 dry-run**：先打印"建议删除 / 跳删除"清单 + 判定证据，等用户输入 `y` 才执行 `rm`；`n` 或回车视为跳过。
4. 执行后输出汇总（命中规则数、命中文件数、用户选择、实际删除数、任何 WARN）。

> **安全约束**：本环节严禁自动 `rm`。`skip_if_modified=true` 是规则默认值，对已被用户/AI 改写的骨架文件默认跳过删除并 WARN。详见共享规则文档。

---

## Phase 5：落档 update 基线

渲染完成后，将当前 `project-profile.yaml` 复制一份作为首次 update 的 diff 基线：

```bash
cp project-profile.yaml .ai-sdd/.last-update-profile.yaml
```

> 此文件供 `ai-sdd-update` Phase 4 做"自上次 update 以来 profile 改了什么"的对比。
> 若省略此步，下次 `aispec update` 将因无基线而对所有 context 文件做全量扫描。

---

## Phase 6：raw 文档（可选）

如 Phase 2 用户提供了文档：

1. 拷贝原始文件到 `.ai-sdd/raw/`（按文件名保留）；
2. 提示用户后续运行 `context-update` 把 raw 消化到 `.ai-sdd/context/`；
3. **不**在 init 阶段自动跑 context-update。

---

## Phase 7：初始化 OpenSpec 工作流

对每个从 CLI prompt 接收到的 tool 名称，依次执行：

```bash
openspec init --tools <tool-name>
```

例如 tools 为 `cursor,qoder` 时，依次执行：

```bash
openspec init --tools cursor
openspec init --tools qoder
```

**执行规则**：

- tools 列表来自 CLI 传入的 prompt 信息（格式：`cursor,qoder` 逗号分隔）；若未收到列表则跳过本 Phase。
- 每个 tool 单独执行一次，执行后检查退出码（exit 0 = 成功）。
- 失败时输出警告但**不中止**整体流程，失败原因记录到 Phase 8 摘要的"注意事项"中。
- 若 `openspec` 未安装，跳过本 Phase 并在摘要中注明"openspec 未安装，跳过 openspec init"。

---

## Phase 8：摘要

```markdown
## SDD Init 摘要

### 项目画像
- project: <display_name> (<name>)
- repositories: <count> 个（<frontend-count> 前端 + <backend-count> 后端 + <fullstack-count> 全栈 + <components-count> 共享组件库）
- scopes: <scope-list>
- design-mode: <direct|playbook>

### 渲染产物
- AGENTS.md / CLAUDE.md / openspec/config.yaml ✅
- MCP 配置：<已启用列表>
- .ai-sdd/context/ 骨架：<file-count> 个文件 + context-index.yaml ✅

### Context 分发补充规则（Phase 4.4）
- 命中规则：<count> 条 / 命中文件：<count> 个
- 评估摘要：<dry-run 结论一行>
- 用户选择：✅ 确认删除 N 个 / ❌ 取消 / ⏭️ 跳过（无规则 / 无命中）
- 实际删除：<count> 个 / 跳删除（已改写）：<count> 个 / WARN：<count> 条

### OpenSpec 初始化（Phase 7）
- openspec init --tools：<各 tool 执行结果，如 ✅ cursor / ✅ qoder / ⚠️ 跳过（openspec 未安装）>

### 校验
- 占位符残留：0
- YAML/JSON 语法：通过

### 后续
- 在每个代码仓库下 `gitnexus analyze` 建立索引
- 修改 `project-profile.yaml` → `ai-sdd-update`
- 把 `.ai-sdd/raw/` 中初始资料消化到 context → `context-update`
- 启动第一个变更 → `ai-new-change`
```

---

## 重要规则

1. **全程中文交互**。
2. **拒绝非干净环境** — 已有 AGENTS.md / 配置则提示用 `ai-sdd-update`。
3. **保护边界绝不破** — `.ai-sdd/context/` 实际内容由 `context-update` 维护；`openspec/changes/` 永不写。
4. **禁止复制辅助资产** — `.schemas / .templates / .scripts` 只能存在于 `<skills-dir>/` 下；禁止复制到工作区根或 `.ai-sdd/` 下；schema 文件直接引用 `<skills>/.schemas/project-profile.schema.yaml`，不要复制到工作区根。
5. **Phase 4 渲染必须是一次确定性脚本调用** — 不分步、不并行 subagent。
6. **Phase 4.4 Context 分发补充规则严禁自动删除** — 必须先 dry-run 打印清单 + 判定证据，等用户显式输入 `y` 才执行 `rm`；`skip_if_modified=true` 是规则默认值，对已改写的骨架文件默认跳过删除并 WARN。
