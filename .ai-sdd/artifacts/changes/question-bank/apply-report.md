# 编码执行报告：question-bank

## 范围
- 变更：question-bank（面试问题收藏与题库管理）
- 模式：direct
- artifact root：`.ai-sdd/artifacts/changes/question-bank`

## 任务结果
| 状态 | 数量 | 说明 |
|---|---:|---|
| completed | 21 | 后端 6 项 + 前端 10 项 + 重命名 2 项 + SQL 3 项 |
| skipped_by_user | 0 | - |
| blocked | 0 | - |

## 按层次的代码清单
| 层次 | 模块/仓库 | 状态 | 文件 | Review 重点 |
|---|---|---|---|---|
| DB/DDL | app | added | `.ai-sdd/artifacts/changes/question-bank/sql/V1__create_question_bank.sql` | 表结构、索引 |
| DB/DDL | app | added | `.ai-sdd/artifacts/changes/question-bank/sql/V2__create_question_bank_tags.sql` | 标签表、GIN 索引 |
| DB/DDL | app | added | `.ai-sdd/artifacts/changes/question-bank/sql/V3__seed_preset_tags.sql` | 预设标签数据 |
| Entity | app | added | `QuestionBankEntity.java` | 字段映射、JPA 注解 |
| Entity | app | added | `QuestionBankTagEntity.java` | 字段映射、JPA 注解 |
| Repository | app | added | `QuestionBankRepository.java` | JpaSpecificationExecutor |
| Repository | app | added | `QuestionBankTagRepository.java` | 自定义查询 |
| Service | app | added | `QuestionBankService.java` | 收藏、分页、笔记 |
| Service | app | added | `QuestionBankTagService.java` | 标签 CRUD、合并 |
| Service | app | added | `QuestionBankNoteService.java` | 笔记更新 |
| Controller | app | added | `QuestionBankController.java` | REST API 端点 |
| Model | app | added | `CollectQuestionRequest.java` | 收藏请求 DTO |
| Model | app | added | `QuestionBankDTO.java` | 题库 DTO |
| Model | app | added | `QuestionBankTagDTO.java` | 标签 DTO |
| Model | app | added | `TagActionRequest.java` | 标签合并 DTO |
| Model | app | added | `UpdateNoteRequest.java` | 笔记更新 DTO |
| Service | app | modified | `CommonConstants.java` | 出题模式常量 |
| Model | app | modified | `CreateInterviewRequest.java` | 出题模式、混合比例 |
| Service | app | modified | `InterviewQuestionService.java` | 题库出题逻辑 |
| Service | app | modified | `InterviewSessionService.java` | 出题模式分发 |
| Frontend-API | frontend | added | `questionBank.ts` | 题库 API 服务 |
| Frontend-Component | frontend | added | `CollectButton.tsx` | 收藏按钮组件 |
| Frontend-Component | frontend | added | `NoteEditor.tsx` | 笔记编辑器组件 |
| Frontend-Component | frontend | added | `QuestionDetailModal.tsx` | 题目详情弹窗 |
| Frontend-Component | frontend | added | `TagManageModal.tsx` | 标签管理弹窗 |
| Frontend-Page | frontend | added | `QuestionBankPage.tsx` | 题库主页面 |
| Frontend-Types | frontend | added | `questionBank.ts` | 类型定义 |
| Frontend-Component | frontend | modified | `InterviewChatPanel.tsx` | 嵌入收藏按钮 |
| Frontend-Component | frontend | modified | `InterviewDetailPanel.tsx` | 嵌入收藏按钮 |
| Frontend-Component | frontend | modified | `Layout.tsx` | 题库导航项 |
| Frontend-Component | frontend | modified | `UnifiedInterviewModal.tsx` | 出题模式选择 |
| Frontend-Page | frontend | modified | `InterviewHistoryPage.tsx` | 题库入口按钮 |
| Frontend-Page | frontend | modified | `SettingsPage.tsx` | 面试默认值展示 |
| Frontend-Route | frontend | modified | `App.tsx` | 题库路由 |
| Frontend-Route | frontend | modified | `routes.ts` | 路由常量 |

## 代码 Review 入口
- 主业务入口：`QuestionBankService.java` — 收藏/分页/笔记
- 接口入口：`QuestionBankController.java` — REST API 端点
- 页面入口：`QuestionBankPage.tsx` — 题库主页面
- 后台入口：`QuestionBankTagService.java` — 标签管理

## Review 与修复门禁结果
| 门禁 | 初检 | 修复动作 | 复检 | 证据 |
|---|---|---|---|---|
| serviceCode/API 契约逐字段核实 | pass | n/a | pass | `contracts.md` 字段对齐 |
| 项目模式业务方接入骨架 | pass | n/a | pass | 遵循 Controller-Service-Repository 分层 |
| OUTBOUND 外部协议契约 diff | not-applicable | n/a | not-applicable | 无外部协议依赖 |
| INBOUND 入站协议契约 diff | not-applicable | n/a | not-applicable | 无入站协议依赖 |
| apply-checklist 汇总复检 | pass | n/a | pass | 前端编译通过 |

## 需要人工配置
| 类型 | 动作 | 验证方式 | 状态 |
|---|---|---|---|
| 数据库迁移 | 执行 V1/V2/V3 SQL 脚本 | 检查表结构 | pending |
| 无 | - | - | - |

## 验证结果
| 命令/检查项 | 结果 | 备注 |
|---|---|---|
| `npx tsc --noEmit` (frontend) | pass | 0 errors |
| `gradle compileJava` (app) | pass | 后端编译通过 |