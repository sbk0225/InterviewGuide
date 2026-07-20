# SDD 上下文加载

当 AI SDD 技能需要加载 `.ai-sdd/context` 时，使用本共享说明。

## 加载算法

1. 以 `.ai-sdd/context/context-index.yaml` 和目录 README 作为权威加载机制。
2. 按当前 `stage` 和推断出的 `scope` 过滤条目。
3. 加载 `load_policy: always` 和匹配的 `stage-start`。
4. 只有当前制品、任务组、证据需求或实现问题命中 triggers 时，才加载 `on-demand`。
5. 对目录型条目，先只读 `README.md` 或索引，再按候选、trigger 或证据需求读取具体文件。
6. `scope: all` 表示适用于所有 scope，不表示总是加载。
7. aispec MCP 是补充检索能力，不替代 context-index/README；MCP 可用时，先读 `context://status` 确认索引 ready。
8. `resolve_context` 是低频补充/诊断工具；仅在验证 MCP 索引，或已经按 context-index/README 加载后仍缺少任务级候选证据时少量调用，不作为阶段默认入口。
9. 当 context-index/README 不能直接定位文件，需要查具体业务词、接口号、类名、表名、字段、枚举、配置项、错误码、流程名，或语义较模糊但需要上下文支撑/关键词校准证据时，调用 `query_context` 检索候选证据。
10. `query_context` 结果只作为候选证据；引用或写入制品/代码决策前，必须调用 `read_context_resource` 读取返回的 `context://document/...`、`context://directory/...`、`context://chunk/...` URI，并设置合理 `max_chars`；禁止全量展开目录或长文档。`query_context` 检索的是 context 文档，不替代 GitNexus 的代码符号、调用链、影响分析和真实源码检索。
11. 阶段结束时读取匹配 checklist，并确认没有新增内容触发尚未加载的 on-demand 上下文。

## Change 专属上下文

如果 `.ai-sdd/context/changes/{change-name}/README.md` 存在，先读取该 README，再只加载与当前阶段和问题相关的文件。
