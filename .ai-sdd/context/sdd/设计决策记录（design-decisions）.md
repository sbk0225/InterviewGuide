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

## D4：题库独立表存储 — 不复用 `interview_session` JSONB

| 维度 | 内容 |
|------|------|
| **上下文** | 面试问题收藏与题库管理，需要存储用户收藏的题目及标签 |
| **决策** | 题库独立存 `question_bank` 表，不复用 `interview_session` JSONB |
| **理由** | 题库生命周期独立于会话、多维筛选（标签/题型/评分）需结构化查询、级联删除可精确控制 |
| **影响** | 新增 `question_bank`、`question_bank_tags` 两表及 DDL（design.md §10） |
| **来源** | design.md §3 D1 |

---

## D5：独立出题方法 — 不从 `generateQuestionsBySkill()` 内部分支

| 维度 | 内容 |
|------|------|
| **上下文** | 支持从题库出题（FROM_BANK）和混合出题（HYBRID）两种新模式 |
| **决策** | 在 `InterviewQuestionService` 新增 `generateQuestionsFromBank()` / `generateHybridQuestions()`，不从 `generateQuestionsBySkill()` 内部分支 |
| **理由** | `generateQuestionsBySkill()` 已 9 参数、200+ 行，内部分支会加剧复杂度 |
| **影响** | 新增两个独立出题方法；`InterviewSessionService.createSession()` 按 `questionMode` 路由 |
| **来源** | design.md §3 D2 |

---

## D6：标签直存数组 — 不建多对多关联表

| 维度 | 内容 |
|------|------|
| **上下文** | 单题标签上限 10，需支持标签的增删改查与批量同步 |
| **决策** | 标签名直存 `question_bank.tags TEXT[]`（PostgreSQL 数组，配 GIN 索引），不建多对多关联表 |
| **理由** | 单题标签上限 10、数组查询性能足够，避免关联表带来的复杂度 |
| **否决方案** | 多对多关联表 — 拒绝原因：标签数少且有限，数组方案更简洁 |
| **影响** | `TEXT[]` 数组类型，用 `array_append`/`array_remove`/`array_replace` 批量更新 |
| **来源** | design.md §3 D3 |

---

## D7：MD5 幂等键 — 避免长文本索引

| 维度 | 内容 |
|------|------|
| **上下文** | 需保证同题重复收藏幂等 |
| **决策** | 用 `question_md5`（题目原文 MD5 哈希）做唯一键，`(user_id, session_id, question_md5)` 唯一约束，行为等效幂等（Service 先查后更新） |
| **理由** | 避免长文本直接建索引；MD5 兼顾唯一性与查询性能 |
| **否决方案** | "先查后插" 无唯一键 — 拒绝原因：并发场景存在竞态 |
| **影响** | `question_bank` 唯一约束 `(user_id, session_id, question_md5)` |
| **来源** | design.md §3 D4 |

---

## 变更记录

| 日期 | 决策 | 说明 |
|------|------|------|
| 2026-07-22 | D1, D2, D3, D3B | 初始记录，来源：rag-enhanced-interview change design.md |
| 2026-08-13 | D4, D5, D6, D7 | 追加记录，来源：question-bank change design.md §3 |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->
<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->