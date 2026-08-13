<!--
【文档说明】
承载内容：AI面试平台核心业务流程描述。
适用范围：design/specs 阶段用于理解业务上下文。
填充指引：由实际代码流程和业务需求补充。
加载建议：命中业务流程相关问题时加载。
-->
# AI 面试平台 — 业务流程描述

---

## 一、文字模拟面试流程

```
用户进入面试页 → 选择 Skill 方向 + 难度 → [可选]选择简历/JD
    → 点击"开始面试"
    → 系统创建面试会话（InterviewSessionService.createSession）
    → InterviewQuestionService 生成题目
        ├── 无简历：纯 Skill 方向出题
        └── 有简历：简历题 60% + 方向题 40%
    → 返回题目列表给前端
    → [新增] 若选择了知识库：
        ├── KnowledgeBaseVectorService.similaritySearch() 检索相关文档
        ├── 检索结果注入 LLM Prompt
        └── 检索失败/超时/低相似度 → 降级为纯 LLM 出题
    → 用户逐题作答
    → 每道题提交后：AnswerEvaluationService 实时评估（评分 + 反馈）
    → 全部答完后：提交评估任务到 Redis Stream
    → EvaluateStreamConsumer 异步生成综合评估报告
    → 用户查看评估报告（含总分、优势、改进建议）
```

---

## 二、语音面试流程

```
用户进入语音面试页 → 选择 Skill 方向 + 难度
    → 创建语音面试会话（VoiceInterviewService.createSession）
    → 建立 WebSocket 连接
    → 系统出题 + TTS 语音播报
    → 用户语音回答 → ASR 转文字
    → 实时字幕显示（WebSocket 推送）
    → 评估阶段：提交到 Redis Stream 异步处理
    → 生成评估报告（含发音、流畅度、内容评分）
```

---

## 三、知识库 RAG 流程

```
用户上传文档（PDF/DOCX/TXT/MD）
    → FileStorageService 写入 RustFS (S3)
    → 用户点击"向量化"
    → VectorizeStreamProducer 发送任务到 Redis Stream
    → VectorizeStreamConsumer 异步处理：
        ├── DocumentParseService 解析文档内容
        ├── TextCleaningService 清洗文本
        ├── 分块（Chunking）
        └── EmbeddingModel 向量化 → 存入 PgVectorStore
    → 向量化完成后，用户可进行 RAG 查询
    → KnowledgeBaseQueryService 接收查询
    → KnowledgeBaseVectorService.similaritySearch() 检索相关文档
    → 检索结果注入 LLM Prompt → 生成增强回答（SSE 流式返回）
```

---

## 四、简历分析流程

```
用户上传简历（PDF/DOCX）
    → FileStorageService 写入 RustFS
    → ResumeParseService 解析文档内容
    → AnalyzeStreamProducer 发送分析任务到 Redis Stream
    → AnalyzeStreamConsumer 异步处理：
        ├── LLM 分析简历内容
        ├── 生成评分、优缺点、匹配度
        └── 持久化到 resume_analyses 表
    → 前端轮询或 SSE 获取分析结果
```

---

## 五、面试日程管理流程

```
用户输入面试日程文本（自然语言或结构化）
    → InterviewScheduleController 接收请求
    → InterviewParseService 调用 LLM 解析日程
    → 提取：日期、时间、公司、职位、面试形式
    → InterviewScheduleService 持久化
    → InterviewScheduleStatusUpdater 定时更新日程状态
    → 前端日历视图展示
```

---

## 六、LLM 提供商管理流程

```
管理员打开设置页
    → LlmProviderController 列出已有提供商
    → 新增提供商：
        ├── 填写 API Key、Base URL、模型名
        ├── ApiKeyEncryptionService 加密存储 API Key
        └── LlmProviderBootstrapService 启动时自动注册
    → 设置默认提供商
    → LlmProviderRegistry 动态管理 ChatClient 缓存
    → 面试/知识库/简历等模块通过 Registry 获取 ChatClient
```

---

## 七、题目收藏流程

```mermaid
flowchart TD
    A([用户在面试中]) --> B[作答当前题目]
    B --> C[AI 评估并展示结果]
    C --> D{题目是否值得收藏?}
    D -->|是| E[点击"收藏"按钮]
    D -->|否| F[继续下一题]
    E --> G[弹窗：选择标签 / 添加笔记]
    G --> H[收藏成功]
    H --> I[题目出现在"个人题库"中]
    I --> F
    F --> J[面试结束]
    J --> K[面试报告页也可收藏]
```

**触发条件**：
- 文字面试：每道题评估完成后，在题目展示区域增加"收藏"按钮
- 语音面试：面试结束后，在评估报告中增加"收藏"入口
- 面试历史：在面试详情页，每道题均可单独收藏

**收藏内容**：题目原文、题目分类、用户答案、AI 评分、AI 反馈、参考答案自动保留；用户可手动添加标签和笔记

---

## 八、题库管理流程

```mermaid
flowchart TD
    A([用户进入"我的题库"]) --> B[展示所有收藏题目]
    B --> C[支持搜索/筛选/排序]
    C --> D[查看题目详情]
    D --> E[编辑标签/笔记]
    D --> F[取消收藏]
    D --> G[跳转到原始面试记录]
    B --> H[按标签筛选]
    B --> I[按技能分类筛选]
```

**功能**：
- 按分类筛选（MySQL、Redis、Java、Spring 等）
- 按标签筛选（待复习、已掌握、重点等）
- 按关键词搜索题目内容
- 按收藏时间排序（正序/倒序）
- 按 AI 评分区间筛选

---

## 九、从题库出题 / 混合出题流程

```mermaid
flowchart TD
    A([用户在面试配置弹窗]) --> B[选择出题模式]
    B --> C{选择哪种模式?}
    C -->|纯 LLM 出题| D[现有逻辑，不变]
    C -->|从题库出题| E[用户选择标签/范围筛选]
    C -->|混合出题| F[用户选择比例和标签]
    E --> G[从收藏题目中随机抽取]
    F --> H[按比例: 部分从题库抽 + 部分 LLM 新生成]
    G --> I[进入面试]
    H --> I
```

**逻辑**：
- 题库中没有足够题目时，自动降级为纯 LLM 出题
- 混合出题时，题库题目和 LLM 新题交替出现
- 题库中的题目被抽出后，保留在题库中（可重复出题）

<!-- 来源：PRD-面试问题收藏与题库管理.md，导入日期：2026-08-07 -->