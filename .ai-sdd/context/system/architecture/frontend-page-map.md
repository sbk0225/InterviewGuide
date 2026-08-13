<!--
【文档说明】
承载内容：前端页面视角 — 页面层级、组件树、状态管理。
生成方式：由 code-arch-scan 技能基于 GitNexus 和文件扫描证据生成。
证据来源：
  - 路由: frontend/src/App.tsx, frontend/src/constants/routes.ts
  - 页面组件: frontend/src/pages/*/
  - API 调用: frontend/src/api/*.ts
  - 构建: frontend/vite.config.ts, frontend/package.json
-->
# 前端页面视角（Frontend Page Map）

## 页面结构

```mermaid
graph TB
    subgraph LAYOUT["Layout 组件"]
        SIDEBAR["侧边栏导航\nNavBar"]
        CONTENT["内容区域"]
    end

    subgraph PAGES["页面组件"]
        UP["UploadPage\n/upload\n简历上传"]
        HP["HistoryPage\n/history\n简历库列表"]
        RDP["ResumeDetailPage\n/history/:resumeId\n简历详情"]
        IHP["InterviewHubPage\n/interview-hub\n面试中心"]
        IHPG["InterviewHistoryPage\n/interviews\n面试记录"]
        IDP["InterviewDetailPanel\n/interviews/:sessionId\n面试详情报告"]
        IP["InterviewPage\n/interview[/:resumeId]\n文字面试"]
        VIP["VoiceInterviewPage\n/voice-interview\n语音面试"]
        VIEP["VoiceInterviewEvaluationPage\n/voice-interview/:sessionId/evaluation\n语音面试评估"]
        KBP["KnowledgeBaseManagePage\n/knowledgebase\n知识库管理"]
        KBUP["KnowledgeBaseUploadPage\n/knowledgebase/upload\n知识库上传"]
        KBQP["KnowledgeBaseQueryPage\n/knowledgebase/chat\n问答助手"]
        ISP["InterviewSchedulePage\n/interview-schedule\n面试日程"]
        SP["SettingsPage\n/settings\n系统设置"]
    end

    subgraph API_LAYER["API 层"]
        REQ["request.ts\naxios 实例\nbaseURL: /api"]
        APIS["8 个 API 模块\n（见 entry-route-map）"]
        WS["VoiceInterviewWebSocket\n/ws/voice-interview/*"]
    end

    subgraph SHARED["共享组件"]
        COMP["通用组件库\nloading/error/empty 态"]
        STORE["状态管理\nuseState / props"]
    end

    LAYOUT --> PAGES
    PAGES --> API_LAYER
    PAGES --> SHARED
```

## 页面路由树

```
<BrowserRouter>
  ├── <Layout>（侧边栏导航 + 内容区）
  │   ├── index → <Navigate to="/history">（默认跳转）
  │   ├── /upload → <UploadPage>（简历上传）
  │   ├── /history → <HistoryPage>（简历库列表）
  │   ├── /history/:resumeId → <ResumeDetailPage>（简历详情）
  │   ├── /interview-hub → <InterviewHubPage>（面试中心）
  │   ├── /interviews → <InterviewHistoryPage>（面试记录列表）
  │   ├── /interviews/:sessionId → <InterviewDetailPanel>（面试详情报告）
  │   ├── /interview → <InterviewPage>（文字面试通用入口）
  │   ├── /interview/:resumeId → <InterviewPage>（文字面试带简历）
  │   ├── /voice-interview → <VoiceInterviewPage>（语音面试）
  │   ├── /voice-interview/:sessionId/evaluation → <VoiceInterviewEvaluationPage>（评估）
  │   ├── /knowledgebase → <KnowledgeBaseManagePage>（知识库管理）
  │   ├── /knowledgebase/upload → <KnowledgeBaseUploadPage>（知识库上传）
  │   ├── /knowledgebase/chat → <KnowledgeBaseQueryPage>（问答助手）
  │   ├── /interview-schedule → <InterviewSchedulePage>（面试日程）
  │   └── /settings → <SettingsPage>（系统设置）
```

## 页面功能说明

| 页面 | 功能 | 关键交互 | 后端 API |
|------|------|---------|---------|
| UploadPage | 简历上传 | 文件选择、上传按钮、进度反馈 | ResumeController |
| HistoryPage | 简历库列表 | 列表展示、搜索筛选、跳转详情 | ResumeController |
| ResumeDetailPage | 简历详情展示 | 简历内容渲染、评估报告 | ResumeController |
| InterviewHubPage | 面试中心入口 | 选择技能、配置面试参数、启动面试 | InterviewSkillController |
| InterviewHistoryPage | 面试记录列表 | 历史会话列表、状态筛选、跳转详情 | InterviewController |
| InterviewDetailPanel | 面试详情报告 | 问答记录、评估结果展示 | 混合 |
| InterviewPage | 文字面试 | 逐题作答、流式回答展示、实时反馈 | InterviewController |
| VoiceInterviewPage | 语音面试 | 麦克风录音、音频流发送、语音播放、字幕 | VoiceInterviewController + WebSocket |
| VoiceInterviewEvaluationPage | 语音面试评估 | 评估报告展示 | VoiceInterviewController |
| KnowledgeBaseManagePage | 知识库管理 | 文档列表、上传、删除、搜索 | KnowledgeBaseController |
| KnowledgeBaseUploadPage | 知识库上传 | 文件选择、上传、解析状态 | KnowledgeBaseController |
| KnowledgeBaseQueryPage | 问答助手 | 对话式查询、流式回答、历史记录 | RagChatController |
| InterviewSchedulePage | 面试日程 | 日历视图、排期列表 | InterviewScheduleController |
| SettingsPage | 系统设置 | LLM 提供商配置、API Key 管理 | LlmProviderController |

## 技术栈特征

| 特征 | 说明 |
|------|------|
| 路由方式 | 客户端路由（React Router 7 BrowserRouter），所有页面懒加载 |
| 状态管理 | 无全局状态管理库（无 Redux/Zustand），使用 React 内置 useState 和 props 传递 |
| HTTP 通信 | axios 统一封装，`request.ts` 处理响应拦截（code/message/data 统一格式） |
| 实时通信 | WebSocket 用于语音面试（`VoiceInterviewWebSocket` 类管理连接） |
| 构建工具 | Vite 5 + TypeScript 5.6 + Tailwind CSS 4 |
| 页面加载 | 所有页面组件使用 `React.lazy()` 懒加载 |
| 语音处理 | 使用 `onnxruntime-web` 进行浏览器端语音活动检测（VAD） |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 页面覆盖率 | 14 个路由路径，13 个页面组件（含嵌套路由） |
| 路由完整性 | 所有路由在 `App.tsx` 中静态声明 |
| API 映射 | 8 个后端 Controller 对应 7 个前端 API 模块 |
| 状态管理 | 无全局状态管理，使用 React 内置状态 |
| 证据完整性 | 页面组件和路由均从 `frontend/src/` 文件扫描确认 |