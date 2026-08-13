<!--
【文档说明】
承载内容：数据归属视角 — 数据归属、共享表和访问方向。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据生成。
证据来源：
  - Entity 类: app/.../model/*Entity.java (GitNexus Cypher)
  - Repository: app/.../repository/*Repository.java
  - 基础设施: app/.../infrastructure/redis/, .../file/
  - 数据库: project-profile.yaml (PostgreSQL + pgvector)
-->
# 数据归属视角（Data Ownership）

## 数据存储全景

```mermaid
graph TB
    subgraph APP["后端服务（app/）— 数据主责方"]
        INTERVIEW["interview 模块\n面试会话、回答、评估"]
        SCHEDULE["interviewschedule 模块\n面试排期"]
        KNOWLEDGE["knowledgebase 模块\n知识库文档、RAG 会话、向量"]
        RESUME["resume 模块\n简历、分析"]
        VOICE["voiceinterview 模块\n语音会话、消息、评估"]
        LLM["llmprovider 模块\n提供商配置、全局设置"]
    end

    subgraph PG["PostgreSQL（主数据库）"]
        T_INTERVIEW["interview_session\ninterview_answer\ninterview_session_kb"]
        T_SCHEDULE["interview_schedule"]
        T_KNOWLEDGE["knowledge_base\nrag_chat_session\nrag_chat_message"]
        T_RESUME["resume\nresume_analysis"]
        T_VOICE["voice_interview_session\nvoice_interview_message\nvoice_interview_evaluation"]
        T_LLM["llm_provider\nllm_global_setting"]
        VECTOR["pgvector 向量索引\n知识库文档嵌入"]
    end

    subgraph REDIS["Redis 缓存"]
        CACHE["面试会话缓存\n通用缓存"]
    end

    subgraph S3["RustFS / S3 文件存储"]
        FILES["简历文件\n知识库文档\n面试报告 PDF"]
    end

    INTERVIEW -->|"主责写入"| T_INTERVIEW
    SCHEDULE -->|"主责写入"| T_SCHEDULE
    KNOWLEDGE -->|"主责写入"| T_KNOWLEDGE
    KNOWLEDGE -->|"主责写入"| VECTOR
    RESUME -->|"主责写入"| T_RESUME
    VOICE -->|"主责写入"| T_VOICE
    LLM -->|"主责写入"| T_LLM

    INTERVIEW -.->|"只读"| CACHE
    RESUME -.->|"只读"| FILES
    KNOWLEDGE -.->|"只读"| FILES
```

## 数据归属表

| 数据实体 | 模块 | 访问类型 | 存储 | 主责模块 | 证据 |
|---------|------|---------|------|---------|------|
| InterviewSessionEntity | interview | 读写 | PostgreSQL | interview | `InterviewSessionEntity.java` |
| InterviewAnswerEntity | interview | 读写 | PostgreSQL | interview | `InterviewAnswerEntity.java` |
| InterviewSessionKnowledgeBaseEntity | interview | 读写 | PostgreSQL | interview | `InterviewSessionKnowledgeBaseEntity.java` |
| InterviewScheduleEntity | interviewschedule | 读写 | PostgreSQL | interviewschedule | `InterviewScheduleEntity.java` |
| KnowledgeBaseEntity | knowledgebase | 读写 | PostgreSQL | knowledgebase | `KnowledgeBaseEntity.java` |
| RagChatSessionEntity | knowledgebase | 读写 | PostgreSQL | knowledgebase | `RagChatSessionEntity.java` |
| RagChatMessageEntity | knowledgebase | 读写 | PostgreSQL | knowledgebase | `RagChatMessageEntity.java` |
| ResumeEntity | resume | 读写 | PostgreSQL | resume | `ResumeEntity.java` |
| ResumeAnalysisEntity | resume | 读写 | PostgreSQL | resume | `ResumeAnalysisEntity.java` |
| VoiceInterviewSessionEntity | voiceinterview | 读写 | PostgreSQL | voiceinterview | `VoiceInterviewSessionEntity.java` |
| VoiceInterviewMessageEntity | voiceinterview | 读写 | PostgreSQL | voiceinterview | `VoiceInterviewMessageEntity.java` |
| VoiceInterviewEvaluationEntity | voiceinterview | 读写 | PostgreSQL | voiceinterview | `VoiceInterviewEvaluationEntity.java` |
| LlmProviderEntity | llmprovider | 读写 | PostgreSQL | llmprovider | `LlmProviderEntity.java` |
| LlmGlobalSettingEntity | llmprovider | 读写 | PostgreSQL | llmprovider | `LlmGlobalSettingEntity.java` |
| 向量嵌入 | knowledgebase | 读写 | pgvector（PostgreSQL 扩展） | knowledgebase | `VectorRepository.java` |
| 面试会话缓存 | interview | 读写 | Redis | 各模块 | `InterviewSessionCache.java`, `RedisService.java` |
| 文件存储 | 所有模块 | 读写 | RustFS/S3 | 各模块 | `FileStorageService.java`, `S3Config.java` |

## 跨仓库数据访问

| 数据源 | 访问方 | 访问方式 | 说明 |
|--------|--------|---------|------|
| PostgreSQL | 前端（frontend/） | 无直接访问 | 前端通过 HTTP API 间接访问，不直接连接数据库 |
| PostgreSQL | 后端（app/） | JPA Repository | 唯一直接访问数据库的模块 |
| Redis | 后端（app/） | Redisson | 唯一直接访问缓存的模块 |
| RustFS/S3 | 后端（app/） | AWS S3 SDK | 唯一直接访问文件存储的模块 |

## 共享数据检查

| 检查项 | 结果 |
|--------|------|
| 跨仓库共享表 | 无。`app/` 是唯一拥有数据库访问的仓库，`frontend/` 通过 HTTP API 间接访问 |
| 跨模块共享表 | 每个模块有独立的实体集，无跨模块直接共享表 |
| 共享数据风险 | 低。单体架构下所有模块在同一数据库实例中，但通过 JPA 实体隔离 |
| 缓存共享 | Redis 作为通用缓存被多个模块使用，但通过 key 前缀隔离 |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 数据归属完整性 | 13 个 Entity 已全部映射到所属模块 |
| 共享数据检查 | 无跨仓库共享表，确认安全 |
| 数据访问方向 | 后端直连数据库，前端通过 HTTP API 间接访问 |
| 单数据源 | PostgreSQL 为主数据源，pgvector 作为扩展向量存储 |