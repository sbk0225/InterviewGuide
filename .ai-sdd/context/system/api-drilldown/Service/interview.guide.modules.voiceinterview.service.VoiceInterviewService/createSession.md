# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `VoiceInterviewService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.voiceinterview.service.VoiceInterviewService`
**源文件**: `app/src/main/java/.../VoiceInterviewService.java`
**业务描述**: 创建新的语音面试会话

## 方法签名

```java
@Transactional
public SessionResponseDTO createSession(CreateSessionRequest request)
```

## 业务说明

- 支持配置面试方向（skillId）、难度、简历关联、知识库绑定
- 自动确定初始面试阶段（INTRO → TECH → PROJECT → HR）
- 构建 `VoiceInterviewSessionEntity` 保存到数据库
- 写入 Redis 缓存（TTL 1 小时），用于快速读取

## 调用方式

```java
// 由 VoiceInterviewController.createSession 调用
@PostMapping("/voice-interview/sessions")
public Result<SessionResponseDTO> createSession(@Valid @RequestBody CreateSessionRequest request) {
    SessionResponseDTO session = voiceInterviewService.createSession(request);
    return Result.success(session);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request.skillId | `String` | 面试技能方向（可选，默认 `java`） |
| request.difficulty | `String` | 难度级别（可选，默认 `mid`） |
| request.llmProvider | `String` | LLM 供应商（可选） |
| request.resumeId | `Long` | 简历 ID（可选） |
| request.customJdText | `String` | 自定义 JD 文本（可选） |
| request.knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选） |
| request.introEnabled | `Boolean` | 是否启用自我介绍阶段 |
| request.techEnabled | `Boolean` | 是否启用技术面试阶段 |
| request.projectEnabled | `Boolean` | 是否启用项目深挖阶段 |
| request.hrEnabled | `Boolean` | 是否启用 HR 问题阶段 |
| request.plannedDuration | `Integer` | 计划时长（秒） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 创建成功 | `SessionResponseDTO` 包含 sessionId、WebSocket URL、阶段信息等 |