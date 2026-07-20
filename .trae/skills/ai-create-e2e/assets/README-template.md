# E2E 资产索引：{change-name}

## 1. 基本信息

| 项目 | 内容 |
|---|---|
| Change | `{change-name}` |
| 生成日期 | `{yyyy-mm-dd}` |
| 生成依据 | `proposal.md` / `specs/` / `{optional-design-or-context}` |
| 涉及前端仓库 | `{<repository.name for type=frontend-*，运行时按 project-profile.yaml 与本次涉及 scope 解析；不确定填"待确认">}` |
| 涉及后端中心 | `{<repositories[*].name（type=backend 含 center_type，或 type=fullstack 含 center_types[]）；不确定填"待确认">}` |
| 自动化脚本 | `{未生成 / 已生成草稿 / 待确认}` |

## 2. 产物列表

| 文件 | 用途 | 状态 |
|---|---|---|
| `e2e-cases.md` | E2E 用例矩阵 | `{已生成/待补充}` |
| `interface-chain.md` | 页面到后端中心的接口链路 | `{已生成/待补充}` |
| `test-data.md` | 脱敏测试数据、前置条件、Mock 数据 | `{已生成/待补充}` |
| `manual-validation.md` | 手工验证步骤与证据要求 | `{已生成/待补充}` |
| `coverage-trace.md` | proposal/specs 到用例的覆盖追溯 | `{已生成/待补充}` |
| `automation-plan.md` | 自动化可行性与脚本草稿计划 | `{未生成/已生成/不适用}` |

## 3. 推荐执行顺序

1. 准备 `test-data.md` 中的数据集。
2. 按 `e2e-cases.md` 的冒烟候选执行最小主流程。
3. 执行主流程、异常流、边界流。
4. 参考 `interface-chain.md` 核对接口调用和后端状态变化。
5. 在 `manual-validation.md` 记录人工验证证据与未覆盖风险。

## 4. 待确认项

| 编号 | 问题 | 影响 | 建议确认人/来源 | 状态 |
|---|---|---|---|---|
| Q-001 | `{待确认问题}` | `{影响范围}` | `{业务/开发/测试}` | `{待确认}` |

## 5. 风险与限制

- `{无法自动化或暂未覆盖的风险}`
- `{外部系统、权限、测试数据或环境限制}`
