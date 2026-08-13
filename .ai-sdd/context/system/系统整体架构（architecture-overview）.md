<!--
【文档说明】
承载内容：系统整体架构，承载触点层、BFF、业务中心、外部系统、缓存和数据层关系。
适用范围：proposal/specs/design 阶段用于理解系统边界；tasks/apply 阶段用于定位实现落点。
填充指引：由 project-profile、代码扫描、GitNexus、API Registry、架构访谈和 context-update 补充；图中的模块名和链路必须可被证据校验。
加载建议：命中系统边界、模块能力、接口复用、调用链或架构设计时加载。
-->
# 系统整体架构（Architecture Overview）

> 本文提供目标工作区的架构描述结构。图中的模块均为通用占位，初始化后应由 project-profile、代码扫描和人工确认替换为真实模块。

---

## 一、系统定位

| 维度 | 说明 |
|------|------|
| 业务定位 | AI 智能面试官平台，提供模拟面试、简历评估、知识库问答、语音面试等能力 |
| 技术定位 | 前端（React）+ 后端（Spring Boot 单体应用），WebSocket 实时通信 |
| 集成定位 | 前端通过 HTTP REST API 调用后端；后端通过 Spring AI 调用 DashScope（阿里云）大模型服务 |
| 数据定位 | 主数据：面试会话、简历、知识库文档；向量数据：知识库嵌入向量；配置数据：LLM 提供商配置、系统设置 |

---

## 二、技术栈

| 层级 | 技术 | 版本 | 证据来源 |
|------|------|------|----------|
| 前端 | React + TypeScript + Vite + Tailwind CSS | React 18, Vite 5, Tailwind 4 | `frontend/package.json` |
| 后端（Controller/Service） | Java + Spring Boot + Gradle | Java 21, Spring Boot 4.0 | `app/build.gradle` |
| 数据层 | PostgreSQL + pgvector + Spring Data JPA | - | `app/build.gradle` |
| 缓存 | Redis | - | `app/build.gradle` |
| AI 集成 | Spring AI 2.0 + DashScope（OpenAI 兼容） | Spring AI 2.0 | `app/build.gradle` |
| 文件存储 | RustFS/S3 | - | `app/build.gradle` |
| 文档解析 | Apache Tika | - | `app/build.gradle` |

---

## 三、子系统/仓库划分

| 子系统 | 类型 | 仓库路径 | 语言/框架 | 系统层级 | 说明 |
|--------|------|---------|----------|---------|------|
| 前端应用 | frontend | `frontend/` | React 18, TypeScript, Vite 5 | 触点层 | 面试管理、排期、知识库、简历、语音面试等页面 |
| 后端服务 | bsv（单体） | `app/` | Java 21, Spring Boot 4.0, Gradle | 业务服务层 | 提供 REST API 和 WebSocket，承载所有业务逻辑 |

---

## 四、分层架构

```mermaid
graph TD
    subgraph CHANNELS["触点层"]
        WEB["前端应用（React）"]
    end

    subgraph BIZ["业务服务层（单体后端）"]
        CTRL["Controller（REST API / WebSocket）"]
        SVC["Service（业务逻辑）"]
        REPO["Repository（JPA 数据访问）"]
        WS["WebSocket Handler"]
        SCHED["@Scheduled 后台任务"]
    end

    subgraph INTEGRATION["外部集成层"]
        AI["DashScope / 阿里云大模型"]
        FS["RustFS / S3 文件存储"]
    end

    subgraph DATA["数据层"]
        PG["PostgreSQL + pgvector"]
        CACHE["Redis 缓存"]
    end

    WEB --> CTRL
    WEB --> WS
    CTRL --> SVC
    WS --> SVC
    SVC --> REPO
    SVC --> SCHED
    SVC --> AI
    SVC --> FS
    REPO --> PG
    SVC --> CACHE
```

> 本项目为单体架构，后端无独立 BFF/PSV 层，Controller 直接承接前端请求并调用 Service 处理业务逻辑。

---

## 五、部署拓扑

| 节点/服务 | 部署方式 | 依赖 | 扩缩容/容灾 | 证据 |
|-----------|----------|------|-------------|------|
| 后端服务 | 单体/容器 | PostgreSQL, Redis, RustFS/S3, DashScope API | 水平扩展（无状态），数据库为主从 | `app/build.gradle`, `application.yml` |
| 前端应用 | 静态站点/CDN | 后端 API | 静态资源 CDN 分发 | `frontend/package.json`, `vite.config.ts` |

---

## 六、架构特征总结

| 特征 | 说明 |
|------|------|
| 分层 | 前端、页面服务、业务服务、数据和外部集成职责分离 |
| 复用 | 设计阶段优先查接口目录、API drilldown 和代码模式 |
| 可追溯 | 架构图中的模块和调用关系必须能追溯到项目证据 |
| 可演进 | 新仓库、新模块和新外部依赖通过 context-update 同步维护 |
