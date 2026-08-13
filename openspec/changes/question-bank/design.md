# 系统设计：面试问题收藏与题库管理

> 状态：正式设计。基于 proposal 与 specs 细化，是 tasks/apply 的唯一设计参考源。
> 设计模式：direct（`project-profile.yaml -> sdd.design-mode: direct`）

---

## 1. Context

### 背景

- 当前 AI 面试平台支持文字面试、语音面试、简历解析、知识库 RAG 等核心能力，面试流程为"创建会话 → AI 出题 → 逐题作答 → AI 评估 → 生成报告"，题目完全由 LLM 动态生成，无持久化存储和复用机制。
- 用户（面试者）在面试过程中会产生有价值的题目与回答，当前无法保存和回顾；面试报告仅包含本次面试的评估结果，无法跨会话管理题目。
- 文字面试模块已完成核心链路（`InterviewQuestionService.generateQuestionsBySkill()` L45-552），支持按 skill/difficulty/resume 生成题目，具备成熟的结构化输出能力（`QuestionListDTO` DTO 转换）。

### 当前状态

1. **无题库概念**：所有题目由 LLM 实时生成，面试结束后题目与回答仅在 Redis 缓存和数据库（interview_session 表 JSONB 字段）中存留，无独立题库表。
2. **无收藏机制**：前端题目展示区无收藏按钮，报告页无收藏入口，用户无法标记感兴趣题目。
3. **无标签体系**：无自定义标签能力，无法对题目进行分类管理。
4. **出题模式单一**：仅支持纯 LLM 出题（`generateQuestionsBySkill()`），无"从题库出题"或"混合出题"选项。
5. **面试配置弹窗**（`UnifiedInterviewModal.tsx`）仅支持 skill/difficulty/resume/知识库选择，无出题模式选项。
6. **会话级联删除**：源面试会话删除时，关联的收藏题目会级联删除（`question_bank.session_id` 外键 `ON DELETE CASCADE`）。

### 约束与来源

| 约束 | 来源 |
|------|------|
| 收藏题目需保留来源追溯（`session_id`），可跳转至原始面试记录 | context change README 设计约束 |
| 接口幂等：同一 session_id + question 重复收藏更新原条目 | context change README 设计约束 |
| 标签数量上限：单题 ≤ 10 个，前后端双校验 | context change README 设计约束 |
| 笔记内容面试不可见，仅用户本人可在题库页查看 | context change README 设计约束 |
| 收藏保留 AI 评分，支持按评分区间筛选 | context change README 设计约束 |
| 出题模式在 `InterviewQuestionService` 新增独立方法，不从 `generateQuestionsBySkill()` 内部分支 | context change README 设计约束 |
| 题库出题按收藏时间倒序（近期优先）抽取 | context change README 设计约束 |
| 题库列表分页，默认每页 20 条 | context change README 设计约束 |
| `user_id` 从登录用户上下文获取，接口不显式传参 | context change README 设计约束 |
| 笔记存储：前端 Markdown 渲染，后端存原文 TEXT，后端校验 ≤10000 字符 | context change README 设计约束 |
| 混合出题：题库题数 = 总数 × 占比向下取整，不足由 LLM 补齐，两者均 0 则降级纯 LLM | context change README 设计约束 |
| 本项目为单体架构，后端无独立 BFF/PSV，Controller 直接承接前端请求 | 架构概述 |

---

## 2. Goals / Non-Goals

### Goals

1. **题目收藏**：用户在文字面试过程中、面试报告页、面试历史详情页可收藏题目到个人题库，收藏保留题目原文、AI 评分、评估反馈、分类/标签等元信息，支持来源追溯。
2. **个人题库管理**：提供"我的题库"页面，以分页列表展示收藏题目，支持按分类、标签、评分区间多维度搜索筛选，支持取消收藏。
3. **标签管理**：支持预设标签（待复习/已掌握/重点/易错）和用户自定义标签，单题标签上限 10 个，标签管理操作（创建/重命名/合并/删除）后已收藏题目上的标签信息同步更新。
4. **题目笔记**：用户可为收藏题目添加 Markdown 格式笔记，笔记仅在题库页可见，后端校验 ≤10000 字符。
5. **从题库出题模式**：面试配置弹窗支持选择"纯 LLM 出题""从题库出题""混合出题"三种模式，混合出题支持 25%/50%/75% 三档比例。
6. **级联删除**：源面试会话删除时，对应收藏题目自动级联删除。

### Non-Goals

- 不实现题目分享、公开题库等功能
- 不实现题库批量导入/导出
- 不实现语音面试过程中的收藏（语音面试同源，但收藏入口仅在文字面试报告页/历史详情页）
- 不实现题库推荐算法或智能排序
- 不实现标签颜色自定义（标签仅存储名称文本）

---

## 3. Decisions

### D1：题库数据独立存储于 `question_bank` 表，不走 JSONB 扩展

| 维度 | 说明 |
|------|------|
| **决策** | 新增独立 `question_bank` 表存储收藏题目，不复用 `interview_session` 的 JSONB 字段 |
| **理由** | 题库数据生命周期独立于面试会话（收藏题目在会话删除后仍可保留）；按标签、评分、分类筛选需要结构化查询，JSONB 在大数据量下筛选性能差；外键级联删除可精确控制源会话删除时的清理行为 |
| **替代方案** | 复用 `interview_session.questions` JSONB 字段加标志位 → 拒绝：JSONB 无法高效支持多维度筛选，且题库数据与面试会话耦合过紧 |
| **证据** | 当前 `interview_session` 已有 JSONB questions 字段存储面试题目，但仅用于会话内展示，无独立索引 |
| **影响范围** | 新增 `question_bank` 表 + `question_bank_tags` 表，新增独立 DAO 层 |
| **实现义务** | 新增 `QuestionBankRepository`、`QuestionBankTagRepository`，对应 DDL 脚本 |

### D2：出题模式在 `InterviewQuestionService` 新增独立方法，不修改 `generateQuestionsBySkill()` 内部逻辑

| 维度 | 说明 |
|------|------|
| **决策** | 新增 `generateQuestionsFromBank()` 和 `generateHybridQuestions()` 独立方法，`createSession()` 根据 mode 参数路由 |
| **理由** | `generateQuestionsBySkill()` 已包含完整的 LLM 调优流程（prompt 构建、batch 并发、fallback），从内部分支会引入大量 if/else 降低可维护性；独立方法职责清晰，便于测试 |
| **替代方案** | 在 `generateQuestionsBySkill()` 内增加 mode 分支 → 拒绝：方法已 10+ 参数，再增加出题模式分支将导致方法复杂度失控 |
| **证据** | `generateQuestionsBySkill()` 方法签名（L92-103）已含 9 个参数，内部逻辑 200+ 行涵盖 prompt 构建、并发执行、fallback |
| **影响范围** | `InterviewQuestionService` 新增 2 个方法；`InterviewSessionService.createSession()` 修改 |
| **实现义务** | 新增 `generateQuestionsFromBank()` + `generateHybridQuestions()`，修改 `createSession()` 路由逻辑 |

### D3：标签存储使用 JSONB 字段嵌入 `question_bank` 表，不建关联表

| 维度 | 说明 |
|------|------|
| **决策** | `question_bank` 表使用 `tags TEXT[]` 数组字段存储标签名列表，`question_bank_tags` 表存储标签元信息（名称、预设标志、用户 ID） |
| **理由** | 单题标签上限 10 个，数组查询（`ANY()`/`@>`）性能足够；标签名直接存储无需 JOIN，减少查询复杂度；标签重命名/合并时通过 `UPDATE question_bank SET tags = array_replace(tags, ...)` 批量更新 |
| **替代方案** | 多对多关联表 `question_bank_tag_mapping` + `tag` 表 → 拒绝：标签数量少且单题上限小，关联表引入额外 JOIN 和事务复杂度，收益低 |
| **证据** | PostgreSQL 对数组类型有原生 GIN 索引支持，`array_replace()` 函数可高效批量更新 |
| **影响范围** | `question_bank` 表 `tags` 字段 + `question_bank_tags` 元信息表；标签管理接口需实现批量更新逻辑 |
| **实现义务** | 标签创建/重命名/合并/删除时，同步更新 `question_bank.tags` 数组中对应值 |

### D4：收藏去重通过 `session_id + question` 唯一约束实现幂等

| 维度 | 说明 |
|------|------|
| **决策** | `question_bank` 表建立 `(user_id, session_id, question_md5)` 唯一约束，重复收藏执行 `ON CONFLICT UPDATE` |
| **理由** | 题目文本可能较长，使用 `question_md5`（MD5 哈希）作为唯一键兼顾性能和准确性；`ON CONFLICT` 语句天然支持幂等插入 |
| **替代方案** | 应用层先查后插 → 拒绝：存在并发竞态条件；使用 `(user_id, session_id, question_index)` → 拒绝：不同会话可能相同索引，且收藏后题目索引无意义 |
| **证据** | PostgreSQL 的 `INSERT ... ON CONFLICT DO UPDATE` 语句是标准幂等模式 |
| **影响范围** | `question_bank` 表定义 + `QuestionBankRepository.save()` 方法 |
| **实现义务** | 插入时携带 `question_md5`，`ON CONFLICT` 子句更新 `tags`、`note`、`updated_at` |

---

## 4. 后端中心归属决策

| 数据域 | 目标表 | 实施中心 | 判断依据 |
|--------|--------|---------|----------|
| 收藏题目 | `question_bank` | `app`（interview 模块） | 题库数据与面试会话强关联，`session_id` 外键引用 `interview_session`；`app` 是面试模块主责中心 |
| 标签元信息 | `question_bank_tags` | `app`（interview 模块） | 标签与收藏题目绑定，同属题库管理域 |
| 预设标签种子数据 | `question_bank_tags` | `app`（interview 模块） | 系统初始化时由 `@PostConstruct` 或 `CommandLineRunner` 自动创建 |

本项目为单体架构，无跨中心调用路径。

---

## 5. 同步/异步处理决策

| 操作 | 处理模式 | 判断依据 | 用户体验影响 | 失败与补偿边界 |
|------|---------|---------|-------------|---------------|
| 收藏题目 | 同步 | 操作即时，无长流程 | 点击收藏按钮后即时反馈 | 数据库写入失败返回业务错误码，前端提示"收藏失败，请重试" |
| 取消收藏 | 同步 | 操作即时，无长流程 | 点击取消收藏按钮后即时反馈 | 数据库删除失败返回业务错误码 |
| 题库列表查询 | 同步 | 典型 CRUD 查询 | 分页加载，预期 < 500ms | 查询失败返回空列表 + 错误提示 |
| 标签管理 | 同步 | 标签数量少，操作即时 | 创建/重命名/合并/删除后即时刷新 | 事务回滚，前端提示错误 |
| 笔记编辑 | 同步 | 单字段更新 | 保存后即时反馈 | 数据库写入失败返回业务错误码 |
| 混合出题 | 同步（含 LLM 调用） | 题库抽取即时，LLM 补充需等待 | 与现有纯 LLM 出题体验一致，需要等待 | 题库抽取失败降级为纯 LLM；LLM 调用失败按现有 fallback 机制处理 |

---

## 6. 详细设计

### 6.1 后端服务层设计

#### 6.1.1 新增模块：`interview.guide.modules.questionbank`

| 层次 | 类名 | 职责 |
|------|------|------|
| Controller | `QuestionBankController` | 收藏/取消收藏/题库列表/标签管理/笔记 CRUD 的 REST API |
| Service | `QuestionBankService` | 收藏业务逻辑，含幂等处理、分页查询、级联删除 |
| Service | `QuestionBankTagService` | 标签管理业务逻辑，含标签同步更新 |
| Service | `QuestionBankNoteService` | 笔记管理业务逻辑，含长度校验 |
| Repository | `QuestionBankRepository` | `question_bank` 表 JPA 数据访问 |
| Repository | `QuestionBankTagRepository` | `question_bank_tags` 表 JPA 数据访问 |
| DTO | `QuestionBankDTO` | 收藏题目返回 DTO |
| DTO | `QuestionBankTagDTO` | 标签返回 DTO |

#### 6.1.2 `QuestionBankService` 核心方法

| 方法 | 入参 | 出参 | 说明 |
|------|------|------|------|
| `collectQuestion(userId, sessionId, questionIndex, tags, note)` | Long, String, int, List\<String\>, String | `QuestionBankDTO` | 收藏题目，幂等（`ON CONFLICT UPDATE`） |
| `uncollectQuestion(userId, questionBankId)` | Long, Long | void | 取消收藏，按 ID 删除 |
| `listQuestions(userId, page, size, category, tags, scoreMin, scoreMax)` | Long, int, int, String, List\<String\>, Integer, Integer | `Page<QuestionBankDTO>` | 分页查询题库，支持多维度筛选 |
| `getQuestionDetail(userId, questionBankId)` | Long, Long | `QuestionBankDTO` | 获取题目详情（含笔记） |
| `getQuestionBySession(userId, sessionId, questionIndex)` | Long, String, int | `QuestionBankDTO` | 根据面试会话+题目索引获取收藏记录（用于判断是否已收藏） |
| `deleteBySessionId(sessionId)` | String | void | 级联删除，由面试会话删除时调用 |

#### 6.1.3 `QuestionBankTagService` 核心方法

| 方法 | 入参 | 出参 | 说明 |
|------|------|------|------|
| `listTags(userId)` | Long | `List<QuestionBankTagDTO>` | 获取用户标签列表（含预设标签） |
| `createTag(userId, tagName)` | Long, String | `QuestionBankTagDTO` | 创建自定义标签 |
| `renameTag(userId, tagId, newName)` | Long, Long, String | `QuestionBankTagDTO` | 重命名标签，同步更新 `question_bank.tags` 数组 |
| `mergeTags(userId, sourceTagId, targetTagId)` | Long, Long, Long | void | 合并标签，源标签所有题目迁移到目标标签 |
| `deleteTag(userId, tagId)` | Long, Long | void | 删除标签，从 `question_bank.tags` 数组中移除该值 |
| `addTagToQuestion(userId, questionBankId, tagName)` | Long, Long, String | void | 为题目标签添加标签 |
| `removeTagFromQuestion(userId, questionBankId, tagName)` | Long, Long, String | void | 移除题目标签 |

#### 6.1.4 `QuestionBankNoteService` 核心方法

| 方法 | 入参 | 出参 | 说明 |
|------|------|------|------|
| `updateNote(userId, questionBankId, note)` | Long, Long, String | `QuestionBankDTO` | 更新笔记，校验 ≤10000 字符 |
| `deleteNote(userId, questionBankId)` | Long, Long | void | 删除笔记（置为 NULL） |

#### 6.1.5 `InterviewQuestionService` 新增方法

| 方法 | 入参 | 出参 | 说明 |
|------|------|------|------|
| `generateQuestionsFromBank(userId, skillId, difficulty, count, categoryFilter, tagFilter)` | Long, String, String, int, String, List\<String\> | `List<InterviewQuestionDTO>` | 从题库抽取题目，按收藏时间倒序，支持分类/标签筛选 |
| `generateHybridQuestions(userId, llmProvider, skillId, difficulty, resumeText, questionCount, historicalQuestions, customCategories, jdText, knowledgeBaseIds, hybridRatio)` | ... + `int hybridRatio` | `List<InterviewQuestionDTO>` | 混合出题：题库抽取 + LLM 补充 |

#### 6.1.6 `InterviewSessionService.createSession()` 修改

新增路由逻辑：根据 `CreateInterviewRequest` 中的 `questionMode` / `hybridRatio` / `categoryFilter` / `tagFilter` 参数，选择调用 `generateQuestionsBySkill()` / `generateQuestionsFromBank()` / `generateHybridQuestions()`。

```java
// 伪代码
if (request.questionMode() == QuestionMode.FROM_BANK) {
    questions = questionService.generateQuestionsFromBank(
        userId, skillId, difficulty, request.questionCount(),
        request.categoryFilter(), request.tagFilter());
} else if (request.questionMode() == QuestionMode.HYBRID) {
    questions = questionService.generateHybridQuestions(
        userId, request.llmProvider(), skillId, difficulty,
        request.resumeText(), request.questionCount(),
        historicalQuestions, request.customCategories(),
        request.jdText(), request.knowledgeBaseIds(),
        request.hybridRatio());
} else {
    questions = questionService.generateQuestionsBySkill(...);
}
```

### 6.2 API 路由设计

#### 6.2.1 新增题库 API

| HTTP Method | Path | Controller 方法 | 说明 |
|------------|------|----------------|------|
| `POST` | `/api/question-bank/collect` | `collectQuestion` | 收藏题目 |
| `DELETE` | `/api/question-bank/{id}` | `uncollectQuestion` | 取消收藏 |
| `GET` | `/api/question-bank` | `listQuestions` | 题库列表（分页+筛选） |
| `GET` | `/api/question-bank/{id}` | `getQuestionDetail` | 题目详情 |
| `GET` | `/api/question-bank/by-session` | `getQuestionBySession` | 查询某题是否已收藏（参数：sessionId, questionIndex） |
| `PUT` | `/api/question-bank/{id}/note` | `updateNote` | 更新笔记 |
| `DELETE` | `/api/question-bank/{id}/note` | `deleteNote` | 删除笔记 |
| `POST` | `/api/question-bank/{id}/tags` | `addTagToQuestion` | 添加题目标签 |
| `DELETE` | `/api/question-bank/{id}/tags` | `removeTagFromQuestion` | 移除题目标签 |

#### 6.2.2 新增标签管理 API

| HTTP Method | Path | Controller 方法 | 说明 |
|------------|------|----------------|------|
| `GET` | `/api/question-bank/tags` | `listTags` | 获取标签列表 |
| `POST` | `/api/question-bank/tags` | `createTag` | 创建标签 |
| `PUT` | `/api/question-bank/tags/{id}` | `renameTag` | 重命名标签 |
| `POST` | `/api/question-bank/tags/merge` | `mergeTags` | 合并标签 |
| `DELETE` | `/api/question-bank/tags/{id}` | `deleteTag` | 删除标签 |

#### 6.2.3 修改现有 API

| HTTP Method | Path | 变更 |
|------------|------|------|
| `POST` | `/api/interview/sessions` | 请求体扩展：新增 `questionMode`、`hybridRatio`、`categoryFilter`、`tagFilter` 可选字段 |

### 6.3 前端设计

#### 6.3.1 新增页面与路由

| 路由 | 页面组件 | 说明 |
|------|---------|------|
| `/question-bank` | `QuestionBankPage` | 我的题库主页面，分页列表 + 搜索筛选 |
| — | `QuestionDetailModal` | 题目详情弹窗（查看笔记、标签、评估，跳转源会话） |
| — | `TagManageModal` | 标签管理弹窗（创建/重命名/合并/删除） |

#### 6.3.2 现有页面修改

| 页面/组件 | 修改内容 |
|-----------|---------|
| `InterviewPage`（面试页） | 每个题目展示区增加"收藏"按钮，调用收藏 API |
| `InterviewDetailPanel`（报告页组件，由 `InterviewDetailPageWrapper` 渲染） | 每题增加"收藏"入口 |
| `InterviewHistoryPage`（历史列表页） | 每题增加"收藏"入口（详情页内收藏入口在 `InterviewDetailPanel` 组件中） |
| `UnifiedInterviewModal`（面试配置弹窗） | 增加"出题模式"选择区：纯 LLM / 从题库出题 / 混合出题（含比例选择 + 分类/标签筛选） |

#### 6.3.3 前端 API 层

| API 函数 | 对应后端接口 | 说明 |
|---------|-------------|------|
| `questionBankApi.collectQuestion(sessionId, questionIndex, tags?, note?)` | `POST /api/question-bank/collect` | 收藏题目 |
| `questionBankApi.uncollectQuestion(id)` | `DELETE /api/question-bank/{id}` | 取消收藏 |
| `questionBankApi.listQuestions(params)` | `GET /api/question-bank` | 题库列表 |
| `questionBankApi.getQuestionDetail(id)` | `GET /api/question-bank/{id}` | 题目详情 |
| `questionBankApi.checkCollected(sessionId, questionIndex)` | `GET /api/question-bank/check` | 检查是否已收藏 |
| `questionBankApi.updateNote(id, note)` | `PUT /api/question-bank/{id}/note` | 更新笔记 |
| `questionBankApi.deleteNote(id)` | `DELETE /api/question-bank/{id}/note` | 删除笔记 |
| `questionBankApi.addTag(id, tagName)` | `POST /api/question-bank/{id}/tags` | 添加题目标签 |
| `questionBankApi.removeTag(id, tagName)` | `DELETE /api/question-bank/{id}/tags` | 移除题目标签 |
| `questionBankApi.listTags()` | `GET /api/question-bank/tags` | 获取标签列表 |
| `questionBankApi.createTag(tagName)` | `POST /api/question-bank/tags` | 创建标签 |
| `questionBankApi.renameTag(id, newName)` | `PUT /api/question-bank/tags/{id}` | 重命名标签 |
| `questionBankApi.mergeTags(sourceId, targetId)` | `POST /api/question-bank/tags/merge` | 合并标签 |
| `questionBankApi.deleteTag(id)` | `DELETE /api/question-bank/tags/{id}` | 删除标签 |

#### 6.3.4 前端类型定义

```typescript
// 新增类型
export interface QuestionBankItem {
  id: number;
  sessionId: string;
  question: string;
  type: string;
  category: string;
  score: number | null;
  feedback: string | null;
  tags: string[];
  note: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface QuestionBankTag {
  id: number;
  name: string;
  isPreset: boolean;
  questionCount: number;
}

export interface QuestionBankQuery {
  page: number;
  size: number;        // 默认 20
  category?: string;
  tags?: string[];
  scoreMin?: number;
  scoreMax?: number;
}

// 扩展 CreateInterviewRequest
export interface CreateInterviewRequest {
  // ... 现有字段
  questionMode?: 'llm_only' | 'from_bank' | 'hybrid';
  hybridRatio?: 25 | 50 | 75;
  categoryFilter?: string;
  tagFilter?: string[];
}
```

#### 6.3.5 敏感信息处理

- 笔记内容仅用户本人可见，题库列表接口不返回笔记内容（需调用详情接口单独获取）
- 标签信息不涉及敏感数据，无需特殊处理

---

## 7. 前后端接口契约

### 7.1 收藏题目

| 调用方 | 接口 | 入参 | 出参 | 异常表现 |
|--------|------|------|------|---------|
| 前端 | `POST /api/question-bank/collect` | `{ sessionId: string, questionIndex: int, tags?: string[], note?: string }` | `QuestionBankDTO` | 400: 参数校验失败；500: 收藏失败 |

### 7.2 取消收藏

| 调用方 | 接口 | 入参 | 出参 | 异常表现 |
|--------|------|------|------|---------|
| 前端 | `DELETE /api/question-bank/{id}` | path id | `void` | 404: 收藏记录不存在；500: 删除失败 |

### 7.3 题库列表

| 调用方 | 接口 | 入参 | 出参 | 异常表现 |
|--------|------|------|------|---------|
| 前端 | `GET /api/question-bank` | query: page, size, category?, tags?, scoreMin?, scoreMax? | `Page<QuestionBankDTO>` | 500: 查询失败 |

### 7.4 题目详情

| 调用方 | 接口 | 入参 | 出参 | 异常表现 |
|--------|------|------|------|---------|
| 前端 | `GET /api/question-bank/{id}` | path id | `QuestionBankDTO`（含 note） | 404: 记录不存在 |

### 7.5 更新笔记

| 调用方 | 接口 | 入参 | 出参 | 异常表现 |
|--------|------|------|------|---------|
| 前端 | `PUT /api/question-bank/{id}/note` | `{ note: string }` | `QuestionBankDTO` | 400: 笔记超长；404: 不存在 |

### 7.6 创建面试会话（扩展）

| 调用方 | 接口 | 入参新增字段 | 出参 | 异常表现 |
|--------|------|-------------|------|---------|
| 前端 | `POST /api/interview/sessions` | `questionMode?: "llm_only"\|"from_bank"\|"hybrid"`, `hybridRatio?: 25\|50\|75`, `categoryFilter?: string`, `tagFilter?: string[]` | `InterviewSessionDTO` | 400: 参数校验失败；500: 出题失败 |

---

## 8. 数据流图

### 8.1 收藏题目流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as 前端页面
    participant API as QuestionBankController
    participant Service as QuestionBankService
    participant DB as PostgreSQL

    User->>UI: 点击"收藏"按钮
    UI->>API: POST /api/question-bank/collect
    API->>Service: collectQuestion(userId, sessionId, questionIndex, tags, note)
    Service->>DB: INSERT INTO question_bank ... ON CONFLICT (user_id, session_id, question_md5) DO UPDATE
    DB-->>Service: 收藏记录
    Service-->>API: QuestionBankDTO
    API-->>UI: Result.success(dto)
    UI-->>User: 收藏成功提示（图标变实心/文字变化）
```

### 8.2 混合出题流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as 前端面试配置弹窗
    participant Svc as InterviewSessionService
    participant QSvc as InterviewQuestionService
    participant Bank as question_bank 表
    participant LLM as DashScope

    User->>UI: 选择"混合出题(50%)" + 筛选条件
    UI->>Svc: createSession(request with questionMode=HYBRID, hybridRatio=50)
    Svc->>QSvc: generateHybridQuestions(userId, 50%, ...)
    QSvc->>Bank: 查询题库，按收藏时间倒序抽取
    Bank-->>QSvc: 题库题目列表
    alt 题库题目数 < 预期
        QSvc->>LLM: 调用 LLM 补齐剩余题目
        LLM-->>QSvc: LLM 生成题目
    end
    QSvc-->>Svc: 题库题目 + LLM 题目合并（交替排列）
    Svc-->>UI: InterviewSessionDTO
    UI-->>User: 进入面试，展示题目
```

### 8.3 标签重命名/合并/删除流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as 标签管理弹窗
    participant API as QuestionBankController
    participant TagSvc as QuestionBankTagService
    participant DB as PostgreSQL

    User->>UI: 重命名标签 "旧名" -> "新名"
    UI->>API: PUT /api/question-bank/tags/{id}
    API->>TagSvc: renameTag(userId, tagId, "新名")
    TagSvc->>DB: UPDATE question_bank_tags SET name='新名' WHERE id=tagId
    TagSvc->>DB: UPDATE question_bank SET tags=array_replace(tags, '旧名', '新名') WHERE userId=userId AND '旧名'=ANY(tags)
    DB-->>TagSvc: 更新完成
    TagSvc-->>API: QuestionBankTagDTO
    API-->>UI: 更新成功
    UI-->>User: 标签刷新
```

---

## 9. 异常处理与兜底策略

| 场景 | 后端处理 | 前端表现 | 兜底 |
|------|---------|---------|------|
| 收藏时数据库写入失败 | 抛出 `BusinessException("收藏失败，请稍后重试")` | 显示 Toast 错误提示 | 重试 |
| 取消收藏时记录不存在 | 返回 `Result.success()`（幂等删除） | 无提示 | — |
| 题库列表查询超时/失败 | 返回空列表 + 错误日志 | 显示空状态 + 刷新按钮 | 重试 |
| 笔记超长（>10000 字符） | 后端校验返回 400 `BusinessException("笔记内容不能超过10000字符")` | 前端实时字符计数，超长时禁用保存按钮 | 前端防重复提交 |
| 标签数量超限（>10） | 后端校验返回 400 `BusinessException("单题标签不能超过10个")` | 前端计数器显示已用/上限，满时隐藏添加按钮 | 前端防重复提交 |
| 标签名重复 | 后端校验返回 400 `BusinessException("标签名已存在")` | 显示错误提示 | 重命名 |
| 混合出题：题库抽取不足 | 自动补齐 LLM 题目 | 无额外提示 | 降级日志 |
| 混合出题：题库 0 题 + LLM 失败 | 降级为纯 LLM 模式 | 出题模式自动降级提示 | 降级日志 |
| 从题库出题：题库 0 题 | 降级为纯 LLM 模式 | 弹出提示"题库暂无题目，已切换为纯 LLM 出题" | 降级日志 |
| 源会话删除时级联删除 | `question_bank.session_id` 外键 `ON DELETE CASCADE` | 不需额外处理 | 数据库级保证 |

---

## 10. 数据库表 DDL 草案

### 10.1 `question_bank` 表

| 表名 | 用途 | 关键字段 | 索引/约束 | 新建/修改 | 证据/出处 |
|------|------|---------|----------|----------|---------|
| `question_bank` | 用户收藏的面试题目 | 见下方 | 见下方 | 新建 | specs/change context |

**DDL 草案：**

```sql
CREATE TABLE question_bank (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    session_id VARCHAR(16) NOT NULL,
    question_index INT NOT NULL,
    question TEXT NOT NULL,
    question_md5 VARCHAR(32) NOT NULL,
    question_type VARCHAR(32) NOT NULL DEFAULT 'GENERAL',
    category VARCHAR(64),
    score INT,
    feedback TEXT,
    tags TEXT[] DEFAULT '{}',
    note TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_question_bank_session
        FOREIGN KEY (session_id) REFERENCES interview_session(session_id)
        ON DELETE CASCADE,
    CONSTRAINT uq_question_bank_user_session_q
        UNIQUE (user_id, session_id, question_md5)
);

CREATE INDEX idx_question_bank_user_id ON question_bank(user_id);
CREATE INDEX idx_question_bank_category ON question_bank(category);
CREATE INDEX idx_question_bank_tags ON question_bank USING GIN(tags);
CREATE INDEX idx_question_bank_score ON question_bank(score);
```

### 10.2 `question_bank_tags` 表

| 表名 | 用途 | 关键字段 | 索引/约束 | 新建/修改 | 证据/出处 |
|------|------|---------|----------|----------|---------|
| `question_bank_tags` | 用户标签元信息 | 见下方 | 见下方 | 新建 | specs/change context |

**DDL 草案：**

```sql
CREATE TABLE question_bank_tags (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    name VARCHAR(64) NOT NULL,
    is_preset BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_question_bank_tags_user_name
        UNIQUE (user_id, name)
);

CREATE INDEX idx_question_bank_tags_user_id ON question_bank_tags(user_id);
```

### 10.3 预设标签种子数据

```sql
-- 预设标签对所有用户可见（通过程序逻辑，非数据库级）
-- 系统初始化时由 QuestionBankTagService 的 @PostConstruct 方法创建
-- 预设标签的 user_id 为 0（系统级），is_preset = true
INSERT INTO question_bank_tags (user_id, name, is_preset) VALUES
    (0, '待复习', true),
    (0, '已掌握', true),
    (0, '重点', true),
    (0, '易错', true)
ON CONFLICT (user_id, name) DO NOTHING;
```

### 10.4 命名规范

| 项目 | 规范 |
|------|------|
| 命名约定 | 小写蛇形（snake_case） |
| 字符集 | UTF-8 |
| 主键策略 | `BIGSERIAL` 自增 |
| 时间字段 | `TIMESTAMP`，不含时区，统一使用 UTC |
| 分区策略 | 不涉及 |

---

## 11. Risks / Trade-offs

### R1：标签 JSONB 数组批量更新性能

| 维度 | 说明 |
|------|------|
| **风险** | 标签重命名/合并时，需要 `UPDATE question_bank SET tags = array_replace(tags, ...)` 扫描该用户所有收藏记录，当用户收藏量很大（>10000 条）时可能出现性能问题 |
| **影响** | 标签管理操作响应变慢，可能超时 |
| **Mitigation** | 1. 确保 `tags` 列有 GIN 索引；2. 批量更新使用分页更新（每批 500 条）；3. 标签管理操作为低频操作，可接受秒级延迟 |

### R2：混合出题请求超时

| 维度 | 说明 |
|------|------|
| **风险** | 混合出题同时涉及题库查询和 LLM 调用，总耗时可能超过现有 `createSession` 接口的 3 分钟超时设置 |
| **影响** | 混合出题模式下创建会话可能超时失败 |
| **Mitigation** | 1. 题库抽取部分为毫秒级，主要耗时在 LLM 补齐；2. 混合模式 LLM 补齐的题目数少于纯 LLM 模式（50% 混合时只需生成一半），耗时反而更短；3. 保持现有 3 分钟超时阈值不变 |

### R3：级联删除误删收藏

| 维度 | 说明 |
|------|------|
| **风险** | 用户删除面试会话时，该会话下所有收藏题目被级联删除，用户可能误操作丢失收藏数据 |
| **影响** | 用户意外丢失收藏的题目 |
| **Mitigation** | 1. 删除面试会话时增加二次确认弹窗，提示"该操作将同时删除该会话下的收藏题目"；2. 考虑增加回收站机制（本次不实现，列为后续优化项） |

---

## 12. 可复用接口清单

### 12.1 后端复用接口

| 接口/方法 | 归属类 | 用途 | 复用方式 |
|-----------|--------|------|---------|
| `getSession(sessionId)` | `InterviewSessionService` | 获取面试会话信息（用于收藏时校验 session 存在性） | 复用（只读） |
| `getReport(sessionId)` | `InterviewSessionService` | 获取面试报告（用于在报告页展示收藏入口） | 复用（只读） |
| `persistenceService.findBySessionId(sessionId)` | `InterviewPersistenceService` | 获取持久化会话数据（用于收藏时获取题目详情） | 复用（只读） |
| `llmProviderRegistry.getPlainChatClient(provider)` | `LlmProviderRegistry` | 获取 LLM 聊天客户端（混合出题时用于补齐题目） | 复用 |
| `structuredOutputInvoker.invoke(...)` | `StructuredOutputInvoker` | 结构化输出调用（混合出题时用于 LLM 生成） | 复用 |

### 12.2 前端复用工具

| 工具/组件 | 位置 | 用途 |
|-----------|------|------|
| `request` (HTTP 客户端) | `frontend/src/api/request.ts` | 新增题库 API 调用 |
| `UnifiedInterviewModal` | `frontend/src/components/` | 修改扩展出题模式选择 |
| `useInterviewConfig` | `frontend/src/hooks/` | 扩展出题模式相关状态 |
| Markdown 渲染组件（现有） | `frontend/src/components/` | 笔记渲染 |

---

## 13. 已澄清项

| 问题 | 结论 | 来源 |
|------|------|------|
| 收藏去重策略 | 同一 session_id + question 重复收藏更新原条目，接口幂等 | context change README 设计约束 |
| 出题模式接入方式 | 在 `InterviewQuestionService` 新增独立方法，不从 `generateQuestionsBySkill()` 内部分支 | context change README 设计约束 |
| 混合出题比例换算 | 题库题数 = 总数 × 占比向下取整；题库匹配不足由 LLM 补齐；两者均 0 则降级纯 LLM | context change README 设计约束 |
| 语音面试收藏 | 与文字面试同源，从统一题目结构取数，收藏入口在报告页/历史详情页 | context change README 设计约束 |
| 出题抽取排序 | 从题库出题按收藏时间倒序（近期优先）抽取 | context change README 设计约束 |
| user_id 来源 | 从登录用户上下文获取，接口不显式传参 | context change README 设计约束 |
| 笔记存储 | 前端 Markdown 渲染，后端存原文 TEXT，后端校验 ≤10000 字符 | context change README 设计约束 |
| 源会话删除级联 | `question_bank.session_id` 外键 `ON DELETE CASCADE` | context change README 设计约束 |

---

## 14. 待确认项

| 问题 | 影响 | 建议确认人 |
|------|------|-----------|
| 预设标签在所有用户间共享，但 `user_id=0` 的标签如何被各用户使用？查询时 `WHERE user_id = :userId OR is_preset = true` | 标签查询逻辑 | 开发者实现时确认 |
| 从题库出题模式未筛选到任何匹配题目时，自动降级为纯 LLM 出题，前端是否需要显示降级提示？ | 前端交互体验 | 产品/UX |
| 混合出题模式下题库题目与 LLM 题目的交替排列策略（随机交替 vs 固定交替 vs 题库优先） | 用户体验 | 产品/UX |
| 收藏按钮在面试页面中的具体位置（题目卡片右上角/底部/评估区域旁） | 前端 UI 设计 | UX |
| 是否需要在面试历史列表页（非详情页）增加批量收藏入口？ | 功能范围 | 产品 |
| 笔记删除操作是置为 NULL 还是软删除？ | 数据设计 | 开发者实现时确认 |