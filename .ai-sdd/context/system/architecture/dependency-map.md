<!--
【文档说明】
承载内容：依赖关系视角 — 编译依赖、运行时依赖、共享依赖。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据生成。
证据来源：
  - 后端: app/build.gradle
  - 前端: frontend/package.json
  - 跨仓库: GitNexus 查询（无跨仓库直接依赖）
-->
# 依赖关系视角（Dependency Map）

## 依赖全景

```mermaid
graph TB
    subgraph FRONTEND["前端应用（frontend/）"]
        FE_PKG["package.json"]
        FE_REACT["React 18 / React Router 7\nreact-vendor"]
        FE_UI["framer-motion / lucide-react\nui-vendor"]
        FE_VIZ["recharts / react-big-calendar"]
        FE_MD["react-markdown / remark-gfm"]
        FE_AX["axios（HTTP 客户端）"]
        FE_ONNX["onnxruntime-web\n语音活动检测"]
    end

    subgraph BACKEND["后端服务（app/）"]
        BE_GRADLE["build.gradle"]
        BE_SPRING["Spring Boot 4.0\nspring-boot-starter-webmvc\nspring-boot-starter-data-jpa\nspring-boot-starter-websocket"]
        BE_AI["Spring AI 2.0\nspring-ai-starter-model-openai\nspring-ai-starter-vector-store-pgvector"]
        BE_DB["postgresql\npgvector"]
        BE_CACHE["Redisson 4.0\nspring-boot-starter-data-redis"]
        BE_S3["AWS S3 SDK\nRustFS 文件存储"]
        BE_TIKA["Apache Tika\n文档解析（PDF/DOCX/TXT）"]
        BE_DOC["SpringDoc OpenAPI\nSwagger 文档"]
        BE_UTIL["pinyin4j\nspring-ai-agent-utils"]
    end

    subgraph EXTERNAL["外部依赖"]
        DASHSCOPE["DashScope（阿里云）\n大模型推理 / 嵌入 / ASR / TTS"]
        RUSTFS["RustFS / S3 兼容存储"]
        PG_DB[("PostgreSQL")]
        REDIS_DB[("Redis")]
    end

    FE_AX -->|"HTTP / WebSocket"| BE_SPRING
    BE_AI -->|"OpenAI 兼容协议"| DASHSCOPE
    BE_S3 -->|"AWS S3 协议"| RUSTFS
    BE_DB --> PG_DB
    BE_CACHE --> REDIS_DB
    BE_TIKA -->|"解析文件"| RUSTFS
```

## 编译依赖

### 后端（`app/build.gradle`）

| 依赖类型 | 库/框架 | 用途 |
|---------|---------|------|
| Web 框架 | spring-boot-starter-webmvc | REST API |
| 数据 JPA | spring-boot-starter-data-jpa | ORM 持久化 |
| WebSocket | spring-boot-starter-websocket | 语音面试实时通信 |
| 校验 | spring-boot-starter-validation | 请求参数校验 |
| 数据库驱动 | postgresql | PostgreSQL 连接 |
| 向量存储 | spring-ai-starter-vector-store-pgvector | pgvector 集成 |
| AI 模型 | spring-ai-starter-model-openai | DashScope OpenAI 兼容模式 |
| 缓存 | redisson-spring-boot-starter | Redis 客户端 |
| 文件存储 | aws-sdk-s3 | RustFS/S3 文件操作 |
| 文档解析 | tika-core + tika-parsers | PDF/DOCX/TXT 解析 |
| 工具库 | spring-ai-agent-utils | AI Agent 工具库 |
| 拼音 | pinyin4j | 汉字转拼音 |
| 文档 | springdoc-openapi | Swagger 接口文档 |
| 测试 | spring-boot-starter-test + h2 | 单元测试 |

### 前端（`frontend/package.json`）

| 依赖类型 | 库 | 用途 |
|---------|-----|------|
| 框架 | react 18, react-dom 18 | UI 框架 |
| 路由 | react-router-dom 7 | 客户端路由 |
| HTTP 客户端 | axios | API 请求封装 |
| 日程 | react-big-calendar | 面试日程日历 |
| 图表 | recharts | 评估报告图表 |
| Markdown | react-markdown + remark-gfm | 面试回答渲染 |
| 动画 | framer-motion | 页面过渡动画 |
| 图标 | lucide-react, react-icons | 图标库 |
| 日期 | dayjs | 日期格式化 |
| 语法高亮 | react-syntax-highlighter | 代码块高亮 |
| 虚拟列表 | react-virtuoso | 长列表优化 |
| 语音 | onnxruntime-web | 语音活动检测（VAD） |
| 构建 | vite 5, TypeScript 5.6, Tailwind CSS 4 | 构建工具链 |
| 代码质量 | typescript, postcss, autoprefixer | 类型检查和样式处理 |

## 运行时依赖

| 依赖方 | 被依赖方 | 依赖方式 | 说明 |
|--------|---------|---------|------|
| frontend | app | HTTP REST API | 前端通过 axios 调用后端 API |
| frontend | app | WebSocket | 语音面试实时通信 |
| app | PostgreSQL | JDBC（JPA） | 业务数据持久化 |
| app | pgvector | PostgreSQL 扩展 | 向量相似度搜索 |
| app | Redis | Redisson | 会话缓存和通用缓存 |
| app | DashScope | HTTP（Spring AI OpenAI 协议） | 大模型推理、嵌入、ASR、TTS |
| app | RustFS/S3 | AWS S3 SDK | 文件存储和读取 |

## 共享依赖

| 共享依赖 | 共享方 | 说明 |
|---------|--------|------|
| 无 | 无 | 前端和后端无共享库依赖。前端为 npm 包管理，后端为 Gradle 管理，技术栈完全独立 |

## 运行时独立部署说明

| 组件 | 部署方式 | 依赖关系 |
|------|---------|---------|
| 前端应用 | 静态站点 / CDN | 仅依赖后端 API |
| 后端服务 | 容器 / 单体 JAR | 依赖 PostgreSQL、Redis、RustFS/S3、DashScope |
| PostgreSQL | 数据库服务 | 独立部署 |
| Redis | 缓存服务 | 独立部署 |
| RustFS/S3 | 对象存储 | 独立部署 |
| DashScope | 外部 SaaS | 无需部署，通过 API 调用 |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 编译依赖完整性 | 后端 15+ 项、前端 20+ 项依赖均已记录 |
| 运行时依赖 | 6 个运行时依赖全部确认 |
| 跨仓库共享依赖 | 无共享依赖（技术栈不同） |
| 外部依赖版本 | 通过 Gradle 版本目录（libs.versions.toml）统一管理 |