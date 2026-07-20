# delrepo 两阶段计划模板

## Step 1.4 第一阶段确认计划

向用户展示完整计划后等待确认：

```
待注销仓库清单：
  1. [已注册]   repo_path=<path>  repo_name=<name>
  2. [未注册]   repo_path=<path>  repo_name=<name>  → 跳过

【第一阶段 - 将自动清理（仅真源 + GitNexus）】
  - project-profile.yaml：repositories[].name=<name> 条目（V2.1 起 center_type/role 随该条目一并删除）
                          + 显式声明的 scopes[].repositories 引用（默认派生时无需处理）
  - GitNexus 索引：npx gitnexus remove
  - context-index.yaml：path 含 <name> 的条目

【第一阶段 - 需人工确认的手写段落】
  - 工作区布局（workspace-layout）.md 中属于该仓库的描述段落
  - GitNexus使用规则（gitnexus-rules）.md 中属于该仓库的段落
  （AI 将列出候选段落，由用户逐一确认后删除，不自动清除）

【派生文件 - 不在第一阶段直接编辑】
  - AGENTS.md / CLAUDE.md / openspec/config.yaml / 含 runtime-expand 的 SKILL.md
  - 第四步统一委托 ai-sdd-update 重渲染（skill 文件本身无需修改，已完全参数化）

【第二阶段 - 需用户确认的 context 文件】
  仓库专属文件（建议删除）：
    - .ai-sdd/context/system/api-drilldown/<package>/<file>.md
    - ...
  共享文件中的引用（建议删除相关段落）：
    - .ai-sdd/context/system/xxx.md（含 <name> 相关章节）

确认执行第一阶段？（派生文件由第四步 ai-sdd-update 重渲染处理）[y/n]
```

> 若所有仓库均为「未注册」，直接告知用户无需操作并结束执行。

---

## 第五步：第二阶段 context 处理确认

```
【第二阶段 - context 文件处理】

以下文件与仓库 <repo_name> 相关，请确认处理方式：

仓库专属文件（建议删除整个文件）：
  [ ] .ai-sdd/context/system/api-drilldown/<package>/<interface>.md
  [ ] .ai-sdd/context/business/<repo_name>-相关业务规则.md
  ...
  （注意：.ai-sdd/context/changes/ 下的文件已排除，不在此列表中）

共享文件中的段落（建议仅删除相关段落）：
  [ ] .ai-sdd/context/system/architecture-overview.md（含 <repo_name> 相关章节）
  [ ] .ai-sdd/context/business/xxx.md（第 N-M 行涉及该仓库）
  ...

请选择：
  A. 删除所有仓库专属文件 + 删除共享文件中的相关段落（推荐）
  B. 全部保留，不删除任何 context 文件
  C. 逐文件确认（每个文件单独询问）
```
