<!--
【文档说明】
承载内容：AI面试平台后端编码规范，基于 Spring Boot 4.0 + Java 21 + Spring AI 2.0 技术栈。
适用范围：所有后端代码编写、review 阶段。
填充指引：由实际代码扫描和人工审查更新；项目特定值以源码为准。
加载建议：始终加载（always）。
-->
# AI 面试平台 — 编码规范与约定

> 技术栈：Spring Boot 4.0 · Java 21 · Spring AI 2.0 · PostgreSQL + pgvector · Redis (Redisson) · RustFS (S3)

---

## 一、项目结构

```
app/src/main/java/interview/guide/
├── App.java                          # 主启动类
├── common/                           # 通用模块（跨业务复用）
│   ├── ai/                           #   AI 基础设施（LLM注册、Prompt安全、结构化输出）
│   ├── annotation/                   #   自定义注解（@RateLimit）
│   ├── aspect/                       #   AOP 切面
│   ├── async/                        #   异步任务基类（Redis Stream 生产者/消费者模板）
│   ├── config/                       #   全局配置（CORS、Jackson、S3、LLM属性）
│   ├── constant/                     #   常量定义
│   ├── evaluation/                   #   统一评估服务
│   ├── exception/                    #   异常体系（ErrorCode、BusinessException、GlobalExceptionHandler）
│   ├── model/                        #   通用模型
│   └── result/                       #   统一响应 Result<T>
├── infrastructure/                   # 基础设施层
│   ├── export/                       #   PDF 导出
│   ├── file/                         #   文件处理（存储、校验、解析、哈希）
│   ├── mapper/                       #   MapStruct 对象映射器
│   └── redis/                        #   Redis 服务封装 + 会话缓存
└── modules/                          # 业务模块（按业务域垂直划分）
    ├── interview/                    # 模拟面试（文字面试核心）
    │   ├── controller → InterviewController
    │   ├── service/                  # 会话管理、出题、评估、持久化、历史
    │   ├── repository/              # JPA Repository
    │   ├── model/                   # Entity + DTO
    │   ├── skill/                   # 面试方向管理
    │   └── listener/                # Redis Stream 消费者
    ├── voiceinterview/               # 语音面试（WebSocket + ASR/TTS）
    ├── knowledgebase/                # 知识库（RAG、向量检索、文档解析）
    ├── resume/                       # 简历（上传、解析、分析、评分）
    ├── interviewschedule/            # 面试日程
    └── llmprovider/                  # LLM 提供商管理
```

---

## 二、命名规范

### 2.1 类命名

| 层次 | 命名模式 | 示例 |
|------|----------|------|
| Controller | `{Module}Controller` | `InterviewController`, `KnowledgeBaseController` |
| Service | `{Module}{职责}Service` | `InterviewQuestionService`, `KnowledgeBaseVectorService` |
| Repository | `{Module}Repository` | `KnowledgeBaseRepository`, `ResumeRepository` |
| Entity | `{Module}Entity` | `KnowledgeBaseEntity`, `InterviewSessionEntity` |
| DTO | `{Module}{用途}DTO` / `{Action}Request/Response` | `CreateInterviewRequest`, `SessionListItemDTO` |
| Config | `{功能}Config` / `{功能}Properties` | `CorsConfig`, `AppConfigProperties` |
| Exception | `{类型}Exception` | `BusinessException`, `RateLimitExceededException` |
| Enum | 名词/形容词 | `ErrorCode`, `VectorStatus`, `InterviewStatus` |
| Utils | `{功能}Service` | `FileHashService`, `ContentTypeDetectionService` |

### 2.2 方法命名

```java
// Controller: RESTful 动词
listSessions()       // GET 列表
createSession()      // POST 创建
getSession()         // GET 单个
deleteSession()      // DELETE 删除

// Service: 业务动词 + 名词
generateQuestionsBySkill()  // 按 Skill 出题
findByFileHash()            // 按哈希查找
searchByKeyword()           // 关键词搜索

// Repository: Spring Data JPA 命名约定
findByFileHash(String fileHash)
findAllByOrderByUploadedAtDesc()
existsByFileHash(String fileHash)
```

### 2.3 包命名

- 全小写，按业务域组织
- 基础包：`interview.guide`
- 模块包：`interview.guide.modules.{domain}`
- 子包：`service`, `repository`, `model`, `dto`, `controller`, `listener`, `config`

### 2.4 禁止项

- 禁止中文命名、拼音命名
- 禁止魔法值；常量统一在 `CommonConstants` 或模块内 `*Constants` 中定义
- Controller 禁止注入 Repository（必须通过 Service 层）

---

## 三、分层架构与职责边界

```
Controller ──→ Service ──→ Repository ──→ Entity (JPA)
    │              │
    │              ├──→ Redis (缓存/Stream)
    │              └──→ LLM (ChatClient/EmbeddingModel)
    │
    └── 不直接访问 Repository
```

### 3.1 Controller 层

```java
@Slf4j
@RestController
@RequiredArgsConstructor
@Tag(name = "模块中文名", description = "模块描述")
public class XxxController {
    private final XxxService xxxService;

    @GetMapping("/api/xxx")
    public Result<List<XxxDTO>> list() {
        return Result.success(xxxService.list());
    }

    @PostMapping("/api/xxx")
    public Result<XxxDTO> create(@RequestBody @Valid CreateXxxRequest request) {
        return Result.success(xxxService.create(request));
    }
}
```

**规则：**
- 使用 `@RestController`，不返回视图
- 使用 `@RequiredArgsConstructor` + `final` 字段注入（禁止字段 `@Autowired`）
- 所有接口返回 `Result<T>` 统一响应体
- 使用 `@Valid` 进行请求参数校验
- 使用 `@RateLimit` 注解进行限流
- 方法体只做参数转换和委托，不写业务逻辑

### 3.2 Service 层

```java
@Slf4j
@Service
@RequiredArgsConstructor
public class XxxService {
    private final XxxRepository repository;
    // 业务逻辑实现
}
```

**规则：**
- 使用 `@Service` 注解
- 注入依赖使用 `@RequiredArgsConstructor` + `final` 字段
- 业务异常统一抛 `BusinessException(ErrorCode.XXX)`
- 日志使用 `@Slf4j` + `log.info/warn/error`
- Service 之间可以互相调用
- 禁止在 Service 中直接操作 HttpServletRequest/Response

### 3.3 Repository 层

```java
@Repository
public interface XxxRepository extends JpaRepository<XxxEntity, Long> {
    Optional<XxxEntity> findByXxx(String xxx);
    List<XxxEntity> findAllByOrderByXxxDesc();
    @Query("SELECT ... FROM XxxEntity WHERE ...")
    List<XxxEntity> customQuery(@Param("param") String param);
}
```

**规则：**
- 继承 `JpaRepository<Entity, ID>`
- 查询方法遵循 Spring Data JPA 命名约定
- 复杂查询使用 `@Query` JPQL，不拼接原生 SQL
- 禁止在 Repository 中写业务逻辑
- 更新操作需加 `@Modifying` + `@Transactional`

### 3.4 Entity 层

```java
@Entity
@Table(name = "table_name", indexes = {
    @Index(name = "idx_xxx", columnList = "columnName")
})
public class XxxEntity {
    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 255)
    private String name;

    @Column(nullable = false)
    private LocalDateTime createdAt;
}
```

**规则：**
- 使用 JPA `@Entity` + `@Table`
- 主键使用 `@Id` + `@GeneratedValue(strategy = GenerationType.IDENTITY)`
- 必须显式指定 `@Column` 约束（nullable, length, unique）
- 时间字段使用 `LocalDateTime`（Java 8+ 时间 API）
- 不继承公共 BaseEntity（每个模块独立定义）

---

## 四、统一响应格式

```java
// 成功
Result.success(data)                    // {"code":200,"message":"success","data":{...}}
Result.success("操作成功", data)

// 失败
Result.error(ErrorCode.RESUME_NOT_FOUND)
Result.error(ErrorCode.INTERNAL_ERROR, "自定义错误信息")
Result.error(400, "参数错误")
```

**规则：**
- 所有 Controller 接口统一返回 `Result<T>`
- 成功码 `200`，错误码使用 `ErrorCode` 枚举
- 错误码按模块分段：1xxx 通用、2xxx 简历、3xxx 面试、4xxx 存储、6xxx 知识库、7xxx AI 服务

---

## 五、异常处理

### 5.1 业务异常

```java
throw new BusinessException(ErrorCode.RESUME_NOT_FOUND);
throw new BusinessException(ErrorCode.INTERVIEW_SESSION_EXPIRED, "会话已过期，请重新创建");
throw new BusinessException("自定义错误信息");
```

### 5.2 全局异常处理

`GlobalExceptionHandler` 使用 `@RestControllerAdvice` 统一处理：

| 异常类型 | HTTP 状态码 | 处理方式 |
|----------|-------------|----------|
| `BusinessException` | 200 (业务异常) | 返回业务错误码 + 消息 |
| `MethodArgumentNotValidException` | 200 | 提取字段校验错误信息 |
| `MaxUploadSizeExceededException` | 200 | 返回"文件大小超过限制" |
| `IllegalArgumentException` | 200 | 返回参数错误信息 |
| `ResourceAccessException` / `SocketTimeoutException` | 200 | 返回 AI 服务超时 |
| `Exception` (兜底) | 200 | 返回 500 + 通用错误信息 |

**规则：**
- 所有异常 HTTP 状态码统一返回 200，通过 `Result.code` 区分业务状态
- 不向前端暴露堆栈信息
- 使用 `log.warn` 记录业务异常，`log.error` 记录系统异常

---

## 六、日志规范

- 使用 Lombok `@Slf4j` 注解
- 使用 SLF4J 占位符：`log.info("创建会话: sessionId={}, skillId={}", id, skillId)`
- 禁止字符串拼接：`log.info("xxx" + var)` ❌
- 异常日志必须包含堆栈：`log.error("失败: {}", e.getMessage(), e)`
- 禁止在日志中打印敏感信息（密钥、密码、token）

---

## 七、配置管理

- 使用 `@ConfigurationProperties` 绑定配置前缀
- 配置类放在 `common/config/` 或模块 `config/` 下
- 属性类命名：`{功能}Properties`（如 `AppConfigProperties`, `VoiceInterviewProperties`）
- 使用 Java record 或 Lombok 简化 POJO

```java
@Component
@ConfigurationProperties(prefix = "app.resume")
public class AppConfigProperties {
    private String uploadDir;
    private List<String> allowedTypes;
    // getter/setter
}
```

---

## 八、依赖注入

- **统一使用构造器注入**：`@RequiredArgsConstructor` + `final` 字段
- 禁止字段注入 `@Autowired`
- 可选依赖使用 `@Autowired(required = false)` 在构造器参数上

---

## 九、Lombok 使用规范

| 注解 | 使用场景 | 禁止场景 |
|------|----------|----------|
| `@Slf4j` | 所有需要日志的类 | - |
| `@RequiredArgsConstructor` | 所有需要依赖注入的类 | - |
| `@Getter` | Entity、DTO、Enum | - |
| `@AllArgsConstructor` | Enum、简单 DTO | Entity（JPA 需要无参构造） |
| `@Data` | - | Entity（会导致 JPA 性能问题） |

---

## 十、异步处理模式（Redis Stream）

项目使用 Redis Stream 实现生产者-消费者异步处理：

```
Producer (AbstractStreamProducer<T>)
    ↓ sendTask()
Redis Stream (key = "stream:xxx")
    ↓ consumeLoop()
Consumer (AbstractStreamConsumer<T>)
    ↓ processMessage()
业务处理
```

**模板方法：**
- Producer：实现 `streamKey()`, `buildMessage()`, `payloadIdentifier()`, `onSendFailed()`
- Consumer：实现 `processMessage()`, `onSuccess()`, `onMaxRetry()`

**现有实现：**
| 生产者 | 消费者 | 用途 |
|--------|--------|------|
| `AnalyzeStreamProducer` | `AnalyzeStreamConsumer` | 简历分析 |
| `EvaluateStreamProducer` | `EvaluateStreamConsumer` | 面试评估 |
| `VectorizeStreamProducer` | `VectorizeStreamConsumer` | 知识库向量化 |
| `VoiceEvaluateStreamProducer` | `VoiceEvaluateStreamConsumer` | 语音面试评估 |

---

## 十一、AI 调用规范

### 11.1 ChatClient 获取

```java
ChatClient chatClient = llmProviderRegistry.getChatClient(providerName);
// providerName 可选：null 使用默认提供商，或指定 "dashscope", "glm" 等
```

### 11.2 结构化输出

```java
BeanOutputConverter<XxxDTO> converter = new BeanOutputConverter<>(XxxDTO.class);
String response = chatClient.prompt()
    .user(promptText)
    .call()
    .content();
XxxDTO result = converter.convert(response);
```

### 11.3 Prompt 安全

- 使用 `PromptSanitizer.sanitize()` 清洗用户输入
- 敏感词列表在 `PromptSecurityConstants` 中定义

---

## 十二、文件组织

- 每个模块自包含：`controller/`, `service/`, `repository/`, `model/`, `dto/`, `config/`, `listener/`
- 跨模块共享代码放在 `common/` 下
- 基础设施（文件、Redis、导出）放在 `infrastructure/` 下
- 前端 API 调用统一封装在 `frontend/src/api/` 下

---

## 十三、代码格式

- 缩进：4 空格（Java 标准）
- 行宽：无硬限制，建议不超过 120 字符
- 大括号：K&R 风格（左括号不换行）
- 空行：逻辑块之间用空行分隔
- import：不使用通配符 `*`，每个类单独导入
- 注释：接口和公共方法使用 Javadoc，内部方法必要时使用行注释
- 文件头注释：`/* AI Interview Platform - Backend Application */`

---

## 十四、可复用模式（source-reuse）

### 14.1 PostgreSQL `TEXT[]` 标签更新模式（题库模块）

数组标签 CRUD 规范（配 GIN 索引 + `ANY()`/`@>` 查询）：

| 操作 | 模式 | 说明 |
|------|------|------|
| 加标签 | `array_append(tags, :tag)`，先 `NOT (:tag = ANY(tags))` 防重 | 添加单个标签 |
| 删标签 | `array_remove(tags, :tag)` | 从数组移除值 |
| 重命名/合并 | `array_replace(tags, :oldName, :newName)` | 批量替换 |

来源：QuestionBankTagService（question-bank change，2026-08-13）。

### 14.2 预设标签初始化模式

`@PostConstruct` 启动检查 `is_preset=true` 记录，不存在则插入预设标签（待复习/已掌握/重点/易错），幂等执行。

来源：预设标签初始化逻辑（question-bank change，2026-08-13）。

### 14.3 踩坑：`BusinessException` 取错误码

`BusinessException` 用 Lombok `@Getter`，取错误码用 **`getCode()`** 而非 `getErrorCode()`（后者不存在）。

### 14.4 踩坑：Jackson 3

项目 ObjectMapper 为 **Jackson 3**（`tools.jackson.databind.ObjectMapper`），非 `com.fasterxml.jackson`；测试编写、序列化配置导入时易踩坑。

<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->