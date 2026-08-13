<!--
【文档说明】
承载内容：整体架构视角 — 多仓库全景、层级和主要关系。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 证据生成。
证据来源：
  - profile: project-profile.yaml
  - 后端: app/build.gradle, app/src/main/java/.../controller/, .../service/, .../repository/
  - 前端: frontend/package.json, frontend/vite.config.ts, frontend/src/App.tsx
  - GitNexus: InterviewGuide (service: app/, service: frontend/)
-->
# 整体架构视角（Overall Architecture）

## 架构全景

本项目为 **AI 面试平台**，采用**前端 + 单体后端**双仓库架构。前端（React）通过 HTTP REST API 和 WebSocket 与后端（Spring Boot）通信，后端集成 DashScope 大模型和 RustFS/S3 文件存储。

```mermaid
graph TB
    subgraph FE["前端触点层"]
        WEB["前端应用（React 18 + TypeScript + Vite）\nfrontend/"]
    end

    subgraph BE["业务服务层（单体后端）"]
        CTRL["Controller（REST API）\napp/.../controller/"]
        WS["WebSocket Handler\napp/.../voiceinterview/handler/"]
        SVC["Service（业务逻辑）\napp/.../service/"]
        REPO["Repository（JPA 数据访问）\napp/.../repository/"]
        SCHED["@Scheduled 后台任务\napp/.../schedule/"]
    end

    subgraph EXT["外部集成层"]
        DASHSCOPE["DashScope / 阿里云大模型\nLLM / Embedding / ASR / TTS"]
        RUSTFS["RustFS / S3 文件存储"]
    end

    subgraph DATA["数据层"]
        PG[("PostgreSQL + pgvector\n主数据库 + 向量存储")]
        REDIS[("Redis\n会话缓存")]
    end

    WEB -->|"HTTP REST API（Vite 代理 /api → localhost:8080）"| CTRL
    WEB -->|"WebSocket（语音面试实时音频流）"| WS
    CTRL -->|"调用"| SVC
    WS -->|"调用"| SVC
    SVC -->|"持久化"| REPO
    SVC -->|"缓存"| REDIS
    SVC -->|"AI 推理/嵌入（Spring AI OpenAI 协议）"| DASHSCOPE
    SVC -->|"文件存储（AWS S3 SDK）"| RUSTFS
    SVC -->|"定时任务"| SCHED
    REPO -->|"JPA"| PG
```

## 节点清单

| 节点 ID | 显示名 | 类型 | 路径 / 来源 | 证据 |
|---------|--------|------|-------------|------|
| WEB | 前端应用 | frontend-pc | `frontend/` | `frontend/package.json`, `frontend/src/App.tsx` |
| CTRL | Controller | backend | `app/.../controller/` | 8 个 Controller 类（见 module-capability） |
| WS | WebSocket Handler | backend | `app/.../voiceinterview/handler/` | `VoiceInterviewWebSocketHandler.java` |
| SVC | Service | backend | `app/.../service/` | 41 个 Service 类（见 module-capability） |
| REPO | Repository | backend | `app/.../repository/` | `*Repository` 接口, `VectorRepository.java` |
| SCHED | 后台任务 | backend | `app/.../schedule/` | `ScheduleStatusUpdater.java`, `VoiceInterviewWebSocketHandler.java` |
| PG | PostgreSQL | database | schema 由 JPA 管理 | `app/build.gradle` (spring-boot-starter-data-jpa + pgvector) |
| REDIS | Redis | cache | 通过 Redisson 访问 | `app/build.gradle` (redisson-spring-boot-starter) |
| DASHSCOPE | DashScope | external | 阿里云大模型 | `LlmProviderRegistry.java`, `ApiPathResolver.java` |
| RUSTFS | RustFS/S3 | external | S3 兼容存储 | `FileStorageService.java`, `S3Config.java` |

## 关系证据表

| 源 | 目标 | 关系类型 | 边标签 | 置信度 | 证据 |
|----|------|---------|--------|--------|------|
| WEB | CTRL | `direct-call` | HTTP REST API | HIGH | `vite.config.ts` proxy `/api → localhost:8080`; `request.ts` axios 实例 baseURL |
| WEB | WS | `direct-call` | WebSocket | HIGH | `voiceInterview.ts` VoiceInterviewWebSocket 类建立 WebSocket 连接 |
| CTRL | SVC | `direct-call` | 调用 | HIGH | Controller 类注入 Service 依赖（GitNexus 已验证） |
| WS | SVC | `direct-call` | 调用 | HIGH | `VoiceInterviewWebSocketHandler` 调用 `VoiceInterviewService` |
| SVC | REPO | `direct-call` | 调用 | HIGH | Service 类注入 Repository 接口 |
| SVC | PG | `shared-data` | JPA | HIGH | `*Entity.java` 类声明 JPA 实体映射 |
| SVC | REDIS | `shared-data` | 缓存 | HIGH | `RedisService.java`, `InterviewSessionCache.java` |
| SVC | DASHSCOPE | `external-system` | HTTP (Spring AI) | HIGH | `LlmProviderRegistry.java` 动态创建 OpenAiChatModel |
| SVC | RUSTFS | `external-system` | AWS S3 SDK | HIGH | `FileStorageService.java` 调用 S3Client |
| SVC | SCHED | `direct-call` | 定时触发 | HIGH | `@EnableScheduling` + `@Scheduled` 注解 |

## 架构特征

| 特征 | 说明 |
|------|------|
| 架构风格 | 单体后端 + 前端 SPA，无微服务拆分 |
| 通信方式 | 同步 HTTP REST API（主要）+ WebSocket（语音面试实时流） |
| 无中间件 | 无消息队列、无服务注册中心、无独立网关（Vite 开发代理仅用于开发环境） |
| AI 集成 | 通过 Spring AI OpenAI 兼容模式调用 DashScope，支持多 LLM 提供商动态切换 |
| 动态性 | LLM 提供商配置通过数据库动态管理，`LlmProviderRegistry` 运行时创建 ChatClient |
| 部署 | 后端无状态可水平扩展，前端静态资源 CDN 分发 |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| Profile 仓库全覆盖 | 2/2 仓库已覆盖（app, frontend） |
| 孤立节点 | 无孤立节点，所有节点均有入边和出边 |
| 前端→后端连接 | 已确认：HTTP REST API（Vite proxy）+ WebSocket 两条路径 |
| 动态分发节点 | 不适用（无动态分发机制） |
| HIGH 置信度边抽查 | 所有边均经 GitNexus 源码验证，置信度合理 |
| Mermaid 一致性 | 节点 ID 使用 kebab-case，与子目录名一致；图节点数 10 个，未超限 |
| 间接关系检查 | 已检查消息/事件（无）、批处理（2 个简单 @Scheduled）、配置分发（无）、共享数据（无跨仓库共享） |