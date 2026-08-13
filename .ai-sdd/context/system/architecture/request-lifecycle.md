<!--
【文档说明】
承载内容：请求生命周期视角 — 从入口到服务/数据的端到端链路。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据生成。
证据来源：
  - GitNexus 执行流: proc_244_interview, proc_247_generateevaluation, proc_0_queryknowledgebasest 等
  - 前端: frontend/src/api/*.ts, frontend/src/pages/*.tsx
  - 后端: app/.../controller/, .../service/, .../repository/
-->
# 请求生命周期视角（Request Lifecycle）

## 典型请求链路

### 1. 文字面试：创建会话

```mermaid
sequenceDiagram
    participant USER as 用户
    participant FE as 前端页面（InterviewPage）
    participant API as API 层（interview.ts）
    participant CTRL as InterviewController
    participant SVC as InterviewSessionService
    participant AI as LlmProviderRegistry（DashScope 大模型）
    participant DB as PostgreSQL

    USER->>FE: 配置面试参数，点击"开始面试"
    FE->>API: interviewApi.createSession(req)
    API->>CTRL: POST /api/interview/sessions
    CTRL->>SVC: createSession(request)
    SVC->>AI: getChatClient(providerId).prompt().call()
    AI-->>SVC: 返回生成的面试问题
    SVC->>DB: 保存 InterviewSessionEntity
    DB-->>SVC: 返回持久化结果
    SVC-->>CTRL: 返回 InterviewSession DTO
    CTRL-->>API: HTTP 200 + session 数据
    API-->>FE: 返回 session 对象
    FE-->>USER: 显示第一道面试题
```

**证据：** `proc_244_interview`（GitNexus 执行流），`InterviewController.java`, `InterviewSessionService.java`, `interviewApi.createSession()`

### 2. 知识库 RAG 查询

```mermaid
sequenceDiagram
    participant USER as 用户
    participant FE as 前端（KnowledgeBaseQueryPage）
    participant API as API 层（ragChat.ts）
    participant CTRL as RagChatController
    participant SVC as RagChatSessionService
    participant VEC as KnowledgeBaseVectorService
    participant EMB as LlmProviderRegistry（Embedding 模型）
    participant PG as PostgreSQL（pgvector）
    participant LLM as LlmProviderRegistry（Chat 模型）

    USER->>FE: 输入问题
    FE->>API: ragChatApi.sendMessage(question)
    API->>CTRL: POST /api/knowledgebase/rag-chat/stream
    CTRL->>SVC: answerQuestionStream(request)
    SVC->>EMB: getEmbeddingModel().embed(question)
    EMB-->>SVC: 返回问题向量
    SVC->>VEC: 向量相似度搜索
    VEC->>PG: pgvector 余弦相似度查询
    PG-->>VEC: 返回 Top-K 相关文档片
    VEC-->>SVC: 返回检索结果
    SVC->>LLM: 构建 Prompt + 上下文 → stream()
    LLM-->>SVC: 流式返回 AI 回答
    SVC-->>CTRL: SSE 流式响应
    CTRL-->>API: 流式输出
    API-->>FE: 逐块渲染回答
    FE-->>USER: 显示回答
```

**证据：** `proc_0_queryknowledgebasest`（GitNexus 执行流，10 步调用链），`RagChatController.java`, `RagChatSessionService.java`, `KnowledgeBaseVectorService.java`

### 3. 语音面试（WebSocket 实时通信）

```mermaid
sequenceDiagram
    participant USER as 用户
    participant FE as 前端（VoiceInterviewPage）
    participant WS as VoiceInterviewWebSocketHandler
    participant SVC as VoiceInterviewService
    participant ASR as QwenAsrService（DashScope ASR）
    participant LLM as LlmProviderRegistry（Chat 模型）
    participant TTS as QwenTtsService（DashScope TTS）
    participant DB as PostgreSQL

    USER->>FE: 开始语音面试
    FE->>WS: WebSocket 连接 /ws/voice-interview/{sessionId}
    USER->>FE: 说话（麦克风）
    FE->>WS: 发送 audio_chunk（Base64 WAV）
    WS->>ASR: 语音识别（DashScope ASR API）
    ASR-->>WS: 返回识别文本
    WS->>LLM: 构建对话上下文 → stream()
    LLM-->>WS: 流式返回 AI 回答
    WS->>TTS: 文本转语音（DashScope TTS API）
    TTS-->>WS: 返回音频数据
    WS->>FE: 发送 audio + subtitle 消息
    FE-->>USER: 播放语音 + 显示字幕
    WS->>DB: 持久化消息记录
```

**证据：** `VoiceInterviewWebSocketHandler.java`（889 行，包含 `@Scheduled` 心跳 + 完整 ASR/TTS/LLM 编排），`VoiceInterviewService.java`, `QwenAsrService.java`, `QwenTtsService.java`

### 4. 面试评估（异步生成）

```mermaid
sequenceDiagram
    participant USER as 用户
    participant FE as 前端
    participant CTRL as VoiceInterviewController
    participant SVC as VoiceInterviewEvaluationService
    participant LLM as LlmProviderRegistry（Chat 模型）
    participant DB as PostgreSQL

    USER->>FE: 结束面试，请求评估
    FE->>CTRL: POST /api/voice-interview/sessions/{id}/evaluation
    CTRL->>SVC: generateEvaluation(sessionId)
    SVC->>DB: 查询会话消息记录
    DB-->>SVC: 返回消息列表
    SVC->>LLM: 构建评估 Prompt → call()
    LLM-->>SVC: 返回评估结果 JSON
    SVC->>DB: 保存 VoiceInterviewEvaluationEntity
    DB-->>SVC: 持久化成功
    SVC-->>CTRL: 返回 EvaluationStatusResponse
    CTRL-->>FE: 返回评估状态
    FE->>CTRL: 轮询 GET /api/voice-interview/sessions/{id}/evaluation
    CTRL-->>FE: 返回评估结果
    FE-->>USER: 显示评估报告
```

**证据：** `proc_247_generateevaluation`（GitNexus 执行流），`VoiceInterviewEvaluationService.java`, `VoiceInterviewController.java`

## 通用请求链路（占位模板）

```mermaid
flowchart LR
    FE["前端页面"] -->|"HTTP / WebSocket"| API["API 层（axios）"]
    API -->|"Vite proxy / 反向代理"| CTRL["Controller"]
    CTRL -->|"调用"| SVC["Service"]
    SVC -->|"JPA"| REPO["Repository"]
    REPO -->|"SQL"| DB[("PostgreSQL")]
    SVC -->|"AI 调用"| LLM["LlmProviderRegistry"]
    SVC -->|"缓存"| CACHE[("Redis")]
    SVC -->|"文件操作"| FS["FileStorageService"]
```

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 端到端链路数 | 4 条已验证链路（文字面试、RAG 查询、语音面试、异步评估） |
| 链路覆盖度 | 覆盖核心业务场景（面试、知识库、语音、评估） |
| 证据完整性 | 每条链路均标注 GitNexus 执行流和关键源码类 |
| MISSING 链路 | 简历上传/评分、排期管理、LLM 设置等链路未展开（可通过 `--depth` 参数下钻） |