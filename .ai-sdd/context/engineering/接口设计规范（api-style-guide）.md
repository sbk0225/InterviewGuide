<!--
【文档说明】
承载内容：AI面试平台 REST API 设计规范。
适用范围：specs/design/tasks/apply 阶段用于新增或修改接口。
填充指引：由实际 Controller 代码和 DTO 扫描补充。
加载建议：命中新接口、接口复用、参数契约或返回码时加载。
-->
# AI 面试平台 — 接口设计规范

> 协议：HTTP/HTTPS · 格式：JSON · 文档：SpringDoc OpenAPI (Swagger)

---

## 一、URL 设计

### 1.1 命名规范

```
GET    /api/{module}/{resource}           # 列表
GET    /api/{module}/{resource}/{id}      # 详情
POST   /api/{module}/{resource}           # 创建
PUT    /api/{module}/{resource}/{id}      # 更新
DELETE /api/{module}/{resource}/{id}      # 删除
```

### 1.2 现有接口一览

| 方法 | 路径 | 模块 | 说明 |
|------|------|------|------|
| GET | `/api/interview/sessions` | interview | 面试会话列表 |
| POST | `/api/interview/sessions` | interview | 创建面试会话（入参新增 knowledgeBaseIds: List<Long>, 可选） |
| GET | `/api/interview/sessions/{id}` | interview | 获取会话详情（出参新增 knowledgeBaseIds: List<Long>, knowledgeBaseDegraded: boolean） |
| DELETE | `/api/interview/sessions/{id}` | interview | 删除会话 |
| POST | `/api/interview/sessions/{id}/answers` | interview | 提交答案 |
| GET | `/api/interview/sessions/{id}/report` | interview | 获取评估报告 |
| GET | `/api/interview/skills` | interview | 面试方向列表 |
| POST | `/api/voice-interview/sessions` | voiceinterview | 创建语音面试（入参新增 knowledgeBaseIds: List<Long>, 可选） |
| GET | `/api/voice-interview/sessions/{id}` | voiceinterview | 语音面试详情 |
| GET | `/api/knowledgebase/list` | knowledgebase | 知识库列表 |
| POST | `/api/knowledgebase/upload` | knowledgebase | 上传知识库 |
| GET | `/api/knowledgebase/{id}` | knowledgebase | 知识库详情 |
| DELETE | `/api/knowledgebase/{id}` | knowledgebase | 删除知识库 |
| PUT | `/api/knowledgebase/{id}` | knowledgebase | 更新知识库 |
| GET | `/api/knowledgebase/categories` | knowledgebase | 分类列表 |
| POST | `/api/knowledgebase/query` | knowledgebase | RAG 查询 |
| POST | `/api/resume/upload` | resume | 上传简历 |
| GET | `/api/resume/list` | resume | 简历列表 |
| GET | `/api/resume/{id}` | resume | 简历详情 |
| DELETE | `/api/resume/{id}` | resume | 删除简历 |
| GET | `/api/resume/{id}/analysis` | resume | 简历分析结果 |
| GET | `/api/schedule/list` | interviewschedule | 日程列表 |
| POST | `/api/schedule/parse` | interviewschedule | 解析日程 |
| GET | `/api/llm-provider` | llmprovider | LLM 提供商列表 |
| POST | `/api/llm-provider` | llmprovider | 新增提供商 |

---

## 二、请求规范

### 2.1 请求体

```java
// 使用 Java record 或 class + @Valid
// d:\SSM\repository\InterviewGuide\app\src\main\java\interview\guide\modules\interview\model\CreateInterviewRequest.java
public record CreateInterviewRequest(
    String llmProvider,
    String skillId,
    String difficulty,
    Integer questionCount,
    Long resumeId,
    String customJdText,
    Boolean forceCreate,
    List<Long> knowledgeBaseIds  // 可选，关联知识库ID列表，为空时沿用纯LLM出题
) {}

**规则：**
- 使用 Java record 作为 DTO（简洁、不可变）
- 必填字段在 Controller 层手动校验或使用 `@Valid`
- 文件上传使用 `@RequestParam MultipartFile`
- knowledgeBaseIds 为可选字段，默认 null/empty，不选择知识库时不影响现有流程

### 2.2 路径参数与查询参数

```java
@GetMapping("/api/interview/sessions/{sessionId}")
public Result<InterviewSessionDTO> getSession(@PathVariable String sessionId) { ... }

@GetMapping("/api/knowledgebase/list")
public Result<List<KnowledgeBaseListItemDTO>> getAllKnowledgeBases(
    @RequestParam(required = false) String sortBy,
    @RequestParam(required = false) String vectorStatus) { ... }
```

---

## 三、响应规范

### 3.1 统一响应体

```json
// 成功
{"code": 200, "message": "success", "data": {...}}

// 失败
{"code": 3001, "message": "面试会话不存在", "data": null}
```

### 3.2 错误码体系

| 范围 | 模块 | 示例 |
|------|------|------|
| 1xxx | 通用 | 400 参数错误, 404 资源不存在, 500 服务器错误 |
| 2xxx | 简历 | 2001 简历不存在, 2006 文件类型不支持 |
| 3xxx | 面试 | 3001 会话不存在, 3006 问题生成失败 |
| 4xxx | 存储 | 4001 文件上传失败 |
| 5xxx | 导出 | 5001 PDF 导出失败 |
| 6xxx | 知识库 | 6001 知识库不存在, 6006 向量化失败 |
| 7xxx | AI 服务 | 7001 AI 不可用, 7002 超时, 7004 密钥无效 |

### 3.3 流式响应（SSE）

```java
@PostMapping(value = "/api/knowledgebase/query", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
public Flux<QueryResponse> query(@RequestBody QueryRequest request) { ... }
```

---

## 四、Controller 编码模板

```java
@Slf4j
@RestController
@RequiredArgsConstructor
@Tag(name = "模块中文名", description = "模块功能描述")
public class XxxController {

    private final XxxService xxxService;

    @GetMapping("/api/xxx")
    public Result<List<XxxDTO>> list() {
        return Result.success(xxxService.list());
    }

    @PostMapping("/api/xxx")
    @RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 5)
    public Result<XxxDTO> create(@RequestBody @Valid CreateXxxRequest request) {
        log.info("创建xxx: {}", request);
        return Result.success(xxxService.create(request));
    }
}
```

---

## 五、WebSocket 接口

语音面试模块使用 WebSocket 进行实时通信：

- 端点：`ws://host/ws/voice-interview/{sessionId}`
- 协议：JSON 消息（`WebSocketControlMessage`, `WebSocketSubtitleMessage`）
- 管理：`VoiceInterviewWebSocketHandler` + `WebSocketConfig`

---

## 六、禁止项

- 禁止在 Controller 中直接返回 Entity（必须转换为 DTO）
- 禁止在 GET 请求中使用 `@RequestBody`
- 禁止接口路径使用动词（如 `/getUser`, `/createOrder`）
- 禁止暴露内部异常堆栈给前端