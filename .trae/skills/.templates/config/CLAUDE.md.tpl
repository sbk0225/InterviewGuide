# {{PROJECT_DISPLAY_NAME}} — AI 助手简要指引（CLAUDE.md）

## 工作区仓库

| 目录 | 说明 |
|------|------|
{{REPOS_TABLE_CLAUDE}}| `.ai-sdd/context/` | SDD 上下文文档 |
| `openspec/` | OpenSpec 制品 |

## SDD 上下文加载

处理 SDD / OpenSpec / 需求分析 / 设计 / 编码任务时，以 `.ai-sdd/context/context-index.yaml` 和目录 README 作为权威加载机制，先读取 `load_policy: always`，再按当前阶段、scope 和 `load_policy` 最小加载上下文。

- `stage-start`：进入匹配阶段时读取。
- `stage-end`：阶段产物完成后读取并自检。
- `on-demand`：当前问题、业务场景、技术层次、产物类型、候选探索、证据需求或仓库落点明确命中时才读取。
- 目录型 `on-demand` 上下文触发后只先读取 README/索引文件，再按 README、候选项或证据需求读取具体文件；不得全量展开目录。
- `scope: all` 仅表示适用于所有 scope，不表示始终加载。
- 目录型上下文先读 README.md，再按 README 和当前问题读取具体文件。

aispec MCP 是补充检索能力，不替代 context-index/README。MCP 可用时，用 `context://status` 检查索引状态。`resolve_context` 是低频补充/诊断工具，仅在验证 MCP 索引，或已经按 context-index/README 加载后仍缺少任务级候选证据时少量调用。当 context-index/README 不能直接定位文件，需要查具体业务词、接口号、类名、表名、字段、枚举、配置项、错误码、流程名，或语义较模糊但需要上下文支撑/关键词校准证据时，用 `query_context` 检索候选证据；引用或决策前，用 `read_context_resource` 对返回的 URI 做有界正文读取。`query_context` 检索的是 context 文档，不替代 GitNexus 的代码符号、调用链、影响分析和真实源码检索。

## GitNexus — 核心规则

**MUST** 所有 GitNexus 工具调用必须指定 `repo` 参数：

{{GITNEXUS_MAPPING}}
## 常用指令

```bash
# 查找概念
gitnexus_query({query: "业务关键词", repo: "<repo>"})

# 查看符号
gitnexus_context({name: "ClassName", repo: "<repo>"})

# 编辑前评估影响
gitnexus_impact({target: "symbolName", direction: "upstream", repo: "<repo>"})

# 提交前验证范围
gitnexus_detect_changes({repo: "<repo>"})
```

## Never Do

- NEVER 省略 `repo` 参数
- NEVER 不运行 `gitnexus_impact` 就编辑函数、类或方法
- NEVER 忽略 HIGH 或 CRITICAL 风险警告
