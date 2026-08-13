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
| R017 | 收藏题目来源可追溯 | 收藏的题目必须保留来源面试会话 ID，可从题库跳转到原始面试记录 | 收藏时 | 源会话删除时级联删除对应收藏 | question_bank.session_id FK |
| R018 | 题库出题降级 | 题库中没有足够题目时，自动降级为纯 LLM 出题 | 创建面试时 | 无提示，静默降级 | 面试配置弹窗逻辑 |
| R019 | 题库题目可重复出题 | 题库中的题目被抽出后仍保留在题库中，可重复出题 | 出题时 | 不影响题库中题目状态 | 出题逻辑 |
| R020 | 笔记内容面试不可见 | 用户为收藏题目添加的个人笔记在面试时不可见，仅用户自己可在题库页查看 | 面试出题时 | 笔记内容不进入题目展示 | 题库管理逻辑 |
| R021 | 收藏保留 AI 评分 | 收藏时自动保留 AI 评分，用户可按评分区间筛选 | 收藏时 | 评分随收藏内容持久化 | question_bank.ai_score |
| R022 | 标签数量上限 | 单题标签数量不超过 10 个 | 添加标签时 | 提示"标签数量已达上限" | 前端校验 + 后端校验 |
| R023 | 预设标签种子数据 | 系统初始化时自动创建预设标签：待复习、已掌握、重点、易错 | 首次部署/用户注册时 | 用户可删除预设标签 | 初始化脚本 |
| R024 | 自定义标签颜色 | 自定义标签支持十六进制颜色，默认颜色 #6366f1 | 创建标签时 | 使用默认颜色 | question_bank_tags.color |
| R025 | 预设标签保护 | `is_preset=true` 的预设标签**不可重命名、不可删除** | 重命名/删除预设标签时 | 返回 `BAD_REQUEST` | QuestionBankTagService |
| R026 | 标签批量同步 | 标签重命名/合并/删除时需批量更新 `question_bank.tags` 数组（`array_replace`/`array_remove`）；合并后删除源标签，删除标签时从数组移除该值 | 标签变更时 | 随标签操作同步 | QuestionBankTagService |
| R027 | 收藏幂等 | 同一 `session_id + question` 重复收藏更新原条目（保留题目/评分，更新 tags/note/updated_at），接口幂等 | 重复收藏时 | 更新原条目而非新增 | QuestionBankService |
| R028 | 笔记长度上限 | 笔记 ≤ 10000 字符，后端校验 | 保存笔记时 | 超长返回 `BAD_REQUEST` | QuestionBankService |
| R029 | 用户来源 | `user_id` 从登录用户上下文获取，接口不显式传参；Controller 从请求头 `X-User-Id` 读取（缺失/非法回退 `0L`） | 所有题库接口 | 回退默认用户 | QuestionBankController.currentUserId |

<!-- 来源：harvest-2026-07-22.md，导入日期：2026-07-22 -->
<!-- 来源：PRD-面试问题收藏与题库管理.md，导入日期：2026-08-07 -->
<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->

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