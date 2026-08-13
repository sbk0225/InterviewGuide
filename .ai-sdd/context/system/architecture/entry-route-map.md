<!--
【文档说明】
承载内容：入口路由视角 — 页面、接口、网关和入口映射。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据生成。
证据来源：
  - 前端路由: frontend/src/App.tsx, frontend/src/constants/routes.ts
  - API 层: frontend/src/api/*.ts
  - 后端 Controller: app/.../controller/ (GitNexus Cypher)
  - 网关: frontend/vite.config.ts
-->
# 入口路由视角（Entry Route Map）

## 路由全景

```mermaid
graph TB
    subgraph BROWSER["浏览器"]
        URL["用户 URL / 导航"]
    end

    subgraph FRONTEND["前端路由（React Router）"]
        ROUTER["BrowserRouter\nApp.tsx"]
        LAYOUT["Layout 组件\n侧边栏导航"]
    end

    subgraph PAGES["页面组件（lazy loaded）"]
        UP["UploadPage\n/upload"]
        HP["HistoryPage\n/history"]
        RDP["ResumeDetailPage\n/history/:resumeId"]
        IHP["InterviewHubPage\n/interview-hub"]
        IHPG["InterviewHistoryPage\n/interviews"]
        IP["InterviewPage\n/interview[/:resumeId]"]
        VIP["VoiceInterviewPage\n/voice-interview"]
        VIEP["VoiceInterviewEvaluationPage\n/voice-interview/:sessionId/evaluation"]
        KBP["KnowledgeBaseManagePage\n/knowledgebase"]
        KBUP["KnowledgeBaseUploadPage\n/knowledgebase/upload"]
        KBQP["KnowledgeBaseQueryPage\n/knowledgebase/chat"]
        ISP["InterviewSchedulePage\n/interview-schedule"]
        SP["SettingsPage\n/settings"]
    end

    subgraph API["前端 API 层（axios）"]
        REQ["request.ts\naxios 实例\nbaseURL: /api"]
        INT["interview.ts\n/api/interview/*"]
        SKILL["skill.ts\n/api/interview/skills/*"]
        ISCH["interviewSchedule.ts\n/api/interview-schedule/*"]
        KB["knowledgebase.ts\n/api/knowledgebase/*"]
        RAG["ragChat.ts\n/api/knowledgebase/rag-chat/*"]
        RES["resume.ts\n/api/resume/*"]
        VI["voiceInterview.ts\n/api/voice-interview/*"]
        LLM["llmProvider.ts\n/api/llm-provider/*"]
        HIST["history.ts\n混合接口"]
    end

    subgraph VITE_PROXY["Vite 开发代理"]
        PROXY["/api → http://localhost:8080"]
    end

    subgraph BACKEND["后端 Controller"]
        IC["InterviewController\n/api/interview/sessions/*"]
        ISC["InterviewSkillController\n/api/interview/skills/*"]
        ISCHC["InterviewScheduleController\n/api/interview-schedule/*"]
        KBC["KnowledgeBaseController\n/api/knowledgebase/*"]
        RCC["RagChatController\n/api/knowledgebase/rag-chat/*"]
        RC["ResumeController\n/api/resume/*"]
        VIC["VoiceInterviewController\n/api/voice-interview/*"]
        LPC["LlmProviderController\n/api/llm-provider/*"]
        WSH["VoiceInterviewWebSocketHandler\nws://host/ws/voice-interview/*"]
    end

    URL --> ROUTER
    ROUTER --> LAYOUT
    LAYOUT --> PAGES

    PAGES -->|"HTTP 调用"| API
    API -->|"开发环境"| VITE_PROXY
    VITE_PROXY -->|"转发"| BACKEND
    VIP -->|"WebSocket"| WSH

    API -.->|"生产环境\n直接请求同域"| BACKEND
```

## 路由映射表

### 页面路由 → API 接口

| 页面路由 | 前端组件 | 调用的 API 模块 | 后端 Controller |
|---------|---------|----------------|----------------|
| `/upload` | UploadPage | `resume.ts` | ResumeController |
| `/history` | HistoryPage | `history.ts`, `resume.ts` | 混合 |
| `/history/:resumeId` | ResumeDetailPage | `resume.ts`, `history.ts` | 混合 |
| `/interview-hub` | InterviewHubPage | `skill.ts` | InterviewSkillController |
| `/interviews` | InterviewHistoryPage | `history.ts`, `interview.ts` | 混合 |
| `/interviews/:sessionId` | InterviewDetailPanel | `history.ts` | 混合 |
| `/interview[/:resumeId]` | InterviewPage | `interview.ts`, `skill.ts` | InterviewController, InterviewSkillController |
| `/voice-interview` | VoiceInterviewPage | `voiceInterview.ts`, `skill.ts` | VoiceInterviewController |
| `/voice-interview/:sessionId/evaluation` | VoiceInterviewEvaluationPage | `voiceInterview.ts` | VoiceInterviewController |
| `/knowledgebase` | KnowledgeBaseManagePage | `knowledgebase.ts` | KnowledgeBaseController |
| `/knowledgebase/upload` | KnowledgeBaseUploadPage | `knowledgebase.ts` | KnowledgeBaseController |
| `/knowledgebase/chat` | KnowledgeBaseQueryPage | `ragChat.ts` | RagChatController |
| `/interview-schedule` | InterviewSchedulePage | `interviewSchedule.ts` | InterviewScheduleController |
| `/settings` | SettingsPage | `llmProvider.ts` | LlmProviderController |

### API 路径映射

| HTTP 方法 + 路径 | 前端 API 函数 | 后端 Controller 方法 |
|-----------------|--------------|-------------------|
| GET /api/interview/sessions | interviewApi.listSessions | InterviewController |
| POST /api/interview/sessions | interviewApi.createSession | InterviewController |
| GET /api/interview/sessions/:id | interviewApi.getSession | InterviewController |
| GET /api/interview/sessions/:id/question | interviewApi.getCurrentQuestion | InterviewController |
| POST /api/interview/sessions/:id/answers | interviewApi.submitAnswer | InterviewController |
| GET /api/interview/sessions/:id/report | interviewApi.getReport | InterviewController |
| GET /api/interview/skills | skillApi.* | InterviewSkillController |
| POST /api/voice-interview/sessions | voiceInterviewApi.createSession | VoiceInterviewController |
| GET /api/voice-interview/sessions/:id | voiceInterviewApi.getSession | VoiceInterviewController |
| POST /api/voice-interview/sessions/:id/end | voiceInterviewApi.endSession | VoiceInterviewController |
| GET /api/voice-interview/sessions/:id/evaluation | voiceInterviewApi.getEvaluation | VoiceInterviewController |
| POST /api/voice-interview/sessions/:id/evaluation | voiceInterviewApi.generateEvaluation | VoiceInterviewController |
| POST /api/knowledgebase/upload | knowledgebaseApi.* | KnowledgeBaseController |
| POST /api/knowledgebase/rag-chat/stream | ragChatApi.* | RagChatController |
| POST /api/resume/upload | resumeApi.* | ResumeController |
| POST /api/llm-provider/test | llmProviderApi.* | LlmProviderController |
| WebSocket /ws/voice-interview/{sessionId} | VoiceInterviewWebSocket | VoiceInterviewWebSocketHandler |

## 网关代理配置

| 环境 | 网关方式 | 配置 |
|------|---------|------|
| 开发环境 | Vite dev proxy | `vite.config.ts`: `/api → http://localhost:8080`, `changeOrigin: true` |
| 生产环境 | 同域部署或反向代理 | 前端请求 `/api/*` 由反向代理（Nginx 等）转发到后端 |

## 无独立网关说明

本项目**无独立网关服务**。开发环境通过 Vite 开发服务器代理转发，生产环境由反向代理（Nginx 等）处理。前端请求路径统一为 `/api/*`，后端暴露同一路径。

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 前端路由完整性 | 14 个路由路径覆盖所有功能页面（含嵌套路由） |
| API 后端映射 | 8 个 Controller 对应 7 个前端 API 模块 |
| 网关配置 | 仅开发环境 Vite proxy，生产环境无独立网关 |
| 无动态路由 | 路由在 App.tsx 中静态声明，无运行时注册 |
| 端点映射完整 | 关键 API 端点已列出，证据来自前端 `api/*.ts` 和后端 Controller 源码 |