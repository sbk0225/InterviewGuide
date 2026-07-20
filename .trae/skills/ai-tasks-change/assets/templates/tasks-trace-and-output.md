# 任务追踪与输出模板（Tasks）

仅在生成或检查 tasks 时按需读取本文件。

## 设计追踪矩阵（Design Trace Matrix）

生成 `tasks.md` 之前，必须先建立该矩阵。

| trace_id | design 来源 | 类型 | 动作 | 层次/Phase | 仓库/中心 | 目标 | 所需任务 | 验收关键点 |
|---|---|---|---|---|---|---|---|---|
| D-BSV-001 | design.md section/detail | service-method | add/modify/reuse-verify/config/test/none/deferred | Phase 4 | `<repo_or_center>` | `XxxSVImpl.method(...)` | implement/verify/config/test | signature, orchestration, transaction, reused capabilities |

Trace ID 前缀：

- `D-DB-*`, `D-ENTITY-*`, `D-DAO-*`, `D-BSV-*`, `D-TASK-*`, `D-CSF-*`, `D-PSV-*`, `D-ROUTE-*`, `D-FE-*`, `D-EXT-*`, `D-TEST-*`, `D-CONFIG-*`, `D-DECISION-*`.

规则：

- `action` 只能取 `add`、`modify`、`reuse-verify`、`config`、`test`、`none`、`deferred`。
- `required_task = none` 只用于明确不需要编码的设计说明。
- `deferred` 或未解决设计项只能生成确认/阻塞/条件任务，不能生成确定性实现任务。

## 任务项格式（Task Item Format）

```markdown
- [ ] 4.1 实现 XxxSVImpl.method(...)
  - Trace: D-BSV-001, D-DAO-002
  - Design 来源：design.md section/detail
  - 操作：add/modify/verify/config/test
  - 文件：`<repo>/.../XxxSVImpl.java`
  - 编排：
    1. ...
    2. ...
  - 验收：
    - ...
```

规则：

- 每个任务必须包含 `Trace:`。
- 测试任务必须引用被测方法/接口对应的 trace，也可以额外引用 `D-TEST-*`。
- runner、报告等派生工程任务必须使用 `D-TEST-*` 或 `D-CONFIG-*`，并说明是派生任务，不是新增业务行为。
- `action=none` 的 trace 不得生成实现任务。

## 设计偏差报告（Design Drift Report）

```markdown
| 严重级别 | trace_id/任务 | 偏差类型 | design 内容 | tasks 内容 | 修复方式 |
|---|---|---|---|---|---|
| HIGH | D-BSV-001 | missing-task | ... | ... | 补充任务 4.1 |
```

严重级别：

- `HIGH`：业务任务没有 trace、必需实现 trace 缺任务、未解决项被当作最终行为实现、仓库/中心错误、同步/异步模式错误。
- `MEDIUM`：方法签名、字段、路由、Phase 或人工配置边界不一致。
- `LOW`：来源引用不精确，或验收条件缺少 design 章节引用。

存在 HIGH 或 MEDIUM 偏差时，不得向用户展示最终 tasks。
