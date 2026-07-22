<!--
【文档说明】
承载内容：AI面试平台业务规则与核验体系。
适用范围：specs/design 阶段用于需求理解；tasks/apply 阶段用于校准业务语义。
填充指引：由实际代码枚举、异常处理和业务逻辑补充。
加载建议：命中业务规则、校验或异常处理时加载。
-->
# AI 面试平台 — 业务规则与核验体系

---

## 一、规则清单

| 规则编号 | 规则名称 | 校验内容 | 触发时机 | 失败处理 | 证据 |
|----------|----------|----------|----------|----------|------|
| R001 | 文件类型校验 | 简历/知识库上传仅支持 PDF/DOCX/TXT/MD | 文件上传时 | 返回 ErrorCode.RESUME_FILE_TYPE_NOT_SUPPORTED | FileValidationService |
| R002 | 文件大小限制 | 上传文件不超过配置的最大值 | 文件上传时 | 返回"文件大小超过限制" | MaxUploadSizeExceededException |
| R003 | 文件去重 | 基于 SHA-256 哈希检测重复文件 | 上传时 | 返回 ErrorCode.RESUME_DUPLICATE | FileHashService |
| R004 | 面试会话唯一性 | 同一简历 ID 最多一个未完成会话 | 创建面试时 | 返回现有未完成会话 | InterviewSessionService.createSession |
| R005 | 限流-全局限流 | 全局请求频率限制（如出题/评估接口） | 每次请求 | 返回 RateLimitExceededException | @RateLimit 注解 |
| R006 | 限流-IP 限流 | 单 IP 请求频率限制 | 每次请求 | 返回 RateLimitExceededException | @RateLimit 注解 |
| R007 | API Key 加密存储 | LLM 提供商的 API Key 必须加密存储 | 保存/更新时 | 内部错误 | ApiKeyEncryptionService |
| R008 | Prompt 安全清洗 | 用户输入中的敏感词过滤 | 构造 LLM Prompt 前 | 替换为安全占位符 | PromptSanitizer |
| R009 | 向量化状态管理 | 知识库向量化完成前不可查询 | RAG 查询时 | 返回错误提示 | VectorStatus 枚举 |
| R010 | AI 服务降级 | AI 服务不可用时返回友好提示 | AI 调用时 | 返回 ErrorCode.AI_SERVICE_UNAVAILABLE | GlobalExceptionHandler |
| R011 | 知识库可选/向后兼容 | knowledgeBaseIds 为空时完全沿用现有纯 LLM 出题逻辑 | 创建面试/出题时 | 无影响，跳过 RAG 检索 | InterviewQuestionService |
| R012 | RAG检索超时降级 | 知识库检索超时 5s 后自动降级为纯 LLM 模式 | 出题/评估时检索 | 出题阶段展示提示，评估阶段透明 | CompletableFuture.orTimeout(5s) |
| R013 | 相似度阈值过滤 | 检索结果相似度需 >= 0.5，低于该值丢弃 | 检索返回后 | 全部低于阈值时降级为纯 LLM | RagSearchProperties.similarityThreshold |
| R014 | 仅已向量化完成的知识库可选 | 创建面试时仅 vectorizeStatus=COMPLETED 的知识库可被选择 | 创建面试时 | 未完成向量化的不展示 | 前端知识库列表过滤 |
| R015 | 评估阶段降级透明 | 评估阶段 RAG 检索失败时静默降级，不展示提示 | 评估阶段检索 | 评估报告仍正常生成 | UnifiedEvaluationService |
| R016 | 文字/语音面试共用RAG | 文字面试和语音面试共用同一套 RAG 检索与降级逻辑 | 出题/评估时 | 语音面试自动受益 | VoiceInterviewService -> InterviewQuestionService |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->

## 二、面试状态转换规则

| 对象 | 当前状态 | 目标状态 | 前置条件 | 副作用 |
|------|----------|----------|----------|--------|
| 面试会话 | IN_PROGRESS | COMPLETED | 所有题目已作答 | 触发评估任务 |
| 面试会话 | IN_PROGRESS | EXPIRED | 超过配置的有效期 | 标记为过期，不可继续作答 |
| 面试会话 | COMPLETED | - | 终态 | 不可再修改 |

---

## 三、向化状态转换

| 状态 | 含义 | 可转换到 |
|------|------|----------|
| NOT_STARTED | 未开始向量化 | VECTORIZING |
| VECTORIZING | 向量化进行中 | COMPLETED / FAILED |
| COMPLETED | 向量化完成 | -（终态，可查询） |
| FAILED | 向量化失败 | NOT_STARTED（可重试） |

---

## 四、校验规则速查

### 4.1 入参规则

| 参数 | 规则 | 位置 |
|------|------|------|
| skillId | 必须在 InterviewSkillService 支持的 skill 列表中 | Controller 层 |
| difficulty | 枚举值：junior / mid / senior | Controller 层 |
| questionCount | 1-20 之间 | Service 层 |
| knowledgeBaseIds | 可选，每个 ID 必须有效 | Service 层 |

### 4.2 降级规则

| 场景 | 降级策略 |
|------|----------|
| AI 服务超时（5s） | 返回通用错误提示，不阻塞用户 |
| AI 服务不可用 | 返回 ErrorCode.AI_SERVICE_UNAVAILABLE |
| 向量检索超时 | 降级为纯 LLM 出题（不注入知识库内容） |
| 向量检索结果为空 | 降级为纯 LLM 出题 |
| 向量检索相似度 < 0.5 | 丢弃结果，降级为纯 LLM 出题 |
| 评估阶段向量检索超时 | 静默降级，不展示提示，评估报告正常生成 |
| 评估阶段向量检索结果为空 | 静默降级，不展示提示 |
| 评估阶段知识库已删除 | 跳过检索，降级为纯 LLM 评估 |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->