# Profile 派生 Context 占位符处理

本规则用于处理 `.ai-sdd/context/` 骨架中依赖 `project-profile.yaml` 的少量动态内容。

## 触发标记

优先处理以下格式的占位符：

```text
{{to-be-ai-rendered:...}}
```

不要处理普通的 `待补充`、`TODO` 或业务/架构知识空位。那些内容应由 `context-update`、专项调研或人工维护补充。

为兼容旧版已初始化工作区，也处理以下 legacy profile 占位符：

- `（待 ai-sdd-init 根据 project-profile.yaml → repositories[] 填充）`
- `（待 ai-sdd-init 根据 project-profile 填充）`

legacy 占位符只允许在 `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 和 `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md` 中按本规则替换。

## 执行时机

- `ai-sdd-init`：`aispec render --all` 完成后、最终检查前执行。
- `ai-sdd-update`：context 自动化更新完成后、最终检查前执行。

## 处理步骤

1. 读取 `project-profile.yaml`，以 `repositories[]`、`tools.gitnexus`、`tools.mcp_clients` 等当前 profile 内容为事实来源。
2. 可先读取已渲染的 `AGENTS.md` 仓库表，复用其中仓库说明，避免与确定性 config 渲染产生表述漂移；但最终仍以 `project-profile.yaml` 校验仓库路径和 repo 参数。
3. 扫描占位符：

   ```bash
   grep -rnF "{{to-be-ai-rendered:" .ai-sdd/context || true
   grep -rnF "待 ai-sdd-init 根据 project-profile" .ai-sdd/context || true
   ```

4. 对每个占位符，只替换占位符所在行或所在单元格，不重写整份 context 文件。
5. 替换后再次扫描，确认无残留：

   ```bash
   grep -rnF "{{to-be-ai-rendered:" .ai-sdd/context || true
   grep -rnF "待 ai-sdd-init 根据 project-profile" .ai-sdd/context || true
   ```

6. 若无法从 profile 或 AGENTS.md 稳定推导内容，停止并向用户说明，不要臆造。

## 已支持的占位符语义

### workspace-repository-table-rows

用于 `.ai-sdd/context/sdd/工作区布局（workspace-layout）.md` 的仓库目录表。

标记示例：

```text
{{to-be-ai-rendered:source=project-profile.yaml#repositories; output=workspace-repository-table-rows; columns=仓库目录|说明|GitNexus repo}}
```

替换为多行 Markdown 表格行：

```markdown
| `repo-path/` | 仓库说明 | `gitnexus_index-or-name` |
```

规则：

- `repo-path` 使用 `repositories[].path`，末尾补 `/`。
- `gitnexus_index-or-name` 优先 `repositories[].gitnexus_index`，缺失时使用 `repositories[].name`。
- 仓库说明优先复用 `AGENTS.md` 中同一路径的说明；没有时按 profile 的 `display_name`、`type`、`language`、`framework`、`role` 简要生成。

### path-examples

用于路径约定表的代码路径示例。

标记示例：

```text
{{to-be-ai-rendered:source=project-profile.yaml#repositories; output=path-examples}}
```

替换为 2-3 个带仓库前缀的示例，例如：

```markdown
`crm/...`、`crm_h5_html/src/...`、`omframe.src/...`
```

规则：

- 至少包含第一个仓库路径。
- 若有前端仓库，优先加入一个 `frontend-path/src/...` 示例。
- 多仓库时可加入最后一个仓库路径。

### gitnexus-repo-table-rows

用于 `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md` 的 repo 参数表。

标记示例：

```text
{{to-be-ai-rendered:source=project-profile.yaml#repositories; output=gitnexus-repo-table-rows; columns=仓库|repo参数值|说明}}
```

替换为多行 Markdown 表格行：

```markdown
| `repo-path/` | `gitnexus_index-or-name` | 仓库说明 |
```

规则同 `workspace-repository-table-rows`。

## 保护边界

- 不修改 `project-profile.yaml`。
- 不修改 `AGENTS.md` / `CLAUDE.md` / `openspec/config.yaml` 等确定性渲染产物。
- 不处理 `.ai-sdd/context/` 中没有 `{{to-be-ai-rendered:` 标记或 legacy profile 占位符的内容。
- 不把业务知识、接口目录、数据模型中的 `待补充` 当成 profile 派生内容。
