# Source Manifest：question-bank

## Change 信息

| 字段 | 值 |
|------|-----|
| change_name | `question-bank` |
| apply_artifact_root | `.ai-sdd/artifacts/changes/question-bank/` |
| repo 映射 | `app/` → `app` (backend); `frontend/` → `frontend` (frontend-h5) |

## 源码文件评估清单

### app 仓库（Java/SpringBoot）

| 文件 | 状态 | 模块 | 说明 |
|------|------|------|------|
| `app/src/main/java/interview/guide/modules/questionbank/entity/QuestionBankEntity.java` | added | Entity | question_bank 表 JPA 实体 |
| `app/src/main/java/interview/guide/modules/questionbank/entity/QuestionBankTagEntity.java` | added | Entity | question_bank_tags 表 JPA 实体 |
| `app/src/main/java/interview/guide/modules/questionbank/repository/QuestionBankRepository.java` | added | Repository | 数据访问层 |
| `app/src/main/java/interview/guide/modules/questionbank/repository/QuestionBankTagRepository.java` | added | Repository | 数据访问层 |
| `app/src/main/java/interview/guide/modules/questionbank/model/CollectQuestionRequest.java` | added | DTO | 收藏请求体 |
| `app/src/main/java/interview/guide/modules/questionbank/model/QuestionBankDTO.java` | added | DTO | 收藏题目返回 DTO |
| `app/src/main/java/interview/guide/modules/questionbank/model/QuestionBankTagDTO.java` | added | DTO | 标签返回 DTO |
| `app/src/main/java/interview/guide/modules/questionbank/model/TagActionRequest.java` | added | DTO | 标签操作请求体 |
| `app/src/main/java/interview/guide/modules/questionbank/model/UpdateNoteRequest.java` | added | DTO | 笔记更新请求体 |
| `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankService.java` | added | Service | 收藏业务逻辑 |
| `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankTagService.java` | added | Service | 标签管理业务逻辑 |
| `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankNoteService.java` | added | Service | 笔记管理业务逻辑 |
| `app/src/main/java/interview/guide/modules/questionbank/QuestionBankController.java` | added | Controller | REST API 控制器 |
| `app/src/main/java/interview/guide/common/constant/CommonConstants.java` | modified | Common | 出题模式常量 |
| `app/src/main/java/interview/guide/modules/interview/model/CreateInterviewRequest.java` | modified | Model | 扩展出题模式字段 |
| `app/src/main/java/interview/guide/modules/interview/service/InterviewQuestionService.java` | modified | Service | 新增题库出题方法 |
| `app/src/main/java/interview/guide/modules/interview/service/InterviewSessionService.java` | modified | Service | 出题模式路由 |

### frontend 仓库（React/TypeScript）

| 文件 | 状态 | 模块 | 说明 |
|------|------|------|------|
| `frontend/src/api/questionBank.ts` | added | API | 题库 API 服务 |
| `frontend/src/components/CollectButton.tsx` | added | Component | 收藏按钮 |
| `frontend/src/components/NoteEditor.tsx` | added | Component | 笔记编辑器 |
| `frontend/src/components/QuestionDetailModal.tsx` | added | Component | 题目详情弹窗 |
| `frontend/src/components/TagManageModal.tsx` | added | Component | 标签管理弹窗 |
| `frontend/src/pages/QuestionBankPage.tsx` | added | Page | 题库主页面 |
| `frontend/src/types/questionBank.ts` | added | Types | 类型定义 |
| `frontend/src/App.tsx` | modified | Route | 题库路由 |
| `frontend/src/components/InterviewChatPanel.tsx` | modified | Component | 嵌入收藏按钮 |
| `frontend/src/components/InterviewDetailPanel.tsx` | modified | Component | 嵌入收藏按钮 |
| `frontend/src/components/Layout.tsx` | modified | Component | 导航栏 |
| `frontend/src/components/UnifiedInterviewModal.tsx` | modified | Component | 出题模式选择 |
| `frontend/src/constants/routes.ts` | modified | Route | 路由常量 |
| `frontend/src/hooks/useInterviewConfig.ts` | modified | Hook | 面试配置 hook |
| `frontend/src/pages/InterviewHistoryPage.tsx` | modified | Page | 题库入口按钮 |
| `frontend/src/pages/SettingsPage.tsx` | modified | Page | 面试默认值展示 |

### SQL 脚本

| 文件 | 说明 |
|------|------|
| `.ai-sdd/artifacts/changes/question-bank/sql/V1__create_question_bank.sql` | question_bank 表 DDL |
| `.ai-sdd/artifacts/changes/question-bank/sql/V2__create_question_bank_tags.sql` | question_bank_tags 表 DDL |
| `.ai-sdd/artifacts/changes/question-bank/sql/V3__seed_preset_tags.sql` | 预设标签种子数据 |

### 单元测试文件（已实现，位于真实测试树）

| 文件 | 状态 | 用例数 | 说明 |
|------|------|--------|------|
| `app/src/test/java/interview/guide/modules/questionbank/service/QuestionBankServiceTest.java` | implemented | 15 | 收藏核心逻辑 |
| `app/src/test/java/interview/guide/modules/questionbank/service/QuestionBankTagServiceTest.java` | implemented | 15 | 标签管理 |
| `app/src/test/java/interview/guide/modules/questionbank/service/QuestionBankNoteServiceTest.java` | implemented | 6 | 笔记管理 |
| `app/src/test/java/interview/guide/modules/questionbank/QuestionBankControllerTest.java` | implemented | 15 | REST 控制器委托 |
| `app/src/test/java/interview/guide/modules/interview/service/InterviewQuestionServiceNewMethodsTest.java` | implemented | 5 | 题库出题方法 |
| `app/src/test/java/interview/guide/modules/interview/service/InterviewSessionServiceCreateSessionRoutingTest.java` | implemented | 3 | 出题模式路由 |