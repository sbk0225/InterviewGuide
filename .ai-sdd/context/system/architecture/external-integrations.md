<!--
【文档说明】
承载内容：外部集成视角 — 外部系统、集成方式、合约和变更影响。
生成方式：由 code-arch-scan 技能基于 GitNexus 源码证据生成。
证据来源：
  - LLM: app/.../common/ai/LlmProviderRegistry.java, ApiPathResolver.java
  - ASR/TTS: app/.../voiceinterview/service/QwenAsrService.java, QwenTtsService.java
  - 文件存储: app/.../infrastructure/file/FileStorageService.java, S3Config.java
  - 配置: app/.../config/VoiceInterviewProperties.java, LlmProviderProperties.java
  - build.gradle: 依赖声明
-->
# 外部集成视角（External Integrations）

## 外部系统全景

```mermaid
graph TB
    subgraph APP["后端服务（app/）"]
        LLM_REG["LlmProviderRegistry\nChatClient / EmbeddingModel"]
        ASR["QwenAsrService\nDashScope ASR API"]
        TTS["QwenTtsService\nDashScope TTS API"]
        FS["FileStorageService\nS3Client"]
        DB["JPA Repository\nDataSource"]
        CACHE["RedisService\nRedissonClient"]
    end

    subgraph DASHSCOPE["DashScope（阿里云通义）"]
        LLM_API["大模型推理\nqwen-max / qwen-plus 等"]
        EMB_API["文本嵌入\nqwen-embedding"]
        ASR_API["语音识别\nASR API"]
        TTS_API["语音合成\nTTS API"]
    end

    subgraph RUSTFS["RustFS / S3 兼容存储"]
        S3_API["S3 API\nputObject / getObject / deleteObject"]
    end

    subgraph DATA["基础设施"]
        PG[("PostgreSQL + pgvector")]
        RD[("Redis")]
    end

    LLM_REG -->|"OpenAI 兼容 REST"| LLM_API
    LLM_REG -->|"OpenAI 兼容 REST"| EMB_API
    ASR -->|"HTTP REST"| ASR_API
    TTS -->|"HTTP REST"| TTS_API
    FS -->|"AWS S3 SDK"| S3_API
    DB -->|"JDBC"| PG
    CACHE -->|"Redis 协议"| RD
```

## 外部集成清单

### 1. DashScope（阿里云通义大模型）

| 属性 | 说明 |
|------|------|
| **集成方** | `app/` 后端 |
| **集成方式** | HTTP REST API（Spring AI OpenAI 兼容协议） |
| **服务** | 大模型推理（Chat）、文本嵌入（Embedding）、语音识别（ASR）、语音合成（TTS） |
| **关键类** | `LlmProviderRegistry.java`, `ApiPathResolver.java`, `QwenAsrService.java`, `QwenTtsService.java` |
| **配置属性** | `LlmProviderProperties.java`, `VoiceInterviewProperties.java` |
| **动态性** | LLM 提供商通过数据库动态管理，支持运行时切换和新增 |
| **认证方式** | API Key（可通过 `ApiKeyEncryptionService` 加密存储） |
| **协议** | OpenAI 兼容协议（baseUrl + apiKey + model） |
| **证据** | `LlmProviderRegistry.java` 动态创建 `OpenAiChatModel`, `QwenAsrService.java` 调用 ASR API |

### 2. RustFS / S3 兼容存储

| 属性 | 说明 |
|------|------|
| **集成方** | `app/` 后端 |
| **集成方式** | AWS SDK for Java S3 |
| **服务** | 文件上传、下载、删除（简历文件、知识库文档、PDF 报告） |
| **关键类** | `FileStorageService.java`, `S3Config.java`, `StorageConfigProperties.java` |
| **配置属性** | `storage.endpoint`, `storage.accessKey`, `storage.secretKey`, `storage.bucket` |
| **认证方式** | Access Key + Secret Key |
| **证据** | `S3Config.java` 创建 `S3Client`, `FileStorageService.java` 调用 SDK 方法 |

### 3. PostgreSQL + pgvector

| 属性 | 说明 |
|------|------|
| **集成方** | `app/` 后端 |
| **集成方式** | JDBC + Spring Data JPA |
| **用途** | 业务数据持久化 + 向量存储（pgvector） |
| **关键类** | 13 个 `*Entity.java`, `*Repository.java`, `VectorRepository.java` |
| **配置** | `spring.datasource.*` 标准 Spring Boot 配置 |
| **证据** | `build.gradle` 中的 `postgresql`, `pgvector` 依赖; `VectorRepository.java` |

### 4. Redis

| 属性 | 说明 |
|------|------|
| **集成方** | `app/` 后端 |
| **集成方式** | Redisson 客户端 |
| **用途** | 面试会话缓存、通用业务缓存 |
| **关键类** | `RedisService.java`, `InterviewSessionCache.java` |
| **配置** | `spring.redis.*` 标准 Spring Boot 配置 |
| **证据** | `build.gradle` 中的 `redisson-spring-boot-starter` 依赖 |

## 外部系统变更影响

| 外部系统 | 变更影响范围 | 风险等级 |
|---------|-------------|---------|
| DashScope 模型切换 | `LlmProviderRegistry` 缓存层 | 低（支持运行时切换） |
| DashScope API 升级 | `ApiPathResolver`, `QwenAsrService`, `QwenTtsService` | 中（需适配协议变化） |
| RustFS/S3 迁移 | `FileStorageService`, `S3Config` | 低（S3 兼容协议） |
| PostgreSQL 升级 | `*Repository` JPA 层 | 中（需测试 JPA 兼容性） |
| Redis 迁移 | `RedisService` 封装层 | 低（Redisson 客户端封装） |

## 架构自检记录

| 检查项 | 结果 |
|--------|------|
| 外部系统全覆盖 | 4 个外部系统已记录（DashScope、RustFS/S3、PostgreSQL、Redis） |
| 集成方式明确 | 每种集成方式均标注了 SDK 或协议 |
| 变更影响评估 | 提供变更影响范围表 |
| 无未识别依赖 | 所有外部依赖均从 `build.gradle` 和源码确认 |