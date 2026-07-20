---
name: context-gitcommit
description: "检查本次变更的 context 文档质量，确认后更新 README 变更日志并提交推送到 GitHub。用于 '提交上下文'、'同步 context'、'context commit'、'推送文档变更' 等场景。"
version: 2.0.0
updated: 2026-06-15

---
# 上下文文档提交（Context Git Commit）

完成上下文文档的质量检查 → 人工确认 → 可选调整 → 更新变更日志 → 提交推送到 GitHub 的完整流程。

---

## 触发方式

- `/context-gitcommit`
- "提交上下文变更"
- "同步 context 到 github"
- "context commit"

---

## 步骤

### 1. 识别本次变更的文档

本技能必须在已安装 SDD 的目标工程根目录执行，不在模板仓库中执行。提交前先用 `pwd` / `git rev-parse --show-toplevel` 确认当前 git root 是目标工程。

读取 `project-profile.yaml -> repositories[].path`，构建代码仓库路径集合（含所有 `type` 为 `backend` / `frontend-*` / `components` 的仓库），供步骤 2.3 判断"是否有源码变更混入"。

运行 `git status --short` 和 `git diff --name-only`，筛选出 `.ai-sdd/`、`openspec/`、`.github/`、`.vscode/`、`AGENTS.md` 中的变更文件。

将变更文件分类列出：
- **新增** (Untracked / Added)
- **修改** (Modified)
- **删除** (Deleted)
- **重命名** (Renamed)

如果没有任何变更文件，告知用户"无待提交的变更"并结束。

---

### 2. 上下文文档质量检查

对本次变更涉及的 `.ai-sdd/context/` 和 `openspec/` 文件，逐项执行以下检查：

#### 2.1 AI 编程适用性检查

- 文档内容是否为 AI 编码时需要的上下文（架构约束、数据模型、接口契约、业务规则等）？
- 是否包含无法被 AI 利用的内容（如会议纪要、人员讨论记录、非结构化笔记）？
- 标记不适合的内容并建议：移除、重写为结构化格式、或移至 `.ai-sdd/raw/`。

#### 2.2 歧义与矛盾检查

- 同一概念在不同文档中是否有矛盾的描述？
- 是否存在模糊术语（如"特殊处理"、"根据情况"）缺少具体定义？
- 数据类型、字段名、接口签名是否与代码仓库中的实际实现一致？
- 发现矛盾或歧义时，标注具体位置和内容。

#### 2.3 上下文归属检查

判断新增/修改的内容是否放在了正确的位置：

| 内容类型 | 正确位置 |
|---------|---------|
| 适用于所有变更的通用知识 | `.ai-sdd/context/<分类目录>/` 下的文件或子目录（典型分类目录：`business/data/engineering/system/security/supplementary`） |
| 仅适用于某个变更的专属上下文 | `.ai-sdd/context/changes/{change-name}/` |
| OpenSpec 制品（proposal/specs/design/tasks） | `openspec/changes/{change-name}/` |
| 原始需求文档 | `.ai-sdd/requirements/` |
| 非上下文的原始文档 | `.ai-sdd/raw/` |

重点检查：
- 变更专属内容（如某需求的边界场景、原型页面）是否误放在了通用目录下？
- 通用知识（如数据模型补充）是否误放在了变更目录下？
- 若新增文件位于一个**已拆分为目录**的上下文条目内（即 `path/` 以 `/` 结尾、包含多个子文件 + README.md 的目录），文件是否放在了该目录下的正确位置？

#### 2.4 L2 索引（子目录 README）一致性检查

对于本次变更涉及的**已拆分为目录的上下文条目**（即含 README.md + 多个子文件的目录），检查：

- 目录下的 `README.md` 的**文件清单**是否与实际文件一致（有文件新增/删除/重命名但 README 未同步更新？）
- README 中的**加载策略表**（阶段、scope、加载顺序、延迟加载建议、卸载建议）是否因本次内容变更需要调整？
- 若本次新增了子文件，README 文件清单中是否已补充该文件的条目及其内容详述？

> 仅检查本次变更涉及的目录，不对所有目录做全量审查。

#### 2.5 上下文完整性检查

- 本次变更是否引入了新概念/新接口/新表，但缺少对应的上下文文档？
- 如需新增文件，建议文件名和归属目录（或归属子目录）。

---

### 3. 输出检查报告

将检查结果汇总为结构化报告：

```
## 上下文检查报告

### 变更概览
- 新增 X 个文件，修改 Y 个文件，删除 Z 个文件

### 检查结果
| # | 文件 | 检查项 | 状态 | 说明 |
|---|------|--------|------|------|
| 1 | xxx  | 适用性 | ✅/⚠️/❌ | ... |

### 需要确认的问题
1. ...
2. ...

### 建议调整
1. ...
2. ...
```

---

### 4. 等待人工确认

使用 ask-questions 工具向用户确认：

- 如果检查全部通过（无 ⚠️ 或 ❌）：询问"检查通过，是否直接提交？"
  - 选项：`直接提交` / `我要做调整` / `取消`
- 如果存在问题项：列出问题，询问处理方式
  - 选项：`按建议调整后提交` / `忽略问题直接提交` / `我手动调整` / `取消`

如果用户选择**取消**，结束流程。
如果用户选择**我手动调整**，提示用户完成后再次触发本技能。

---

### 5. 执行调整（如果需要）

根据用户确认的调整方案，执行文件修改：
- 移动文件到正确目录
- 修正歧义或矛盾内容
- 新增缺失的上下文文件

调整完成后，回到步骤 2 做快速复检（仅检查调整涉及的文件）。

---

### 6. 更新 README 变更日志

变更日志 README 路径（不在本技能内硬编码具体文件名）：

- 默认使用工作区根目录 `README.md` 的 `## 变更日志` 节。
- 若项目将变更日志放在其他文件，由用户在确认提交前指明路径。

在该 README 的 `## 变更日志` 部分（如不存在则创建该 section）追加一条记录：

```markdown
### YYYY-MM-DD

- **新增**: 简述新增的文档及用途
- **修改**: 简述修改的文档及变更点
- **删除**: 简述删除的文档及原因
```

格式要求：
- 日期使用 ISO 格式（YYYY-MM-DD）
- 每条记录简明扼要，一行描述一个文件或一组相关文件
- 按时间倒序排列（最新在前）

---

### 7. 提交、同步并推送到 GitHub（处理并发提交）

先获取当前分支名和默认 remote：

```bash
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD)

# 优先使用 upstream remote；其次按 git remote 顺序取第一个；都没有则报错由用户处理
DEFAULT_REMOTE=$(git rev-parse --abbrev-ref "@{u}" 2>/dev/null | awk -F'/' '{print $1}')
if [ -z "$DEFAULT_REMOTE" ]; then
  DEFAULT_REMOTE=$(git remote | head -n 1)
fi
if [ -z "$DEFAULT_REMOTE" ]; then
  echo "❌ 当前仓库没有配置任何 remote。请先 git remote add 后再运行 context-gitcommit。"
  exit 1
fi
```

然后提交本地变更：

```bash
git add -A
git commit -m "<type>: <简述>"
```

#### 7.1 首次推送

```bash
git push "$DEFAULT_REMOTE" "$CURRENT_BRANCH"
```

#### 7.2 如果推送被拒绝（non-fast-forward），执行自动同步后重推

默认使用 **rebase 策略**（保持历史线性，适合文档类提交）：

```bash
git fetch "$DEFAULT_REMOTE" "$CURRENT_BRANCH"
git rebase "$DEFAULT_REMOTE/$CURRENT_BRANCH"
git push "$DEFAULT_REMOTE" "$CURRENT_BRANCH"
```

如果团队明确要求保留 merge commit，则改用 **merge 策略**：

```bash
git fetch "$DEFAULT_REMOTE" "$CURRENT_BRANCH"
git merge --no-ff "$DEFAULT_REMOTE/$CURRENT_BRANCH"
git push "$DEFAULT_REMOTE" "$CURRENT_BRANCH"
```

建议：默认先尝试 rebase；仅在团队规范要求时使用 merge。

#### 7.3 自动同步出现冲突时的处理

如果 `git rebase` 或 `git merge` 出现冲突，暂停自动流程，执行：

```bash
git status --short
git diff --name-only --diff-filter=U
```

并向用户输出冲突处理指引：

1. 打开冲突文件，处理 `<<<<<<<`、`=======`、`>>>>>>>` 标记。
2. 解决后执行 `git add <冲突文件>`。
3. 若是 rebase 流程：执行 `git rebase --continue`，直到无冲突。
4. 若是 merge 流程：全部 `git add` 后执行 `git commit` 完成合并提交。
5. 最后执行 `git push "$DEFAULT_REMOTE" "$CURRENT_BRANCH"`。

若用户希望放弃本次自动同步：

- rebase 冲突时：`git rebase --abort`
- merge 冲突时：`git merge --abort`

冲突阶段使用 ask-questions 工具让用户选择：

- `我已手动解决，继续推送`
- `放弃本次同步（abort）`
- `改用 merge/rebase 策略重试`
- `取消`

对于持续并发导致的再次推送失败，可重复"fetch + rebase(或 merge) + push"流程，最多重试 2 次；仍失败时提示用户稍后重试或人工介入。

提交信息规范（Conventional Commits 子集）：
- `docs:` — 纯文档/上下文变更（默认推荐）
- `chore:` — 配置文件、工具、索引调整
- `refactor(context):` — 上下文结构重组（拆分/合并/迁移）
- 提交信息使用中文简述本次变更内容；不要用 `feat:` 表示文档变更

推送完成后，输出确认信息：
```
✅ 已提交并推送到 GitHub
   commit: <hash> <message>
   文件数: X 个新增, Y 个修改, Z 个删除
```

---

## 注意事项

- 本技能聚焦上下文工程相关的元数据/文档变更（典型路径：`.ai-sdd/`、`openspec/`、`.github/`、`.vscode/`、`AGENTS.md`、`CLAUDE.md`、`README.md`）。
- **默认不混入业务代码仓库的源码改动**。代码仓库列表运行时从 `project-profile.yaml -> repositories[].path` 读取（含所有 `type` 为 backend / frontend-* / components 的仓库）；若 git status 显示同时存在源码变更与上下文变更，使用 ask-questions 让用户选择：`仅提交上下文变更（推荐）` / `合并提交` / `取消`。
- 如果 `git push` 因网络失败，提示用户手动重试
- 如果 `git push` 因并发提交被拒绝，必须先执行自动同步流程（7.2）；冲突时按 7.3 指引处理
