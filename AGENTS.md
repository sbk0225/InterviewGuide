# 工作区 Agent 指令

本文件只保留启动入口、仓库映射和不可违反的硬规则。OpenSpec 阶段规则集中在 `openspec/config.yaml`；GitNexus 操作手册、上下文治理规则、模板和检查清单按 `context-index.yaml` 加载。

## 仓库与路径

| 目录 | 说明 | GitNexus repo |
| --- | --- | --- |
| `app/` | 后端服务后端（Java/HTTP/SpringBoot） | `app` |
| `frontend/` | 前端页面（React） | `frontend` |
| `.ai-sdd/context/` | SDD 上下文文档 | - |
| `.ai-sdd/raw/` | 原始需求文档 | - |
| `.ai-sdd/requirements/` | 需求特定资料 | - |
| `openspec/` | OpenSpec 制品 | - |

代码路径必须带仓库前缀，例如 `app/...`、`frontend/src/...`、`frontend/...`。各代码仓库独立 git 管理；共享上下文、OpenSpec 制品和 Agent 指令在工作区根目录统一管理。

## SDD 上下文加载

处理需求、设计、任务、编码或验证前，以 `.ai-sdd/context/context-index.yaml` 和目录 README 作为权威加载机制，按 `stage`、`scope`、`load_policy` 最小加载上下文：

- `always`：任务启动时读取。
- `stage-start`：进入匹配阶段时读取。
- `stage-end`：阶段产物完成后读取并自检。
- `on-demand`：当前问题、业务场景、技术层次、产物类型、候选探索、证据需求或仓库落点明确命中时读取。
- 目录型 `on-demand` 只先读 README/索引，再按 README、候选项或证据需求读取具体文件；禁止全量展开目录。
- `scope: all` 只表示适用于所有 scope，不表示始终加载。

aispec MCP 是补充检索能力，不替代上述加载机制。MCP 可用时：

- 用 `context://status` 检查索引是否 ready。
- `resolve_context` 是低频补充/诊断工具；仅在验证 MCP 索引，或已经按 context-index/README 加载后仍缺少任务级候选证据时少量调用，不作为阶段默认入口。
- 当 context-index/README 不能直接定位文件，或需要查具体业务词、接口号、类名、表名、字段、枚举、配置项、错误码、流程名时，用 `query_context` 检索证据片段；语义较模糊但需要上下文支撑，或需要用关键词校准证据时，也可以调用。
- `query_context` 结果只作为候选证据；需要引用或落入制品/代码决策前，必须用 `read_context_resource` 按返回的 `context://document/...` 或 `context://chunk/...` URI 有界读取正文。
- `query_context` 检索的是 context 文档，不替代 GitNexus 的代码符号、调用链、影响分析和真实源码检索。
- 不要求所有 context 都从 MCP 获取；阶段起点、目录下钻和 checklist 仍以 context-index/README 为准。

上下文可信度、冲突处理和证据顺序见 `.ai-sdd/context/sdd/上下文治理规则（context-governance）.md`。

## OpenSpec

本项目使用 OpenSpec 进行规格驱动开发：proposal → specs → design → tasks → apply → verify → archive。

- 配置入口：`openspec/config.yaml`
- 变更制品：`openspec/changes/{change-name}/`
- 当前 change 专属上下文：仅在处理同名 change 时加载 `.ai-sdd/context/changes/{change-name}/README.md`

OpenSpec 阶段任务必须遵循 `openspec/config.yaml`、对应阶段 checklist/template，以及 context-index 命中的上下文。

## GitNexus 硬规则

- 所有 GitNexus 工具调用必须指定正确 `repo` 参数。
- 大型仓库拆分并用 group 组织时，先用 `gitnexus_group_list({})` 判断；存在 group 则 `repo` 用 `@groupName` 或 `@groupName/memberPath`，否则用单仓索引名。
- 编辑任何函数、类、方法或共享符号前，必须运行 impact analysis 并报告影响范围。
- 完成变更后、提交前，必须运行 `gitnexus_detect_changes({repo: "..."})` 验证变更范围。
- impact 返回 HIGH 或 CRITICAL 风险时，必须警告用户并处理直接依赖者。
- 重命名必须使用 `gitnexus_rename`，禁止文本查找替换式重命名。

详细调试、重构、资源、示例和索引刷新规则见 `.ai-sdd/context/sdd/GitNexus使用规则（gitnexus-rules）.md`。

## Self-Check

完成代码或制品变更前确认：

1. 所有 GitNexus 调用都指定了正确 `repo`。
2. 修改现有符号前已运行 impact，且未忽略 HIGH/CRITICAL 风险。
3. 完成后已运行 detect_changes 验证范围。
4. SDD/OpenSpec 产物已按 `stage-end` checklist 自检。

<!-- gitnexus:start -->
# GitNexus — Code Intelligence

This project is indexed by GitNexus as **InterviewGuide** (4729 symbols, 10218 relationships, 300 execution flows). Use the GitNexus MCP tools to understand code, assess impact, and navigate safely.

> Index stale? Run `node .gitnexus/run.cjs analyze` from the project root — it auto-selects an available runner. No `.gitnexus/run.cjs` yet? `npx gitnexus analyze` (npm 11 crash → `npm i -g gitnexus`; #1939).

## Always Do

- **MUST run impact analysis before editing any symbol.** Before modifying a function, class, or method, run `impact({target: "symbolName", direction: "upstream"})` and report the blast radius (direct callers, affected processes, risk level) to the user.
- **MUST run `detect_changes()` before committing** to verify your changes only affect expected symbols and execution flows. For regression review, compare against the default branch: `detect_changes({scope: "compare", base_ref: "main"})`.
- **MUST warn the user** if impact analysis returns HIGH or CRITICAL risk before proceeding with edits.
- When exploring unfamiliar code, use `query({query: "concept"})` to find execution flows instead of grepping. It returns process-grouped results ranked by relevance.
- When you need full context on a specific symbol — callers, callees, which execution flows it participates in — use `context({name: "symbolName"})`.

## Never Do

- NEVER edit a function, class, or method without first running `impact` on it.
- NEVER ignore HIGH or CRITICAL risk warnings from impact analysis.
- NEVER rename symbols with find-and-replace — use `rename` which understands the call graph.
- NEVER commit changes without running `detect_changes()` to check affected scope.

## Resources

| Resource | Use for |
|----------|---------|
| `gitnexus://repo/InterviewGuide/context` | Codebase overview, check index freshness |
| `gitnexus://repo/InterviewGuide/clusters` | All functional areas |
| `gitnexus://repo/InterviewGuide/processes` | All execution flows |
| `gitnexus://repo/InterviewGuide/process/{name}` | Step-by-step execution trace |

## CLI

| Task | Read this skill file |
|------|---------------------|
| Understand architecture / "How does X work?" | `.claude/skills/gitnexus/gitnexus-exploring/SKILL.md` |
| Blast radius / "What breaks if I change X?" | `.claude/skills/gitnexus/gitnexus-impact-analysis/SKILL.md` |
| Trace bugs / "Why is X failing?" | `.claude/skills/gitnexus/gitnexus-debugging/SKILL.md` |
| Rename / extract / split / refactor | `.claude/skills/gitnexus/gitnexus-refactoring/SKILL.md` |
| Tools, resources, schema reference | `.claude/skills/gitnexus/gitnexus-guide/SKILL.md` |
| Index, status, clean, wiki CLI commands | `.claude/skills/gitnexus/gitnexus-cli/SKILL.md` |

<!-- gitnexus:end -->
