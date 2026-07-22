# 契约清单：rag-enhanced-interview

> 本文件是 apply 阶段的正式契约清单。应用内部实现使用接口、数据、状态/枚举、配置和前端契约。

---

## 1. 场景与能力边界

| 场景 | 能力 | 边界 |
|------|------|------|
| S1：出题 RAG 增强 | 知识库检索结果注入 LLM 出题 Prompt | 仅影响首轮出题，不含追问；检索失败降级 |
| S2：面试-知识库关联 | 创建面试时选择知识库，详情页展示关联 | 不自动推荐知识库；不改变知识库权限模型 |
| S3：评估 RAG 增强 | 评估阶段知识库检索增强参考答案 | 评估阶段降级对用户透明 |

---

## 2. 接口契约

| Trace/决策 | 接口/方法 | 调用方 | 入参 | 出参 | 异常/超时 | Apply 约束 |
|-----------|----------|--------|------|------|----------|-----------|
| D1 | `InterviewQuestionService.generateQuestionsBySkill()` | `InterviewSessionService` | 新增 `List<Long> knowledgeBaseIds`（可选） | `List<InterviewQuestionDTO>`，新增 `knowledgeBaseDegraded` 字段 | 检索超时 5s 降级，LLM 不可用抛 BusinessException | 必须注入 `KnowledgeBaseVectorService` 依赖 |
| D1 | `KnowledgeBaseVectorService.similaritySearch()` | `InterviewQuestionService` | `query: String, knowledgeBaseIds: List<Long>, topK: 5, minScore: 0.5` | `List<Document>` | 超时 5s，异常时降级 | 复用已有，无需修改 |
| D2 | `InterviewSessionService.createSession()` | `InterviewController` | `CreateInterviewRequest`（新增 `knowledgeBaseIds`） | `InterviewSessionDTO`（新增 `knowledgeBaseIds`、`knowledgeBaseDegraded`） | 同现有异常处理 | 透传 knowledgeBaseIds 到出题和持久化 |
| D2 | `InterviewPersistenceService.saveSession()` | `InterviewSessionService` | 新增 `List<Long> knowledgeBaseIds` | void | 写入关联表失败回滚 Session 保存 | 事务内批量写入关联表 |
| D3 | `UnifiedEvaluationService.evaluate()` | `EvaluateStreamConsumer` / `VoiceEvaluateStreamConsumer` | 新增 `List<Long> knowledgeBaseIds`（可选） | `EvaluationReport` | 检索失败静默降级，不抛异常 | 检索结果拼入 `referenceContext` 参数 |
| D2 | `VoiceInterviewService.createSession()` | `VoiceInterviewController` | `CreateSessionRequest`（新增 `knowledgeBaseIds`） | `SessionResponseDTO` | 同现有异常处理 | 透传 knowledgeBaseIds |

### 2.1 OUTBOUND 外部协议字段映射

不涉及。本需求无外部系统出站调用。

### 2.2 INBOUND 入站协议字段映射

不涉及。本需求无外部系统入站调用。

---

## 3. 数据契约

| Trace/决策 | 表 | 字段 | 类型 | 约束 | 说明 | Apply 约束 |
|-----------|----|------|------|------|------|-----------|
| D2 | `interview_sessions` | `knowledge_base_ids` | `TEXT` | 可空 | JSON 冗余列，存储关联知识库 ID 列表 | ALTER TABLE 新增 |
| D2 | `interview_session_knowledge_bases` | `id` | `BIGSERIAL` | PK | 自增主键 | CREATE TABLE |
| D2 | `interview_session_knowledge_bases` | `session_id` | `VARCHAR(36)` | NOT NULL, UK(session_id, kb_id) | 面试会话 ID | FK 关联 interview_sessions.session_id |
| D2 | `interview_session_knowledge_bases` | `knowledge_base_id` | `BIGINT` | NOT NULL, UK(session_id, kb_id) | 知识库 ID | FK 关联 knowledge_bases.id |
| D2 | `interview_session_knowledge_bases` | `created_at` | `TIMESTAMP` | NOT NULL, DEFAULT NOW() | 创建时间 | — |

---

## 4. 状态/枚举契约

无新增枚举。复用已有：

| 枚举 | 用途 | 来源 |
|------|------|------|
| `KnowledgeBaseEntity.VectorizeStatus` | 判断知识库是否可检索 | 已有，COMPLETED 状态的知识库可选 |
| `InterviewSessionEntity.SessionStatus` | 面试会话状态 | 已有，无变更 |

---

## 5. 配置契约

| 配置项 | 默认值 | 说明 | Apply 约束 |
|--------|-------|------|-----------|
| RAG 检索超时 | 5s (5000ms) | 知识库检索超时时间 | 硬编码常量，可在 `application.yml` 中配置化 |
| RAG 相似度阈值 | 0.5 | 最低相似度阈值 | 硬编码常量 |
| RAG 检索 topK | 5 | 返回文档片段数量 | 硬编码常量 |

---

## 6. 前端契约

| Trace/决策 | 组件 | Props/State 变更 | API 调用 | Apply 约束 |
|-----------|------|-----------------|---------|-----------|
| S2 | `UnifiedInterviewModal` | `UnifiedInterviewConfig` 新增 `knowledgeBaseIds?: number[]` | GET `/api/knowledge-bases?vectorizeStatus=COMPLETED` | 知识库选择区域在"高级选项"折叠区内 |
| S2 | `UnifiedInterviewModal` | 新增知识库多选 + 搜索状态 | — | 支持按名称搜索过滤 |
| S1 | `InterviewPage` | 透传 `knowledgeBaseIds` 到创建请求 | POST `/api/interview/sessions` | 检查 `knowledgeBaseDegraded` 标记展示降级提示 |
| S2 | `InterviewDetailPanel` | 新增关联知识库展示区域 | GET `/api/interview/sessions/{id}` | 已删除知识库标注"已删除"且不可点击 |
| S2 | 语音面试入口 | 同文字面试逻辑 | POST `/api/voice-interview/sessions` | 透传 `knowledgeBaseIds` |

---

## 7. Apply 阶段不得改变的设计决策

| 决策 | 内容 |
|------|------|
| D1 | RAG 检索注入位置必须在 `generateQuestionsBySkill()` 方法内，不可提升到 SessionService |
| D2 | 知识库关联存储必须使用独立关联表 + JSON 冗余列，不可仅用 JSON 列 |
| D3 | 检索 Query 必须由 Skill 名称 + 难度描述组成，不可加入简历内容 |
| 降级 | 检索失败必须降级为纯 LLM 模式，不可阻塞面试流程 |
| 超时 | 检索超时必须是 5s，不可随意调整 |

---

## 8. Trace 引用

| Trace ID | 来源 | 契约章节 | Apply 约束 |
|----------|------|---------|-----------|
| D-BE-001 | design § D1 | 2.接口契约 — generateQuestionsBySkill | 新增 KnowledgeBaseVectorService 依赖和 knowledgeBaseIds 参数 |
| D-BE-002 | design § D2 | 3.数据契约 — interview_session_knowledge_bases | 新建关联表，saveSession 事务内写入 |
| D-BE-003 | design § D3 | 2.接口契约 — similaritySearch | query 构建方式：skillName + difficultyDesc |
| D-BE-004 | design § 详细设计-评估 | 2.接口契约 — evaluate | 评估阶段检索结果传入 referenceContext |
| D-FE-001 | design § 前端设计 | 6.前端契约 — UnifiedInterviewModal | 高级选项内新增知识库多选 + 搜索 |
| D-FE-002 | design § 前端设计 | 6.前端契约 — InterviewDetailPanel | 展示关联知识库，支持跳转和"已删除"标注 |
| D-FE-003 | design § 前端设计 | 6.前端契约 — InterviewPage | 降级提示 Toast |
| D-DB-001 | design § DDL | 3.数据契约 — interview_sessions | ALTER TABLE ADD knowledge_base_ids |
| D-DB-002 | design § DDL | 3.数据契约 — interview_session_knowledge_bases | CREATE TABLE |

---

## 9. TODO / 待确认项

无。所有设计决策已在 proposal 阶段确认。