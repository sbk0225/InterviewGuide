# Repair Plan：question-bank

## 修复判定

| Finding | 修复方式 | 原因 |
|---------|---------|------|
| F001：标签统计逻辑错误 | `fix_now` | 证据链明确，修复范围局部（Repository + Service 各 1 处），不影响其他模块 |
| F002：合并标签接口 URL 不一致 | `fix_now` | 仅 contracts.md 文档更新，无代码变更 |
| F003：按会话查询接口 URL 不一致 | `fix_now` | 仅 contracts.md 文档更新，无代码变更 |
| F004：移除题目标签接口 URL 不一致 | `fix_now` | 仅 contracts.md 文档更新，无代码变更 |
| F005：测试为骨架代码 | `semi_auto` | 填充测试逻辑需要逐个方法实现，先修复可自动化的部分 |

---

## Repair Candidates

### RC-001：修复标签统计逻辑

| 字段 | 值 |
|------|-----|
| 关联 Finding | F001 |
| 修复类型 | 代码修复 |
| 涉及文件 | `QuestionBankRepository.java`, `QuestionBankTagService.java` |
| 修复动作 | 1. 在 `QuestionBankRepository` 新增 `countByUserIdAndTagName` 原生查询方法<br>2. 在 `QuestionBankTagService.toDTOWithCount()` 中将 `countByUserId` 替换为 `countByUserIdAndTagName` |
| 影响范围 | 局部，仅影响标签列表的 `questionCount` 字段展示值 |
| 验证方式 | 重新编译；检查标签列表接口返回的 `questionCount` 值是否正确 |

### RC-002：同步 contracts.md 接口 URL 描述

| 字段 | 值 |
|------|-----|
| 关联 Finding | F002, F003, F004 |
| 修复类型 | 文档修复 |
| 涉及文件 | `contracts.md` |
| 修复动作 | 将 contracts.md 中 3 处接口 URL 更新为实际实现值 |
| 影响范围 | 仅文档，无代码变更 |
| 验证方式 | 视觉检查文档一致性 |

### RC-003：填充测试逻辑（semi_auto）

| 字段 | 值 |
|------|-----|
| 关联 Finding | F005 |
| 修复类型 | 代码修复 |
| 涉及文件 | 6 个测试文件 |
| 修复动作 | 填充 `// TODO: implement` 占位符为具体 Mock 测试逻辑 |
| 影响范围 | 测试文件，不影响生产代码 |
| 验证方式 | 运行 `gradle test` 验证测试通过 |