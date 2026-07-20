# SDD Profile 运行时读取

当 AI SDD 技能需要在运行时根据项目配置做取舍时，使用本共享说明。

## 必读文件

所有 `ai-*-change` 技能（`ai-proposal-change`、`ai-design-change`、`ai-tasks-change`、`ai-apply-change`、`ai-refine-change`、`ai-verify-change`、`ai-archive-change` 等）启动时必须先读取 `project-profile.yaml`。

## 模式解析

从 `sdd.design-mode` 解析工作流模式：

| 原始值 | 有效模式 | 说明 |
|---|---|---|
| 缺少 `sdd` | `direct` | 默认 legacy 模式 |
| 缺少 `sdd.design-mode` | `direct` | 默认 legacy 模式 |
| `direct` | `direct` | 直接/legacy 流程 |
| `playbook` | `playbook` | playbook/v2 流程 |
| `legacy` | `direct` | 兼容别名；建议改为 `direct` |
| `v2` | `playbook` | 兼容别名；建议改为 `playbook` |
| 其他任意值 | `direct` | 非法值；继续执行并报告降级 |

启动时和最终摘要中都要说明实际生效的模式。

## 动态项目事实

不要在技能正文里硬编码项目特定值；从 profile 读取：

- `repositories[]`：repo 名称、路径、类型、GitNexus 索引；V2.1 起 backend 仓库直接含 `center_type` / `role`；`type=fullstack` 仓库含 `frontend_type`（h5 | pc）、`frontend_framework`（Vue | React | JSP+jQuery | Tapestry+jQuery | WADE）、`frontend_source_root`（前端源码根目录）和 `center_types[]`（列表，每项含 `type: BSV|PSV` + `role`；后端框架共享仓库级 `framework`）；`type=components` 仓库复用 `role` 描述组件库能力（无 center_type 等后端字段）。`framework` 枚举：后端 CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task，前端 Vue | React | JSP+jQuery | Tapestry+jQuery | WADE。
- `scopes[]`：scope 到 repository 的映射；若 profile 未显式声明，由 `repositories[].type` 派生**（backend / frontend-h5 / frontend-pc / components）。`fullstack` 仓库同时归入 backend scope，若有 `frontend_type` 还归入对应 frontend scope；`fullstack` 不是独立 scope 名。`components` 仓库归入独立 `components` scope。
- `paths.*`：artifacts、SQL、测试、runner、报告、E2E 路径。读取时若 profile 中 `paths` 节缺失或某字段为空，使用以下默认值（与 `scripts/render.py::DEFAULT_PATHS` 完全一致；脚本位于工作区根的 `scripts/render.py`）：

  | 字段 | 默认值 |
  |------|--------|
  | `ddl_directory` | `.ai-sdd/artifacts/changes/{change-name}/sql/` |
  | `db_config_location` | `.ai-sdd/artifacts/changes/{change-name}/db/` |
  | `e2e_directory` | `.ai-sdd/artifacts/changes/{change-name}/e2e/` |
  | `test_source_directory` | `.ai-sdd/artifacts/changes/{change-name}/test-sources/{repo}/` |
  | `test_cases_directory` | `.ai-sdd/artifacts/changes/{change-name}/test-cases/{repo}/` |
  | `test_data_directory` | `.ai-sdd/artifacts/changes/{change-name}/test-data/{repo}/` |
  | `test_runner_directory` | `.ai-sdd/artifacts/changes/{change-name}/runners/{repo}/` |
  | `test_report_directory` | `.ai-sdd/artifacts/changes/{change-name}/reports/{repo}/` |

  `{change-name}` 和 `{repo}` 为运行时占位符，执行时替换为当前 change 名称和仓库名。
- `architecture.backend_layers[]`：分层名称、别名、类型、职责。
- `tools.*`：GitNexus 用 `available` 判定；**API Registry 用 `endpoint` 非空判定**（V2.1 已废弃 `available` 字段）；自定义 MCP 是否可用。
- 前端信息（V2.1-007 起合入 repositories[]）：纯前端仓库的前端框架即 `repositories[].framework`，源码根目录默认 `{path}/src/`；fullstack 仓库前端框架读 `repositories[].frontend_framework`，源码根目录读 `repositories[].frontend_source_root`。顶层 `frontend:` 节已废弃。
- `context_overrides.*`：上下文路径覆盖配置。

如果 profile 与工作区文件冲突，优先采用当前工作区真实目录和 `AGENTS.md`，并在技能输出或 review notes 中记录冲突。

`scopes[]` 未在 profile 中显式声明时，按 `repositories[].type` 派生（与 `render.py` 规则一致）：
- `backend` → backend scope
- `frontend-h5` → frontend-h5 scope
- `frontend-pc` → frontend-pc scope
- `components` → components scope（独立 scope；构建期依赖，非 CSF/HTTP 远程调用）
- `fullstack` → backend scope + frontend-{frontend_type} scope（若有 frontend_type）
