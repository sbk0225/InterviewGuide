<!--
【文档说明】
承载内容：AI面试平台关键设计决策记录，包括决策内容、理由和否决方案。
适用范围：design/tasks/apply 阶段用于理解历史设计选择，避免重复决策。
填充指引：由实际设计决策、评审结论和 context-update 补充；只记录"为什么这么做"和"为什么不那么做"。
加载建议：命中涉及已有设计决策的业务场景、技术选型或架构权衡时加载。
-->
# 设计决策记录（Design Decisions）

> 本文记录项目关键设计决策。每个决策包含：上下文、决策内容、理由、否决方案和影响范围。

---

## D1：RAG 检索注入位置 — 在 `generateQuestionsBySkill()` 方法内，LLM 调用前

| 维度 | 内容 |
|------|------|
| **上下文** | 需要在出题流程中注入知识库检索结果，涉及文字面试和语音面试 |
| **决策** | 将 RAG 检索步骤插入 `InterviewQuestionService.generateQuestionsBySkill()` 内部，在构建 Prompt 变量之前执行 |
| **理由** | 该方法为唯一调用 LLM 生成题目的入口，语音面试出题自动受益，改动面最小 |
| **否决方案A** | 在 `InterviewSessionService.createSession()` 中先检索再传入 — 拒绝原因：会话服务不应关心出题细节，语音面试有独立会话创建流程，导致重复代码 |
| **否决方案B** | 抽取独立 `RagEnhancedQuestionService` 包装类 — 拒绝原因：过度抽象，当前需求只在出题中增加一个检索步骤，不需要独立服务层 |
| **影响** | `InterviewQuestionService` 新增 `KnowledgeBaseVectorService` 依赖和 `knowledgeBaseIds` 参数；`InterviewSessionService.createSession()` 透传该参数 |
| **来源** | design.md § D1 |

---

## D2：知识库关联存储 — 使用独立关联表 `interview_session_knowledge_bases`

| 维度 | 内容 |
|------|------|
| **上下文** | 面试会话与知识库是多对多关系，需要持久化关联关系 |
| **决策** | 新建独立关联表 `interview_session_knowledge_bases`（id, session_id, knowledge_base_id, created_at），`interview_sessions` 表新增 `knowledge_base_ids TEXT` 冗余列 |
| **理由** | 关联表支持高效反向查询（按知识库查面试），遵循数据库范式，便于扩展关联元数据（如检索状态快照） |
| **否决方案A** | 在 `interview_sessions` 表新增 JSON 列存储 knowledgeBaseIds — 拒绝原因：JSON 列不支持反向查询，不利于扩展 |
| **否决方案B** | 在 `interview_sessions` 表新增逗号分隔字符串列 — 拒绝原因：违反第一范式，查询和索引效率低 |
| **影响** | 需新增 DDL 创建关联表；新增 `InterviewSessionKnowledgeBaseEntity` 实体和 Repository；`InterviewPersistenceService.saveSession()` 同步写入关联表 |
| **来源** | design.md § D2 |

---

## D3：RAG 检索 Query 构建策略 — Skill 方向名称 + 难度描述

| 维度 | 内容 |
|------|------|
| **上下文** | 需要构建知识库检索的查询语句，使检索结果与面试方向和难度匹配 |
| **决策** | 检索 Query 格式为 `"{skillName} {difficultyDesc}"`，如 `"Java后端 中级/1-3年经验"` |
| **理由** | Skill 方向名称和难度描述能有效约束检索范围，提高检索结果相关性 |
| **否决方案A** | 只用 Skill 名称 — 拒绝原因：缺少难度维度，检索结果可能偏离目标难度层次 |
| **否决方案B** | 加入简历内容 — 拒绝原因：知识库检索的目的是利用专业知识库而非简历内容，简历已单独作为 LLM Prompt 上下文 |
| **影响** | 使用 `difficultyDesc`（而非 `resumeText`）构建检索 Query；需确保难度描述字段可获取 |
| **来源** | design.md § D3 |

---

## D3B：同步/异步处理决策

| 场景 | 模式 | 理由 |
|------|------|------|
| 出题阶段 RAG 检索 | **同步** | 检索结果必须在 LLM 调用前获取，阻塞等待合理；超时 5s 兜底 |
| 评估阶段 RAG 检索 | **同步**（在异步评估任务内） | 评估任务本身已通过 Redis Stream 异步执行，检索作为子步骤在任务内同步执行 |
| 会话创建 | **同步** | 无变化，仅透传 knowledgeBaseIds 参数 |

**来源**：design.md § D3B

---

## 变更记录

| 日期 | 决策 | 说明 |
|------|------|------|
| 2026-07-22 | D1, D2, D3, D3B | 初始记录，来源：rag-enhanced-interview change design.md |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->