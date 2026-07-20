# Design 最终摘要模板

进入 Phase 6.4 时按需读取本模板。按当前 scope 与 design 实际段落数动态裁剪 `N` 与"按 scope"标注的行。

```
## Design 已生成

**Change：** {change-name}
**文件：** {outputPath}
**Scope：** {scope}
**自检通过率：** Design Checklist N/M，质量锚点 N/{TOTAL}
**代码验证：** N 个接口已验证
**迭代轮次：** {iteration-count}

### Design 结构
- Context（背景 + 当前状态 + 约束）
- Goals / Non-Goals
- Decisions（N 个决策）
- 详细设计 — 后端（实体层 N 个 / 数据访问层 N 个 / 业务服务层 N 个 / 对外接口层 N 个）  ← 按 scope
- 详细设计 — API 网关路由（N 条）                       ← 按 scope
- OUTBOUND/INBOUND 外部协议字段映射（涉及外部协议时）   ← 条件
- 详细设计 — 前端（N 个页面/组件）                      ← 按 scope
- 前后端接口契约（N 个接口）                            ← 后端 + 任一前端 scope
- 数据流图（N 张 mermaid sequenceDiagram）              ← 推荐
- 异常处理（N 个场景）                                  ← 推荐
- Risks / Trade-offs（N 个）
- 可复用接口清单（N 个）
- 已澄清项（N 项）/ 待确认项（N 项）

### 下一步
推荐使用 `/ai-tasks-change {change-name}` 生成 tasks。
```
