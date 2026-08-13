<!--
【文档说明】
承载内容：AI面试平台领域术语与业务对象定义。
适用范围：所有 SDD 阶段，理解业务概念时使用。
填充指引：由实际代码实体、DTO、枚举和业务规则补充。
加载建议：始终加载（always）。
-->
# AI 面试平台 — 领域术语与业务对象

---

## 一、核心业务对象

| 对象 | 英文 | 说明 |
|------|------|------|
| 面试会话 | Interview Session | 一次完整的模拟面试，包含多道题目和回答 |
| 面试问题 | Interview Question | 单道面试题目，含题干、类型、分类、难度 |
| 面试回答 | Interview Answer | 用户对某道题目的提交回答 |
| 面试评估报告 | Interview Report | 完成面试后的综合评估，含评分、优势、改进建议 |
| 面试方向 | Skill / Skill Category | 面试考察的技术方向（如 java-backend, frontend, database） |
| 语音面试 | Voice Interview | 基于 WebSocket 的实时语音交互面试，含 ASR/TTS |
| 简历 | Resume | 用户上传的 PDF/DOCX 简历文件 |
| 简历分析 | Resume Analysis | 对简历内容的 AI 分析结果（评分、优缺点、匹配度） |
| 知识库 | Knowledge Base | 用户上传的知识文档集合，用于 RAG 检索增强 |
| 向量化 | Vectorization | 将文档内容转为向量嵌入（Embedding），支持语义检索 |
| RAG 对话 | RAG Chat | 基于知识库的检索增强生成对话 |
| LLM 提供商 | LLM Provider | 大语言模型服务提供商（如阿里云 DashScope、智谱 GLM） |
| 面试日程 | Interview Schedule | 用户创建的面试日程安排和提醒 |
| 面试-知识库关联 | InterviewSessionKnowledgeBase | 面试会话与知识库的多对多关联关系，记录一个面试选择了哪些知识库 |
| 知识库关联ID列表 | knowledgeBaseIds | 面试会话关联的知识库ID列表（JSON数组字符串），出题和评估阶段用于RAG检索 |
| RAG降级标记 | knowledgeBaseDegraded | 出题/评估阶段因RAG检索失败而降级为纯LLM模式的标记，出题阶段对用户可见，评估阶段透明 |
| 题库 | Question Bank | 用户收藏的面试题目集合，支持标签分类、笔记和复用出题 |
| 题库题目 | Question Bank Item | 从面试中收藏的单道题目，包含题目原文、用户答案、AI评分、反馈、参考答案、标签和笔记 |
| 题库标签 | Question Bank Tag | 用户为题库题目添加的自定义标签，支持预设标签（待复习/已掌握/重点/易错）和自定义标签 |
| 个人笔记 | Question Note | 用户为收藏题目添加的个人笔记，支持 Markdown 格式，仅用户自己可见 |
| 混合出题 | Hybrid Question Generation | 面试出题时按比例混合"题库题目 + LLM 新题"的出题模式 |
| 从题库出题 | Question Bank Mode | 面试出题时仅从用户收藏的题库中随机抽取题目的出题模式 |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->
<!-- 来源：PRD-面试问题收藏与题库管理.md，导入日期：2026-08-07 -->

## 二、核心领域术语

| 术语 | 英文 | 定义 |
|------|------|------|
| RAG | Retrieval-Augmented Generation | 检索增强生成：从知识库检索相关内容，增强 LLM 回答质量 |
| Skill | Skill | 面试技术方向，定义了考察的知识领域范围 |
| 降级 | Fallback | 当 AI 服务或检索不可用时，回退到基础 LLM 出题模式 |
| 结构化输出 | Structured Output | 要求 LLM 按指定 JSON Schema 输出，确保格式可控 |
| Prompt 模板 | Prompt Template | 预设的提示词模板，通过占位符注入上下文 |
| 向量检索 | Vector Similarity Search | 基于向量余弦相似度的语义搜索 |
| 嵌入模型 | Embedding Model | 将文本转为固定维度向量的模型（如 text-embedding-v3） |
| 会话缓存 | Session Cache | 基于 Redis 的面试会话状态缓存 |
| 异步评估 | Async Evaluation | 通过 Redis Stream 异步处理面试评估，避免阻塞用户 |
| 限流 | Rate Limiting | 基于 AOP 注解的接口调用频率限制 |
| 题库 | Question Bank | 用户收藏的面试题目集合，支持标签分类、笔记和复用出题 |
| 收藏 | Bookmark / Collect | 用户在面试中或面试后将题目保存到个人题库的操作 |
| 题库标签 | Question Bank Tag | 用户为题库题目添加的分类标记，支持预设（待复习/已掌握/重点/易错）和自定义标签 |
| 混合出题 | Hybrid Question Generation | 面试出题时按比例混合"题库题目 + LLM 新题"的出题模式 |

---

## 三、面试方向分类

| Skill ID | 方向 | 说明 |
|----------|------|------|
| `java-backend` | Java 后端 | 默认方向，Java/Spring/微服务 |
| `frontend` | 前端 | React/Vue/JS/TS/CSS |
| `database` | 数据库 | MySQL/PostgreSQL/Redis/优化 |
| `algorithm` | 算法 | 数据结构与算法 |
| `system-design` | 系统设计 | 架构设计、分布式系统 |
| `devops` | DevOps | CI/CD/Docker/K8s |
| `ai-ml` | AI/ML | 机器学习、深度学习 |
| `mobile` | 移动端 | Android/iOS/Flutter |

---

## 四、面试难度等级

| 等级 | 英文 | 目标人群 |
|------|------|----------|
| 初级 | junior | 校招/0-1年经验 |
| 中级 | mid | 1-3年经验 |
| 高级 | senior | 3年+经验 |

---

## 五、异步任务类型

| 任务 | Stream Key | 生产者 | 消费者 |
|------|-----------|--------|--------|
| 简历分析 | `stream:resume:analyze` | AnalyzeStreamProducer | AnalyzeStreamConsumer |
| 面试评估 | `stream:interview:evaluate` | EvaluateStreamProducer | EvaluateStreamConsumer |
| 知识库向量化 | `stream:kb:vectorize` | VectorizeStreamProducer | VectorizeStreamConsumer |
| 语音面试评估 | `stream:voice:evaluate` | VoiceEvaluateStreamProducer | VoiceEvaluateStreamConsumer |

---

## 六、文件类型支持

| 类型 | 用途 |
|------|------|
| PDF | 简历、知识库文档 |
| DOCX | 简历、知识库文档 |
| TXT | 知识库文档 |
| Markdown | 知识库文档 |
| PNG/JPG | 简历图片（OCR 解析） |