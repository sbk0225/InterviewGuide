<!--
【文档说明】
承载内容：系统模块与能力视图，承载模块划分、能力清单、仓库映射占位和更新规则。
适用范围：proposal/specs/design 阶段用于理解系统边界；tasks/apply 阶段用于定位实现落点。
填充指引：由 project-profile、代码扫描、GitNexus、API Registry、架构访谈和 context-update 补充；图中的模块名和链路必须可被证据校验。
加载建议：命中系统边界、模块能力、接口复用、调用链或架构设计时加载。
-->
# 系统模块与能力视图（System Structure & Capability）

> 本文用于描述目标工作区的模块、仓库和能力边界。默认只提供通用分层结构，具体模块名、仓库名和能力清单由 project-profile、代码扫描和人工确认补充。

---

## 一、模块划分总览

| 模块名称 | 英文标识 | 系统层级 | 所属仓库 | 职责范围 | 证据 |
|---------|---------|---------|---------|---------|------|
| 文字面试 | interview | 业务服务 | `app/` | 模拟面试会话管理、问题生成、回答提交与评估、面试报告 | `app/.../modules/interview/` |
| 面试排期 | interviewschedule | 业务服务 | `app/` | 面试日程管理、简历解析、排期状态推进 | `app/.../modules/interviewschedule/` |
| 知识库 | knowledgebase | 业务服务 | `app/` | 知识库文档管理、文档解析与向量化、RAG 检索增强聊天 | `app/.../modules/knowledgebase/` |
| 简历管理 | resume | 业务服务 | `app/` | 简历上传、解析、评分、历史记录 | `app/.../modules/resume/` |
| 语音面试 | voiceinterview | 业务服务 | `app/` | 语音面试会话（WebSocket）、ASR 语音识别、TTS 语音合成、语音评估 | `app/.../modules/voiceinterview/` |
| LLM 提供商管理 | llmprovider | 业务服务 | `app/` | LLM 提供商配置、API Key 加密管理、全局设置 | `app/.../modules/llmprovider/` |
| 前端应用 | frontend | 触点层 | `frontend/` | 面试管理、排期日历、知识库、简历、语音面试、设置等页面 | `frontend/package.json` |

### 非本工作区管理的模块

| 模块名称 | 系统层级 | 集成方式 | 职责范围 | 联系/维护方式 |
|---------|---------|---------|---------|---------------|
| DashScope（阿里云） | 外部系统 | HTTP（Spring AI OpenAI 兼容模式） | 大模型推理、文本嵌入、语音识别、语音合成 | 阿里云 DashScope 平台，API Key 在 `llmprovider` 模块中管理 |

---

## 二、通用能力分层

| 层级 | 常见能力 | 填充来源 |
|------|----------|----------|
| 触点层 | 页面展示、路由、表单、轻量校验、接口调用 | 前端源码、路由配置 |
| BFF/PSV | 会话上下文、页面接口、下游编排、响应包装 | 页面服务代码、网关配置 |
| 业务服务层 | 业务规则、核心业务对象处理、领域服务、跨中心适配 | SV/CSF/DAO 代码、GitNexus |
| 数据层 | 表、BO、DAO、数据源、枚举、配置 | DB 字典、`.bo`、defaults.xml |
| 后台调度 | 异步任务、重试、补偿、状态推进、通知 | ET/Task/Job 代码、配置表 |
| 外部系统 | 第三方平台能力（按项目集成清单填充） | 接口文档、适配层、API Registry |

---

## 三、模块能力清单

| 模块 | 能力 | 输入 | 输出 | 依赖 | 数据边界 |
|------|------|------|------|------|----------|
| interview | 创建面试会话 | 岗位要求、技能、面试轮次 | 面试会话 ID、首题 | 大模型 | 写 |
| interview | 提交回答评估 | 题目、用户回答 | 评分、评价、下一题 | 大模型 | 写 |
| interview | 生成面试报告 | 面试会话 ID | 完整面试报告 | 大模型 | 写 |
| interviewschedule | 创建排期 | 候选人信息、时间、岗位 | 排期记录 | - | 写 |
| interviewschedule | 解析简历 | 简历文件（PDF/DOCX/TXT） | 结构化简历信息 | Apache Tika | 读 |
| knowledgebase | 上传文档 | 文档文件 | 文档记录 | Apache Tika | 写 |
| knowledgebase | 向量化文档 | 文档 ID | 向量嵌入 | 大模型嵌入、pgvector | 写 |
| knowledgebase | RAG 聊天 | 用户问题、知识库 ID | 检索增强回答 | 大模型、pgvector | 读 |
| resume | 上传简历 | 简历文件 | 简历记录 | - | 写 |
| resume | 简历评分 | 简历 ID、岗位要求 | 评分结果 | 大模型 | 写 |
| voiceinterview | 创建语音会话 | 岗位、语言 | 会话 ID | 大模型、ASR/TTS | 写 |
| voiceinterview | 实时语音对话 | 音频流（WebSocket） | 语音回答、评估 | ASR、大模型、TTS | 写 |
| llmprovider | 配置 LLM 提供商 | 提供商信息、API Key | 提供商记录 | - | 写 |

填充时注意：

1. 能力名称应使用业务语义，不直接使用类名。
2. 每个能力至少关联一个仓库、接口、表或配置证据。
3. 数据边界要说明该模块是主责写入方还是只读/同步方。
4. 外部系统只写能力和集成方式，不写环境地址、账号或密钥。

---

## 四、后端中心职责摘要

| 模块 | 仓库 | 职责摘要 | 典型能力 | 数据访问边界 |
|------|------|----------|----------|--------------|
| interview | `app/` | 文字面试全流程管理 | 创建会话、提交回答、评估、报告 | 主责写入 |
| interviewschedule | `app/` | 面试排期与简历解析 | 创建排期、解析简历 | 主责写入 |
| knowledgebase | `app/` | 知识库文档管理与 RAG | 文档上传、向量化、检索聊天 | 主责写入 |
| resume | `app/` | 简历管理 | 上传、解析、评分 | 主责写入 |
| voiceinterview | `app/` | 语音面试 | 实时对话、语音评估 | 主责写入 |
| llmprovider | `app/` | LLM 提供商配置 | 增删改查、加密存储 | 主责写入 |

---

## 五、模块间依赖关系

| 调用方 | 被调用方 | 调用方式 | 用途 | 证据 |
|--------|----------|----------|------|------|
| 前端（React） | 后端 Controller | HTTP REST API | 所有业务功能调用 | `frontend/src/`, `app/.../controller/` |
| 前端（React） | 后端 WebSocket Handler | WebSocket | 语音面试实时通信 | `app/.../voiceinterview/handler/` |
| 后端 Service | DashScope 大模型 | HTTP（Spring AI） | 面试问题生成、评估、嵌入 | `app/.../common/ai/` |
| 后端 Service | PostgreSQL | JDBC（JPA） | 业务数据持久化 | `app/.../modules/*/repository/` |
| 后端 Service | Redis | Spring Data Redis | 面试会话缓存 | `app/.../common/redis/` |
| 后端 Service | RustFS/S3 | AWS S3 SDK | 文件存储 | `app/.../infrastructure/file/` |

### 中间件依赖

| 中间件 | 用途 | 使用方 | 配置来源 |
|--------|------|--------|----------|
| Redis | 面试会话缓存、通用缓存、异步任务状态 | 各模块 Service | `app/.../common/config/`, `application.yml` |
| PostgreSQL | 业务数据存储、向量数据存储 | 各模块 Repository | `app/.../common/config/`, `application.yml` |
| pgvector | 向量相似度搜索（知识库 RAG） | knowledgebase 模块 | 数据库扩展，通过 JPA 使用 |

---

## 六、context-update 更新要求

模块或能力变化时同步更新：

1. `project-profile.yaml` 中仓库、scope 和技术栈画像。
2. 系统接口目录和 API drilldown。
3. 数据归属、数据模型和枚举字典。
4. 代码模式和工程规范中与该模块有关的实现样板。
