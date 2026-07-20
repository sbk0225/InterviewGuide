---
name: code-table-discover
description: 在 profile 定义的仓库中扫描 DAO/BO/IValue/Engine/Mapper/Repository/SQL 等代码使用到的数据库表，或更新 `.ai-sdd/context/data/` 下表业务含义索引时使用。
version: 2.0.0
updated: 2026-06-15

---

# 代码表发现

| 资源 | 路径 |
|------|------|
| 扫描脚本 | `<skills-root>/code-table-discover/scripts/discover_tables.py`（`<skills-root>` 按存在性检测：`.github/skills/` / `.claude/skills/` / `.cursor/skills/` / `.lingma/skills/` / `.qoder/skills/` / `.opencode/skills/` / `.trae/skills/`） |
| 索引文件 | 通过 `context-index.yaml` → data 目录 README → 文件清单动态定位（步骤 0） |

## 工作流程

### 0. 定位索引文件（每次执行前先做）

1. 读 `.ai-sdd/context/context-index.yaml`，在 `data/` 段找到 summary 含"表业务含义索引"或"数据模型"的**目录型**条目（`path` 以 `/` 结尾），记其 `path`。
2. 读该目录的 `README.md`（`.ai-sdd/context/<path>README.md`），在文件清单中找到"数据表业务含义索引/table-business-index"文件，记其文件名。
3. 拼出完整路径 `.ai-sdd/context/<path><文件名>`，后续以 `--business-index <该路径>` 传入。

无 `data/` 目录条目或 README 无相关文件 → 索引不存在，步骤 4 的 `--write-context` 会自动创建骨架。

### 1. 确定目标仓库

- 用户指定 → 只扫描指定仓库。
- 否则从 `project-profile.yaml -> repositories[]` 取 `type=backend` 且 `language` 与脚本支持语言（默认 Java：DAO/BO/Mapper）匹配的仓库；其它语言由脚本降级或退出。
- **禁止硬编码具体仓库名。**

### 2. 运行扫描（只读预览，不写入）

```bash
# 全部受支持后端仓库（脚本按 profile 过滤）
python3 <skills-root>/code-table-discover/scripts/discover_tables.py \
  --workspace . --top 100 --business-index <步骤0路径>

# 指定单个仓库（<repo_name> 取自 repositories[].name）
python3 <skills-root>/code-table-discover/scripts/discover_tables.py \
  --workspace . --repo <repo_name> --top 100 --business-index <步骤0路径>
```

脚本用索引已有含义覆盖推断含义（`enrich_hits`）。

### 3. 展示合并计划，等待确认

判定"已存在"：含义字段**以 `根据`/`推断` 开头** = 未入索引（按置信度决定是否新增）；**是具体业务描述（无"推断"前缀）** = 已被索引覆盖。读步骤 0 的索引文件，对照各仓库章节表名做最终确认。

按三类展示并等待用户确认：

- **新增**：中/高置信度且不在索引中（有 SQL 或 BO 元数据证据）
- **跳过**：低置信度（仅靠类名推断）及含义未知
- **已存在**：索引中已有，忽略

### 4. 用户确认后执行合并

```bash
python3 <skills-root>/code-table-discover/scripts/discover_tables.py \
  --workspace . --top 100 --write-context --business-index <步骤0路径>
```

脚本自动与索引比对（`load_business_index`），只写入不在索引中的表；索引文件不存在时自动创建骨架，缺某仓库章节时自动追加。

### 5. 判断是否更新 `context-index.yaml`

- 合并到 `.ai-sdd/context/data/` 下已有文件 → **无需更新**。
- 合并到其他路径且不在 `context-index.yaml` 中 → 追加 `on-demand` 条目。
