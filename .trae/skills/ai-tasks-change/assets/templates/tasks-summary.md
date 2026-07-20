# Tasks 最终摘要模板

进入 Phase 6.5 时按需读取本模板。Phase 结构与编号示例假设了 BSV/PSV/API 路由/前端四类层次，**实际 Phase 编号与归属层次按 `project-profile.yaml -> architecture.backend_layers[]` 与本次 change scope 派生**，不在 SKILL.md 中固化层次顺序。

```
## Tasks 已生成

**Change：** {change-name}
**文件：** {outputPath}
**Scope：** {scope}
**自检通过率：** Task Checklist N/M，质量锚点 N/18
**Design Trace 覆盖度：** N 个 required trace 全覆盖
**Design Drift：** HIGH 0 / MEDIUM 0 / LOW N
**迭代轮次：** {iteration-count}

### Tasks 结构
（按 project-profile.yaml 的后端分层顺序与本次 scope 实际涉及层次输出，示例顺序如下，可按 scope 裁剪）
- Phase 1：BSV-数据库层 — N 个任务              ← 按 scope
- Phase 2：BSV-实体层 — N 个任务                ← 按 scope
- Phase 3：BSV-数据访问层 — N 个任务            ← 按 scope
- Phase 4：BSV-业务服务层 — N 个任务            ← 按 scope
- Phase 5：BSV-对外接口层 — N 个任务            ← 按 scope
- Phase 6：PSV-业务服务层 — N 个任务            ← 按 scope
- Phase 7：PSV-对外接口层 — N 个任务            ← 按 scope
- Phase 8：API 路由 — N 条                       ← 按 scope
- Phase 9+：前端 — N 个任务                      ← 按 scope
- Phase 5.T-A / 7.T-A：单元测试                  ← 有接口变更时

### 下一步
推荐使用 `/ai-pre-code-review {change-name}` 做代码图谱校准。
校准通过后，使用 `/ai-apply-change {change-name}` 开始编码实现。
```
