<!--
【文档说明】
承载内容：rag-enhanced-interview change 专属上下文。
适用范围：本 change 的 design/tasks/apply/verify 阶段。
加载建议：处理 rag-enhanced-interview 时读取。
-->
# rag-enhanced-interview — Change 专属上下文

> 来源：discover-2026-07-21.md，更新日期：2026-07-21

---

## 一、数据模型变更

| 变更 | 说明 |
|------|------|
| `CreateInterviewRequest.knowledgeBaseIds` | 新增 `List<Long>`，可选 |
| `CreateSessionRequest.knowledgeBaseIds` | 语音面试新增 `List<Long>`，可选 |
| `InterviewSessionEntity.knowledgeBaseIds` | 新增字段，存储关联知识库 ID |
| `interview_session_knowledge_bases` | 新增关联表（session_id, knowledge_base_id） |

---

## 二、接口变更

| 接口 | 用途 | 复用/新增 |
|------|------|-----------|
| `KnowledgeBaseVectorService.similaritySearch(query, kbIds, topK, minScore)` | 向量检索知识库内容 | 复用 |
| `InterviewQuestionService.generateQuestionsBySkill()` | 出题主入口，需注入 RAG 检索 | 修改 |
| `UnifiedEvaluationService` | 评估服务，参考答案增强 | 修改 |
| `VoiceInterviewService.createSession()` | 语音面试创建，增加 knowledgeBaseIds | 修改 |

---

## 三、前端交互变更

| 变更 | 位置 |
|------|------|
| 面试配置弹窗增加知识库多选区域（高级选项，可折叠） | `UnifiedInterviewModal` |
| 知识库列表搜索框 | `UnifiedInterviewModal` |
| 面试详情页展示关联知识库（可点击跳转） | `InterviewDetailPanel` |

---

## 四、设计约束

| 约束 | 说明 |
|------|------|
| 降级兜底 | 检索失败/超时/结果为空时降级为纯 LLM 出题 |
| 向后兼容 | knowledgeBaseIds 为空时沿用现有逻辑 |
| 文字+语音共用 | 两种面试模式共用同一套 RAG 增强逻辑 |
| 检索 Query 构建 | 结合 Skill 方向名称 + 难度构建检索 query |
| 最低相似度阈值 | 0.5，低于阈值丢弃并降级 |
| 检索超时 | 5s |
| 出题响应时间增量 | < 3s |
| 降级提示 | 检索失败时向前端返回提示信息 |

---

## 五、关键代码参考

| 代码 | 位置 | 说明 |
|------|------|------|
| `InterviewQuestionService.generateQuestionsBySkill()` | `app/.../interview/service/InterviewQuestionService.java` | 出题主入口，RAG 注入点 |
| `KnowledgeBaseVectorService.similaritySearch()` | `app/.../knowledgebase/service/KnowledgeBaseVectorService.java` | 向量检索方法 |
| `UnifiedEvaluationService.buildReport()` | `app/.../common/evaluation/UnifiedEvaluationService.java` | 评估报告构建 |
| `CreateSessionRequest` | `app/.../voiceinterview/dto/CreateSessionRequest.java` | 语音面试创建请求 |
| `UnifiedInterviewModal` | `frontend/src/components/UnifiedInterviewModal.tsx` | 面试配置弹窗 |