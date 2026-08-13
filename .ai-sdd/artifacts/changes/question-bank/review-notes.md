# Review Notes：question-bank

## 架构决策
- 后端采用 Spring Boot 4.0（Jakarta） + JPA + PostgreSQL 架构
- 题库模块独立分层：entity → repository → service → controller
- 标签使用 `String[]` 数组类型 + GIN 索引支持高效查询
- 前端使用 React + TypeScript + Framer Motion

## 已知限制
- 分页查询使用 JPA Specification + Pageable，大数据量场景需关注性能
- 标签合并使用 `@Transactional` 保证原子性，但在高并发下需关注锁机制
- 未实现标签批量操作（批量删除、批量重命名）

## 待办事项
- 单元测试（Phase T-A）：7 个测试套件待实现

## Refine 阶段（2026-08-13）
- 完成 by-specs 核对与代码模式校准
- 修复标签统计逻辑（`countByUserId` → `countByUserIdAndTagName`）
- 同步 contracts.md/design.md 接口 URL 描述（3 处）
- 验证：`gradle compileJava` BUILD SUCCESSFUL
- 详细报告：`openspec/changes/question-bank/eval-repair/repair-summary.md`