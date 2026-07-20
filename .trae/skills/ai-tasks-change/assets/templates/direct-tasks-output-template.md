# Direct Tasks 输出模板

本模板供 `ai-tasks-change` 在 `sdd.design-mode=direct` 时按需读取。Phase 名称、repo、center、分层和路径必须从 `project-profile.yaml` 与 `design.md` 动态解析；不得硬编码项目仓库名。

## 开发任务 — {change 标题}

> 依据 `design.md` 生成；按 scope 动态裁剪，仅保留当前变更需要的 Phase。每个任务必须包含明确交付物、验收标准和 Trace/来源引用。

### Phase 1：数据库层
- [ ] DDL/DML/验证任务：表、字段、索引、初始化数据

### Phase 2：实体层
- [ ] 实体/BO/IValue/DTO 字段与访问方法

### Phase 3：数据访问层
- [ ] DAO/Repository/Mapper/Engine 查询方法、参数对象、复用验证

### Phase 4：业务服务层
- [ ] 方法签名、业务编排、事务控制、复用已有能力标注

### Phase 4-Task：后台进程组件层（仅异步）
- [ ] 后台业务组件、幂等检查、状态回写、失败处理、独立事务边界
- [ ] 配置任务：后台调度组件配置（人类配置）

### Phase 5：后端对外接口层
- [ ] 接口方法、参数映射、返回结构、委托目标
- [ ] 配置任务：服务/API 网关配置（人类配置）

### Phase 6：页面服务/BFF 业务层
- [ ] 页面聚合、后端服务调用、返回封装

### Phase 7：页面服务/BFF 对外接口层
- [ ] 接口方法、参数映射、返回结构、页面网关配置提醒

### Phase 8：API 路由（仅后端出站或前端入站时）
- [ ] 网关路由配置项（HTTP Path + Method + 接口方法映射）
- [ ] 配置任务：路由注册（人类配置）

### Phase 9+：前端
- [ ] 路由、页面/组件、API 调用层、SDK 调用、交互与异常表现

### Phase T-A：测试与验证
- [ ] Mock 单元测试、人工验证清单、runner、报告

## Scope 裁剪

- backend：保留后端分层、配置、人类联调、测试任务；裁剪纯前端任务。
- frontend：保留路由、API 调用、页面/组件、前端验证；裁剪后端内部实现任务。
- 多 scope：保留接口契约、前后端联调、E2E 用例清单规范。

## 任务项格式

> 与 `tasks-trace-and-output.md` 任务项格式保持一致；此处为模板骨架，trace-and-output 提供 Trace 矩阵与完整字段规则。

```markdown
- [ ] {编号} {任务标题}
  - Trace: {D-* 或 design 章节}
  - Design 来源：{design.md section/detail}
  - 操作：add / modify / reuse-verify / config / test / deferred
  - 文件：{`<repo>/.../<ClassName>.java`}
  - 编排：
    1. ...
    2. ...
  - 验收：
    - ...
```
