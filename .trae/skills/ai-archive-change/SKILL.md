---
name: ai-archive-change
description: AI 增强的 change 归档入口。先调用 openspec-archive-change 完成归档，然后按 `tools.gitnexus.mode` 分流刷新 GitNexus 索引并输出归档总结。用于 'ai archive'、'归档 change'、'完成归档' 等场景。
version: 2.0.0
updated: 2026-07-09

---

# AI 增强 Change 归档（ai-archive-change）

在 `openspec-archive-change` 之上叠加"按改动仓库刷新 GitNexus 索引 + 归档总结"，确保归档后知识图谱与代码保持同步。全程中文。

---

## 触发方式

- "ai archive"
- "归档 change"
- "archive change"
- "完成归档"
- "归档当前 change"

---

## 设计原则

1. **Wrapper 优先**：核心归档逻辑由 `openspec-archive-change` 完成。
2. **按 mode 决定索引刷新**：
   - `tools.gitnexus.mode=stdio`（默认）：归档后**先经用户确认**再按"实际改动的仓库"逐一执行 `npx gitnexus analyze`，避免后续 change 在过期图谱上工作。
   - `tools.gitnexus.mode=http`：本工作区只是 GitNexus MCP 客户端，**不在本地**触发 `npx gitnexus analyze`；仅在归档总结中提示用户在 MCP server 侧对 `changed_repos[]` 仓库重建索引。
3. **可中断**：任一阶段失败应给出明确恢复指引；索引刷新失败不视为归档失败。
4. **可追溯**：输出归档总结记录归档位置、刷新结果、后续动作建议。
5. **前置闭环顺序**：`verify → harvest → archive`。归档前应已完成 `ai-verify-change`（修复 CRITICAL）与 `context-harvest`（沉淀新知识），避免归档后 change 路径变化导致 harvest 报告路径失效。

---

## 流程总览

| 阶段 | 步骤 | 说明 |
|---|---|---|
| Phase 0 | 入参与归档前检查 | 选择 change，建议先 `ai-verify-change` 与 `context-harvest` |
| Phase 1 | 调用 openspec-archive-change + 按月归档 | 执行实际归档（移动到 archive/<yyyy-mm>/） |
| Phase 2 | 探测变更涉及的仓库 | 通过 git status 或 design 中的影响范围 |
| Phase 3 | 按仓库刷新 GitNexus 索引 | 按 `tools.gitnexus.mode` 分流：stdio 用户确认后逐仓 analyze；http 仅提示 |
| Phase 4 | 归档总结 | 输出归档报告 + 索引刷新结果 |

---

## Phase 0：入参与归档前检查

**步骤**：

0. **验证 openspec CLI 可用**：
   ```bash
   openspec --version
   ```
   若命令不可用（exit code ≠ 0），立即中止并提示："❌ openspec CLI 未安装或不在 PATH 中，请先安装后重试。"

1. 若用户未提供 change 名称，运行 `openspec list --json`，让用户选择活跃 change。
2. **强烈建议先验证**：判定本次归档前是否已经做过 verify 或 refine 评估：
   - 优先证据：`openspec/changes/<name>/eval-repair/repair-summary.md` 存在且 `archive readiness: ready`（由 `ai-refine-change` 产出，存在即代表跑过一轮评估修复闭环）。
   - 次优证据：本会话中已运行过 `ai-verify-change`（其报告**只在控制台输出，不落盘文件**，需结合会话记忆判断）。
   - 两项证据都没有时，通过 ask-questions 询问用户："建议先运行 `ai-verify-change` 确认无 CRITICAL 问题。是否仍要继续归档？"
     - 选项：`先运行 ai-verify-change` / `已确认过，直接归档` / `取消`
   - 用户选择"先运行 ai-verify-change"则调用该 skill 后再继续；选择"取消"则中止；选择"已确认过"才继续 Phase 1。
3. **建议先知识回流**：判定本次归档前是否做过 context-harvest，避免新知识随归档"沉默地沉到 archive/"而无法沉淀进上下文。
   - **顺序约束**：本步骤必须在步骤 2 之后执行——harvest 抽取的知识里不应混入已知 CRITICAL 问题；同时归档前做 harvest，change 路径（`openspec/changes/<name>/`）仍可访问，避免归档后 harvest 需改写报告路径。
   - 优先证据：`.ai-sdd/requirements/<name>/harvest-*.md` 存在（`context-harvest` 产物，至少一份即视为已执行过）。
   - 次优证据：本会话中已运行过 `context-harvest`（其报告**只在用户确认后落盘**，需结合会话记忆判断）。
   - 两项证据都没有时，通过 ask-questions 询问用户："建议先运行 `context-harvest` 把开发中的新知识沉淀进上下文。是否仍要继续归档？"
     - 选项：`先运行 context-harvest` / `本 change 无新增可沉淀知识，跳过` / `取消`
     - 用户选择"先运行 context-harvest"则调用该 skill 后再继续；选择"取消"则中止；选择"跳过"才继续 Phase 1。
   - **trivial change 豁免**：如果步骤 2 已判定本 change 属于纯 bugfix / 文档类修正 / 单文件改动，可跳过本步骤并在 Phase 4 总结中注明"无新增可沉淀知识"。
4. 加载 `project-profile.yaml -> repositories[]`，记录所有声明的仓库及其 `gitnexus_index`。
5. **确定 change 创建时间**（用于 Phase 2 git log 过滤）。按以下顺序取第一个可用的值：
   1. `openspec/changes/<name>/.openspec.yaml` 中的 `created_at` 字段（若存在）；
   2. `openspec status --change <name> --json` 返回结果中的 `created_at` / `mtime` 字段；
   3. `openspec/changes/<name>/proposal.md` 文件的 mtime（跨平台：macOS 用 `stat -f %m "<file>"`，Linux 用 `stat -c %Y "<file>"`，或统一用 `python3 -c "import os,sys; print(int(os.path.getmtime(sys.argv[1])))" "<file>"`）；
   4. 当前时间往前 30 天（兜底）。
   将解析结果记为 `<change-creation-date>`，供 Phase 2 使用。

---

## Phase 1：调用 openspec-archive-change

调用 `openspec-archive-change` skill，传入 change 名称。

**关键交互**（由官方 skill 自动处理，本技能仅 pass-through）：
- 不完整任务确认
- 不完整 artifact 确认
- delta spec 同步选择

若官方 archive 失败：报告失败原因，**不进入按月归档、Phase 2/3**，提示用户修复后重新运行。

**按月归档**：openspec-archive-change 把 change 归档到 `openspec/changes/archive/YYYY-MM-DD-<name>/`。运行 `date +%Y-%m` 取本次归档执行时的当前年月 `<yyyy-mm>`（如 `2026-07`），创建月份目录（不存在则自动创建）并把上一步的归档目录移入其中：

```bash
mkdir -p "openspec/changes/archive/<yyyy-mm>"
mv "openspec/changes/archive/YYYY-MM-DD-<name>" "openspec/changes/archive/<yyyy-mm>/"
```

若目标 `openspec/changes/archive/<yyyy-mm>/YYYY-MM-DD-<name>/` 已存在：停止，提示用户手动确认后处理，不覆盖。

**收集输出**：
- 归档目标路径：`openspec/changes/archive/<yyyy-mm>/YYYY-MM-DD-<name>/`
- 是否已同步 specs
- 任何 warning 信息

---

## Phase 2：探测变更涉及的仓库

**目标**：确定本次 change 实际改动了哪些仓库，避免对未改动的仓库做无谓的全量索引。

**步骤**：

1. **优先读取 apply 产物**（最准确）：

   依次检查以下文件是否存在：
   - `.ai-sdd/artifacts/changes/<name>/apply-report.md`：解析其"按层次的代码清单"中的文件路径，提取与 `repositories[].path` 匹配的仓库目录前缀，标记对应仓库为"已变更"。
   - `.ai-sdd/artifacts/changes/<name>/changed-files.md`（旧格式）：解析其中 `modified:`、`added:`、`deleted:` 前缀的路径，提取仓库目录前缀，标记对应仓库。
   - 若两者均不存在：继续步骤 2。

2. **降级：git 探测工作区改动**（apply 产物不存在时）：

   对每个 `repositories[].path`：
   ```bash
   # 检测未提交（staged 或 unstaged）的改动
   git -C <repo.path> diff --name-only HEAD -- .
   git -C <repo.path> status --short -- .
   ```
   有输出 → 标记为"已变更"（检测工作区实际改动，不依赖提交历史）。

3. **保守策略**：若步骤 1、2 均无法确定，**默认刷新所有 `gitnexus_index` 非空的仓库**（避免遗漏）。

**输出**：`changed_repos[]`，每项含 `name` / `path` / `gitnexus_index`。

---

## Phase 3：按仓库刷新 GitNexus 索引

Phase 3 开始前读取 `project-profile.yaml -> tools.gitnexus.mode`，缺省按 `stdio` 处理。

### mode=stdio

用 ask-questions 询问用户是否执行索引刷新：

```
header: "GitNexus 索引刷新"
question: "是否对本次改动涉及的仓库执行 npx gitnexus analyze 刷新索引？"
options:
  - label: "是，刷新索引"
    description: "对 changed_repos[] 全部仓库逐仓执行 npx gitnexus analyze"
  - label: "跳过"
    description: "跳过索引刷新，由用户后续手动处理"
```

用户选择「是」则对 `changed_repos[]` 逐仓执行：

```bash
cd <repo.path>
npx gitnexus analyze
```

每仓独立执行，不并行。若已有 embeddings 则加 `--embeddings` 参数。命令失败不阻断归档，记录 WARNING 即可。

### mode=http

跳过，不执行任何本地 GitNexus 命令。仅在 Phase 4 归档总结中提示："当前为 http 模式，请在 GitNexus MCP server 侧定期重新分析代码库以保持索引新鲜。"

---

## Phase 4：归档总结

按需读取 `assets/templates/archive-summary.md`，按其结构输出归档总结。

---

## 重要规则

1. **必须先归档再刷索引**：Phase 1 失败时严禁进入 Phase 2/3。
2. **索引刷新失败不阻断归档**：归档已是最终状态，索引可后续补救。
3. **逐仓串行**：禁止并行 `npx gitnexus analyze`，避免误用全局缓存。
4. **保留 embeddings**：当且仅当原有 embeddings > 0 时加 `--embeddings`。
5. **输出可执行**：失败项必须给出具体修复命令（含 cd 与参数）。
6. **不主动 git commit**：归档完成的文件移动由 OpenSpec 完成，但本技能**不**自动 `git add / commit`，由用户决定提交时机。可在总结中提示："归档涉及文件移动，请按需 git commit"。
7. **全程中文**。
8. **前置闭环顺序**：Phase 0 必须先 verify 再 harvest 再归档（`verify → harvest → archive`）。harvest 检测与 verify 检测独立判定，互不替代；harvest 报告缺失不阻断归档（用户可显式选择"跳过"），但归档总结中必须注明"未做知识回流"的原因。
9. **trivial change 豁免**：步骤 3 的"建议先知识回流"对纯 bugfix / 文档修正 / 单文件改动可豁免，Phase 4 总结中显式标注"无新增可沉淀知识"。
10. **按月归档目录**：月份目录按归档执行时的当前年月取值，不使用 change 创建时间；目录不存在必须自动创建；目标已存在时停止并交由用户处理，不覆盖已有归档。
