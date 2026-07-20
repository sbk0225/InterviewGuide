---
name: ai-sdd-repo-add
description: 向已有 SDD/OpenSpec 多仓库工作区注册一个或多个新代码仓库目录。适用于用户要求 onboard、注册、添加或集成新仓库/模块的场景，支持同时添加多个仓库并指定类型（前台PC、前台H5移动端、后台、全栈fullstack、共享组件库components）。涵盖 project-profile.yaml 更新、GitNexus repo 分析、git init，以及委托 ai-sdd-update 重渲染 AGENTS.md/CLAUDE.md/openspec/config.yaml 等派生文件，最终做一致性校验。若用户未提供任何仓库目录路径，立即拒绝并要求提供。
version: 2.0.0
updated: 2026-06-15

---

# AI SDD 新增仓库

## 前置拦截

若请求未包含任何具体仓库目录路径，立即拒绝并要求用户提供，停止后续操作。不允许从模糊的模块名称中自行推断路径。

支持一次添加多个仓库，每个仓库独立指定路径和类型。

## 第一步：解析输入并确认计划

### 1.1 规范化每个仓库条目

对用户提供的每个仓库，规范化为以下字段：

| 字段 | 说明 |
|------|------|
| `repo_path` | 工作区相对路径，去掉前缀 `./` |
| `repo_name` | `project-profile.yaml -> repositories[].name`，默认为目录基础名 |
| `gitnexus_index` | GitNexus 注册别名，默认为 `repo_name`；仅在需要自定义别名时单独指定 |
| `repo_type` | 见下方类型映射表 |

### 1.2 仓库类型映射

根据用户描述或目录名推断 `repo_type`，若无法确定则询问用户：

| 用户描述 | `type` 值 | `language` 默认 | `framework` 提示 |
|----------|-----------|----------------|-----------------|
| 后台、后端、server、service | `backend` | `java` | CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task（询问用户；Task 用 center_type:BSV + role 说明） |
| 前台PC、PC前端、desktop | `frontend-pc` | `javascript` | Vue | React | JSP+jQuery | Tapestry+jQuery | WADE（询问用户） |
| 前台H5、H5、移动端、mobile、hybrid | `frontend-h5` | `javascript` | Vue | React | JSP+jQuery | Tapestry+jQuery | WADE（询问用户） |
| 全栈、fullstack、前后端一体 | `fullstack` | `java` | 后端 CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task；另需确认 `frontend_type`（`h5` / `pc`）、`frontend_framework`（Vue | React | JSP+jQuery | Tapestry+jQuery | WADE）、`frontend_source_root` 及具体 `center_types[]` |
| 组件库、共享组件、UI 组件、工具库、utils、shared、components | `components` | 按实际推断 | 按实际推断；建议确认可选的 `role`（一句话描述组件库能力） |

对 `language` 和 `framework` 不确定时，优先参考 `project-profile.yaml` 中同类型仓库已有的值，再询问用户。

### 1.3 幂等性预检

在输出确认计划前，先对每个仓库执行幂等性检测（只读），判断其注册状态：

- 读取 `project-profile.yaml`，检查是否有且仅有一条 `repositories[]` 同时精确匹配 `name == repo_name` 和规范化后的 `path == repo_path`。（**唯一真源**，AGENTS.md / CLAUDE.md 是派生文件，不作为仓库身份判断依据）
- 若存在同名不同路径、同路径不同名或重复精确匹配的条目，标记为仓库身份冲突，先修正冲突，不得继续追加条目。
- 检查 `{repo_path}` 是否为独立 Git 仓库根目录，而不是仅处于工作区父级 Git 仓库中。
- 检查 `{repo_path}/.gitnexus/` 是否存在且非空；再按 3.3 节检查 GitNexus 生成文件和仓库列表。

根据检测结果，将每个仓库标记为以下状态之一：

| 状态 | 说明 | 后续处理 |
|------|------|----------|
| `身份冲突` | 存在同名不同路径、同路径不同名或重复精确匹配条目 | 先修正冲突，禁止继续注册 |
| `全新` | project-profile.yaml 中未找到精确匹配条目，且无仓库身份冲突 | 执行完整注册流程 |
| `部分注册` | 已有唯一精确匹配条目，但条目字段、独立 Git 仓库、GitNexus 分析或必需 YAML 文件不完整 | 跳过已存在的项，仅补充缺失项 |
| `已完整注册` | 唯一精确匹配条目和三个必需 YAML 文件有效，且独立 Git 仓库与 GitNexus 分析完整 | 跳过，仅输出跳过提示 |

### 1.4 输出确认计划

解析和预检完成后，按需读取 `assets/templates/confirm-plan.md`，按其骨架向用户展示摘要并等待确认。若所有仓库均为「已完整注册」，直接告知用户无需操作并结束执行。

## 第二步：初始读取

确认后，从工作区根目录读取以下最小权威上下文（只读一次，供所有仓库共享）：

1. `project-profile.yaml`（真源：仓库列表、架构层次、scope 映射）
2. `.ai-sdd/context/context-index.yaml`
3. `openspec/config.yaml`
4. `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md`
5. `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md`

> `AGENTS.md` / `CLAUDE.md` 是基于 `project-profile.yaml` 的渲染产物，不需要预读取；所有仓库信息应以 `project-profile.yaml` 为准。

对每个仓库运行审计脚本（只读，用于生成初始检查清单）：

```bash
python3 <skills-root>/ai-sdd-repo-add/scripts/audit_sdd_repo_addition.py \
  <repo_path> --workspace <workspace_root> --repo-name <repo_name> --repo-type <repo_type>
```

其中 `<skills-root>` 取自本 SKILL.md 所在目录的父目录（即 `ai-sdd-repo-add/` 的父级），常见取值按当前安装目录实际探测：

- `.github/skills/`
- `.claude/skills/`
- `.cursor/skills/`
- `.opencode/skills/`
- `.qoder/skills/`
- `.trae/skills/`

该脚本只读检查目标仓库的基本注册状态：独立 Git 仓库根目录、非空 `.gitnexus/` 目录、`project-profile.yaml` 中唯一精确匹配的目标仓库条目，以及 `project-profile.yaml`、`openspec/config.yaml`、`.ai-sdd/context/context-index.yaml` 三个 YAML 文件。它不扫描 Markdown、工具 skill 或其他派生文件；GitNexus 生成文件与仓库列表仍按 3.3 节单独验证。

## 第三步：逐仓库执行（循环）

**对清单中的每个仓库依次执行以下步骤**，完成一个再处理下一个：

**幂等性原则**：每个子步骤执行前先检查目标是否已存在，已存在则跳过该子步骤并记录「已跳过（已存在）」，不存在或不完整则执行并记录「已执行」。

### 3.1 前置校验与 git 初始化

- 校验 `repo_path` 目录存在且位于工作区内。
- 若 `{repo_path}` 已是独立 Git 仓库根目录，跳过 git 初始化，记录「git 已初始化，跳过」。
- 若目录尚未成为独立 Git 仓库根目录，执行 `(cd <repo_path> && git init .)`；不能仅以其处于工作区父级 Git 仓库中作为已初始化依据。

### 3.2 更新 `project-profile.yaml`（V2.1）

- 若 `repositories[]` 中已有唯一一条同时精确匹配 `name == repo_name` 和规范化后 `path == repo_path` 的条目，跳过新增并记录「project-profile.yaml 已包含该仓库，跳过」。
- 若存在同名不同路径、同路径不同名或重复精确匹配条目，先修正冲突，不得新增仓库条目。
- 若不存在精确匹配且无冲突，在 `repositories[]` 中新增一条记录。所有类型都必须填写 `name`、`path`、`type`、`language`、`framework`；不同 `type` 另有不同的可选字段和约束：
- `gitnexus_index` 对所有类型均可选，缺省取 `name`；若用户指定了不同的 GitNexus 别名，则填写该非空字符串。

**backend 仓库**（若属于 BSV/PSV 服务中心，填写可选的 `center_type` 与 `role`；脚本、文档等非服务型后端仓库可省略）：

```yaml
- name: "<repo_name>"
  path: "<repo_path>"
  type: "backend"
  language: "<language>"
  framework: "<framework>"
  display_name: "<display_name>"      # 可选；缺省取 name
  gitnexus_index: "<gitnexus_index>"  # 可选；缺省取 name
  center_type: "BSV"                  # 可选；BSV | PSV
  role: "<本中心承担的能力>"           # 可选
```

**frontend-pc / frontend-h5 仓库**：

```yaml
- name: "<repo_name>"
  path: "<repo_path>"
  type: "frontend-h5"                # 或 frontend-pc
  language: "<language>"
  framework: "<framework>"
```

**fullstack 仓库**（前后端一体；按实际填写可选的 `frontend_type` 和 `center_types[]`，两者合计至少 2 个成分）：

```yaml
- name: "<repo_name>"
  path: "<repo_path>"
  type: "fullstack"
  language: "<language>"          # 后端语言；前端语言由 frontend_framework 推导
  framework: "CSF/AppFrame"      # 后端框架枚举：CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task
  frontend_type: "h5"            # h5 | pc - 决定归入的前端 scope
  frontend_framework: "Vue"      # 前端框架枚举：Vue | React | JSP+jQuery | Tapestry+jQuery | WADE
  frontend_source_root: "<repo_path>/web/"  # 前端源码根目录
  center_types:                      # 与 frontend_type 合计至少 2 个成分
    - type: "PSV"
      role: "页面服务层"
    - type: "BSV"
      role: "业务服务层"
```

> `fullstack` 仓库 scope 派生规则：同时归入 **backend** scope 和 **frontend-{frontend_type}** scope（例如 `frontend_type: "h5"` → 同时属于 backend + frontend-h5）。

**components 仓库**（共享组件库；可选填写 `role`，禁填 center_type / center_types / frontend_type）：

```yaml
- name: "<repo_name>"
  path: "<repo_path>"
  type: "components"
  language: "<language>"
  framework: "<framework>"
  display_name: "<display_name>"
  role: "<组件库能力一句话描述>"      # 可选
```

**不需要手动维护**的字段（render.py 加载时按 `repositories[].type` 派生）：
- `scopes[*]`：默认派生 backend/frontend-h5/frontend-pc/components，加新仓库后无需改 scopes（仅当之前对 scopes 做了显式覆盖才需要同步）。fullstack 仓库会自动同时计入 backend 和对应 frontend scope；components 仓库计入 components scope。
- `architecture.backend_centers`：V2.1 已废弃此顶层字段，center 信息直接挂在 repository 条目上。

### 3.3 运行 GitNexus 分析

- 仅当 `{repo_path}/.gitnexus/` 非空、`AGENTS.md` / `CLAUDE.md` 的 GitNexus 区块有效，且 `gitnexus list` 或 `list_repos` 中存在正确的 `gitnexus_index` 时，才跳过 analyze 并记录「GitNexus 已分析，跳过」。
- 若任一条件不满足，执行：

```bash
(cd <repo_path> && npx gitnexus analyze --name <gitnexus_index>)
```

若工作区使用 `gitnexus` 而非 `npx gitnexus`，遵循本地约定。

`npx gitnexus analyze --name <gitnexus_index>` 会在仓库目录内自动生成 `AGENTS.md` 和 `CLAUDE.md`（以 `<!-- gitnexus:start -->` / `<!-- gitnexus:end -->` 标记），并使用指定别名注册索引。分析完成后验证：
- `{repo_path}/AGENTS.md` 存在，heading 和 resource URI 中显示正确的 `gitnexus_index`。
- `{repo_path}/CLAUDE.md` 存在，内容与 AGENTS.md 一致。
- 新仓库以正确的 `gitnexus_index` 通过 `list_repos` MCP 工具或 `gitnexus list` 出现在 GitNexus 列表中。

> 当存在多个仓库时，所有仓库的 3.1～3.3 处理完毕后，再统一执行第四步。

## 第四步：统一更新公共文件（委托 ai-sdd-update 重新渲染）

所有仓库的 per-repo 步骤完成后，**禁止手工编辑分散在 AGENTS.md / CLAUDE.md / openspec/config.yaml / 工具 skill 目录等位置的派生信息**。这些文件都是基于 `project-profile.yaml` 的渲染产物，应统一通过 `ai-sdd-update` 重新渲染。

### 4.1 触发 ai-sdd-update（推荐路径）

调用 `ai-sdd-update` 技能：

- 重新渲染 `AGENTS.md` / `CLAUDE.md`（按 `project-profile.yaml -> repositories[]` 自动展开仓库表格、GitNexus 映射、硬规则示例）；
- 重新渲染 `openspec/config.yaml`（按 profile 补全 scope 描述、仓库专属规则、后端中心决策、前端源码根目录）；
- 重新渲染 MCP 配置（按 `tools.mcp_clients` 开关）；
- 显示 diff 并由用户确认覆盖。

> 通用 SKILL.md（如 `ai-sdd-check` 等）已改为运行时读 profile，**不需要**重新渲染。

### 4.2 SDD 上下文人工补充

其余 context 文件均为人工/AI 填充内容（非 profile 派生），仅在新仓库确实改变了架构事实时补充：

- 仅在新仓库改变了架构、模块能力、集成归属、API 目录、代码模式或环境假设时，才更新 `system/` / `engineering/` / `business/` 上下文。
- 对目录型上下文，先读 `README.md` / 索引，确认新仓库归属后再更新具体文件。
- **若为新仓库创建了任何新 context 文件**，必须在 `.ai-sdd/context/context-index.yaml` 中登记对应条目（含 `stage`、`scope`、`load_policy`）。未在索引中注册的 context 文件会被下游 AI 工作流静默忽略。

### 4.3 工具目录降级处理

仅当用户暂时不便运行 `ai-sdd-update` 时，作为降级允许直接手工补全 AGENTS / CLAUDE / openspec 等文件中显式列出仓库的位置；但须在最终摘要中标注「未触发 ai-sdd-update，建议后续重跑」。

## 第五步：最终审查

- 对每个新仓库重新运行审计脚本，解决所有缺失的必填位置。
- 使用 `python3 <skills-root>/ai-sdd-repo-add/scripts/audit_sdd_repo_addition.py <repo_path> --workspace <workspace_root> --repo-name <repo_name> --repo-type <repo_type> --strict` 验证目标仓库已完成基本注册。
- 验证 `project-profile.yaml`、`openspec/config.yaml` 和 `.ai-sdd/context/context-index.yaml` 的 YAML 语法。
- 检查工作区根目录和每个新仓库内的 git 状态。
- 若修改了现有代码符号，须在编辑前运行 GitNexus `impact`，编辑后运行 `detect_changes({repo: "<gitnexus_index>"})`；若仅做配置注册，说明本次未改动任何已有代码符号。

## 完成前自检清单

报告完成前，对每个仓库逐项核查，并标注实际动作（「已执行」/「已跳过（已存在）」/「已部分补充」）：

- [ ] 用户明确提供了仓库目录路径，且 `repo_type` 已确认（非推断歧义）。
- [ ] 仓库目录是独立 Git 仓库根目录；若原本不是，已在仓库目录内执行 `git init .`；若已是则跳过。
- [ ] `project-profile.yaml` 中存在且仅存在一条同时精确匹配 `repo_name` 与 `repo_path` 的仓库条目，不存在同名不同路径、同路径不同名或重复精确匹配条目。
- [ ] `gitnexus_index` 缺省取 `repo_name`；若显式填写，则为非空字符串，并与 GitNexus 实际注册别名一致。
- [ ] `project-profile.yaml` 中 `type` 字段与用户指定类型一致（`backend` / `frontend-pc` / `frontend-h5` / `fullstack` / `components`）；`scopes[]` 默认按 `repositories[].type` 自动派生，无需手动维护（仅当 profile 中显式声明了 `scopes:` 时才需同步）。
- [ ] **backend 专项校验**（仅 `type: backend` 时）：`center_type` 与 `role` 均可选；若填写 `center_type`，值为 `BSV` 或 `PSV`；若填写 `role`，值为字符串。
- [ ] **fullstack 专项校验**（仅 `type: fullstack` 时）：`frontend_type` 若填写则值为 `h5` 或 `pc`（可选，纯多层后端仓库可不填）；`center_types[]` 结构正确，每个成分含 `type`（BSV|PSV）和 `role`；成分合计 ≥ 2（有 `frontend_type` 计 1 + `center_types` 条目数）。
- [ ] **components 专项校验**（仅 `type: components` 时）：未填写 `center_type` / `center_types` / `frontend_type`；`role` 可选，若填写则为字符串，用于描述组件库能力。
- [ ] 已通过 `ai-sdd-update`（推荐）或降级人工编辑，把新仓库同步到 `AGENTS.md` / `CLAUDE.md` / `openspec/config.yaml` / MCP 配置；若走降级路径，已标注「未触发 ai-sdd-update，建议后续重跑」。
- [ ] 已对该仓库运行 GitNexus 分析（或确认已存在正确的分析结果），`{repo_path}/AGENTS.md` 和 `{repo_path}/CLAUDE.md` 存在且包含正确的 `gitnexus_index`。
- [ ] 最终审计报告中，该仓库的所有必填 repository-identity 条目均已就绪；仅需审查的 TODO 项已更新或明确标注为不适用。
- [ ] 输出了每个子步骤的实际动作摘要（执行/跳过/补充），以便用户了解本次运行实际做了哪些变更。
