---
name: ai-sdd-repo-del
description: 从已有 SDD/OpenSpec 多仓库工作区中注销一个或多个代码仓库目录。适用于用户要求移除、注销、下线或清理仓库的场景，支持同时删除多个仓库。分两阶段：第一阶段清理真源（project-profile.yaml、GitNexus 索引、context-index.yaml）及手写 context 段落（需用户确认），派生文件（AGENTS.md/CLAUDE.md/openspec/config.yaml）统一委托 ai-sdd-update 重渲染；第二阶段扫描 .ai-sdd/context/ 关联文件并需用户确认后才删除。若用户未提供任何仓库目录路径或仓库名，立即拒绝并要求提供。触发词：移除仓库、注销仓库、删除 repo、ai sdd repo del、下线仓库。
version: 2.0.0
updated: 2026-06-15

---

# AI SDD 删除仓库

## 前置拦截

若请求未包含任何具体仓库目录路径或仓库名，立即拒绝并要求用户提供，停止后续操作。

支持一次删除多个仓库，每个仓库独立处理。

> **本 skill 不删除仓库目录本身**，只从 SDD 工作区的注册体系中注销该仓库（配置、上下文、索引等）。若需要同时删除目录，请用户手动确认后自行执行。

## 第一步：解析输入并确认计划

### 1.1 规范化每个仓库条目

对用户提供的每个仓库，规范化为：

| 字段 | 说明 |
|------|------|
| `repo_path` | 工作区相对路径，去掉前缀 `./` |
| `repo_name` | 默认为目录基础名，用户可显式指定不同的 GitNexus repo 名 |

**仅提供 repo_name（无路径）的处理**：若用户只提供了名称（如 `<repo_name>` 而非路径），先从 `project-profile.yaml` 的 `repositories[].name` 反查对应的 `path` 字段来得到 `repo_path`。若未在 `project-profile.yaml` 中找到，标记为「配置未注册」状态，并交由 1.2 做完整的多文件检查（AGENTS.md、CLAUDE.md、openspec/config.yaml），以确定最终是「部分注册」（有残留引用）还是「未注册」（全部无引用）。

### 1.2 存在性检查（幂等性）

对每个仓库执行只读检测，判断其注册状态：

- 读取 `project-profile.yaml`，检查 `repositories[].name` 是否包含 `repo_name`。
- 检查根目录 `AGENTS.md` / `CLAUDE.md` 的仓库表格行是否含该 `repo_name`。
- 检查 `openspec/config.yaml` 中是否有该 `repo_name` 的引用。

根据检测结果标记状态：

| 状态 | 说明 | 后续处理 |
|------|------|----------|
| `已注册` | project-profile.yaml 中找到该 repo_name | 执行完整注销流程 |
| `部分注册` | project-profile.yaml 中未找到，但其他文件仍有引用 | 仅清理残留引用 |
| `未注册` | 所有关键位置均无该仓库信息 | 跳过，输出跳过提示 |

### 1.3 关联内容扫描

对状态为「已注册」或「部分注册」的仓库，执行以下只读扫描，为删除计划提供完整清单：

**第一阶段（仅自动清理 profile / GitNexus / context-index 三处真源；派生文件统一交给 `ai-sdd-update`）：**
- `project-profile.yaml`：`repositories[]` 条目（V2.1 起 center_type/role 即随该条目一并删除；type=fullstack 时 frontend_type/center_types[] 也随条目一并删除）+ 显式声明的 `scopes[].repositories` 引用（若有）+ `frontend.*.source_root`
- GitNexus 索引（`npx gitnexus remove`）
- `.ai-sdd/context/context-index.yaml`：路径中含该 repo 的条目
- `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` / `GitNexus使用规则（gitnexus-rules）.md` 中的人工撰写段落（这部分不能由 profile 渲染，需要在第三步显式列出待确认删除的段落）

**派生文件（不在第一阶段直接编辑，全部交给 `ai-sdd-update` 第四步统一重渲染）：**
- 根目录 `AGENTS.md` / `CLAUDE.md`（仓库表格、GitNexus 映射、示例路径等）
- `openspec/config.yaml`（scope 描述、仓库专属规则、后端中心描述、前端源码根目录）
- MCP 配置（按 `tools.mcp_clients` 开关重渲染）

> 通用 SKILL.md（如 `ai-sdd-check`）已改为运行时读 profile，不需要重新渲染。

**第二阶段（context 文件，需用户确认）：**

```bash
# 扫描所有 context 文件中对该 repo_name 的引用
rg -l "<repo_name>" .ai-sdd/context/ 2>/dev/null
```

将找到的文件分类：
- **仓库专属文件**：文件名或路径中包含 `repo_name`，或文件内容几乎全部关于该仓库（如 api-drilldown 中的接口文档）→ 建议删除
- **共享文件中的引用**：该仓库只是文件中的一个章节或条目 → 建议只删除相关段落，保留文件
- **排除：`.ai-sdd/context/changes/` 下的文件**是按 change 维度管理的历史设计文档（设计约束、需求注释等），不属于仓库专属内容，不应加入删除候选列表。

> **兜底规则**：若无法确定某文件是否属于「仓库专属」，一律归入「共享文件中的引用」类，只删除相关段落，不删除整个文件。

### 1.4 输出删除计划并等待确认

按需读取 `assets/templates/delete-plan.md` 中的「Step 1.4 第一阶段确认计划」段，按其骨架向用户展示完整计划并等待确认。若所有仓库均为「未注册」，直接告知用户无需操作并结束执行。

## 第二步：初始读取

用户确认第一阶段后，读取以下文件（用于精确定位删除位置）：

1. `project-profile.yaml`
2. `.ai-sdd/context/context-index.yaml`
3. `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md`
4. `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md`

> AGENTS.md / CLAUDE.md / openspec/config.yaml 不在此读取，因为它们的派生信息将由第四步 `ai-sdd-update` 整体重渲染。

## 第三步：逐仓库执行第一阶段（循环）

**对每个已注册/部分注册的仓库依次执行，完成一个再处理下一个。本步骤只动 profile / GitNexus / context-index / 手写 context 段落 四类「真源」；派生文件全部留给第四步。**

**幂等性原则**：每处删除前先确认目标内容仍存在，已不存在则记录「已跳过（不存在）」。

### 3.1 清理 `project-profile.yaml`（V2.1）

- 从 `repositories[]` 中删除 `name == repo_name` 的整个条目块（`center_type` / `role` 随该条目一并删除，无需单独处理 `architecture.backend_centers`；type=fullstack 时 `frontend_type` / `frontend_framework` / `frontend_source_root` / `center_types[]` 也随该条目一并删除）。
- 若 profile 中**显式声明了** `scopes:`：从所有 `scopes[].repositories` 列表中删除该 `repo_name` 项（注意 type=fullstack 的仓库可能同时出现在 backend scope 和 frontend-{frontend_type} scope 中，需从所有关联 scope 中删除）；若某 scope 的 `repositories` 为空，保留该 scope 条目但清空列表，避免破坏结构。**若 profile 未显式声明 `scopes:`（走默认派生），跳过本步骤** -- scopes 会自动随 repositories 重新派生。
- 修改后验证 YAML 语法。

### 3.2 清理 GitNexus 索引

执行以下命令从 GitNexus 中移除该仓库索引：

```bash
(cd <repo_path> && npx gitnexus remove 2>/dev/null) || \
npx gitnexus remove --repo <repo_name> 2>/dev/null || \
echo "GitNexus remove 命令不可用，请手动清理：npx gitnexus list 后在仓库目录内执行 gitnexus clean"
```

若命令不可用，记录为待手动处理事项，不阻塞后续步骤。在最终摘要中指向 `ai-sdd-check` C4 修复项。

### 3.3 清理 `context-index.yaml` 中的仓库专属条目

- 删除 `path` 中包含该 `repo_name` 的条目（属于仓库专属 context 文件的注册项）。
- 共享 context 文件的条目不动。

### 3.4 清理手写 context 段落（需用户确认）

- 列出 `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 和 `GitNexus使用规则（gitnexus-rules）.md` 中明显属于该仓库的段落 / 表格行，**展示给用户确认后再精确删除**，不自动清除。
- 不修改 `AGENTS.md` / `CLAUDE.md` / `openspec/config.yaml` 等 config 派生文件（这类文件由第四步 `ai-sdd-update` 统一重渲染）；context 文件均为静态人工内容，无 profile 渲染，只在此步骤精确删除目标段落。

## 第四步：派生文件统一重渲染（委托 ai-sdd-update）

第三步完成后，`project-profile.yaml` 已经移除该仓库；AGENTS.md / CLAUDE.md / openspec/config.yaml / MCP 配置这些派生文件**统一通过 `ai-sdd-update` 重新渲染，不在 delrepo 内手工编辑任何派生文件**。

### 4.1 触发 ai-sdd-update（推荐路径）

调用 `ai-sdd-update` 技能：

- 重新渲染 `AGENTS.md` / `CLAUDE.md`，根据新 profile 自动剔除该仓库的表格行、映射条目和示例；
- 重新渲染 `openspec/config.yaml`，自动清理 scope 描述、仓库专属规则、后端中心、前端源码根目录中该仓库的引用；
- 重新渲染 MCP 配置（按 `tools.mcp_clients` 开关）；
- 显示 diff 并由用户确认覆盖。

### 4.2 ai-sdd-update 不可用时的降级路径

仅当用户暂时不便运行 `ai-sdd-update` 时，作为降级允许手工编辑 AGENTS / CLAUDE / openspec 等文件中显式列出该仓库的行。降级时须在最终摘要中标注「未触发 ai-sdd-update，建议后续重跑以确保所有派生信息一致」。

## 第五步：context 文件处理（需用户确认）

第一阶段执行完毕后，按需读取 `assets/templates/delete-plan.md` 中的「第五步：第二阶段 context 处理确认」段，按其骨架向用户呈现第二阶段详情。

根据用户选择执行：

- **选 A**：删除整个仓库专属文件；在共享文件中精确删除仅涉及该仓库的段落，保留文件其余内容。同时从 `context-index.yaml` 中删除已删文件的注册条目（若第一阶段未已删除）。
- **选 B**：跳过，在最终报告中标注「context 文件已保留，如需手动清理请参考扫描结果列表」。
- **选 C**：对每个文件/段落单独询问，按用户指示逐一处理。

## 第六步：最终审查

- 使用 `rg` 验证关键文件中已无该 repo_name 残留：

```bash
rg "<repo_name>" project-profile.yaml AGENTS.md CLAUDE.md openspec/config.yaml \
  .ai-sdd/context/sdd/工作区布局（workspace-layout）.md \
  .ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md \
  .ai-sdd/context/context-index.yaml \
  <skills-root>/ 2>/dev/null

# <skills-root> = 当前激活的 AI 工具 skills 目录，按存在性检测顺序匹配：
#   .github/skills/ / .claude/skills/ / .cursor/skills/ / .lingma/skills/ / .qoder/skills/ / .opencode/skills/ / .trae/skills/
# 多个工具目录共存时需依次扫描。
```

- 如果 `openspec/changes/` 目录中的历史 change 制品（specs、design、tasks 等）含有该 repo_name，这是正常的历史记录，**无需清理也不应报错**。若 rg 包含这类残留，在报告中标注为「历史 change 归档，合理保留」即可。
- 若仍有其他残留引用，逐条列出并确认是否为误删漏项。
- 验证 `project-profile.yaml` 和 `openspec/config.yaml` 的 YAML 语法。
- 检查工作区根目录 git 状态，确认变更范围在预期内。
- 提示用户可选操作：
  - 若需要同时删除仓库目录：`rm -rf <repo_path>/`（需用户手动执行）
  - 若 GitNexus remove 命令不可用：手动清理方式说明

## 完成前自检清单

报告完成前，对每个仓库逐项核查，并标注实际动作（「已执行」/「已跳过（不存在）」/「用户选择保留」）：

- [ ] 用户明确提供了仓库目录路径或 repo_name。
- [ ] **第三步只动了四类真源**：`project-profile.yaml` / GitNexus / `context-index.yaml` / 手写 context 段落；未直接编辑任何派生文件（AGENTS / CLAUDE / openspec / SKILL）。
- [ ] `project-profile.yaml` 中已删除 `repositories[]` 条目；若 profile 显式声明了 `scopes:`，已同步删除对应 `scopes[].repositories` 引用；未显式声明时跳过（自动派生会随 repositories 更新）。
- [ ] GitNexus 索引已清理，或记录了手动清理方式。
- [ ] `context-index.yaml` 中已删除该仓库专属 context 文件的注册条目。
- [ ] `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 和 `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md` 中手写说明性段落已删除（仅人工撰写部分，不含 profile 渲染部分）。
- [ ] **第四步已通过 `ai-sdd-update` 重新渲染**派生文件（AGENTS.md / CLAUDE.md / openspec/config.yaml / MCP 配置）；若走降级路径，已标注「未触发 ai-sdd-update，建议后续重跑」。
- [ ] context 文件已按用户选择处理（删除/保留/逐一确认），并输出了处理结果清单。
- [ ] `rg` 验证关键配置文件中无残留引用（或残留引用已明确标注为合理保留）。
- [ ] 输出了每个子步骤的实际动作摘要（执行/跳过/保留），以便用户了解本次运行实际做了哪些变更。
