# getSession

## 基本信息

**方法名**: `getSession`
**原始接口**: `InterviewSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewSessionService`
**源文件**: `app/src/main/java/.../InterviewSessionService.java`
**业务描述**: 获取面试会话信息，优先从 Redis 缓存读取，未命中则从数据库恢复

## 方法签名

```java
public InterviewSessionDTO getSession(String sessionId)
```

## 业务说明

- 先从 Redis 缓存获取 `CachedSession`，如果命中直接返回 DTO
- 缓存未命中时从数据库恢复，反序列化 questions JSON 并重建 Redis 缓存
- 如果数据库中也找不到，抛出 `BusinessException(ErrorCode.INTERVIEW_SESSION_NOT_FOUND)`

## 调用方式

```java
// 由 InterviewController.getSession 调用
@GetMapping("/sessions/{sessionId}")
public Result<InterviewSessionDTO> getSession(@PathVariable String sessionId) {
    InterviewSessionDTO session = interviewSessionService.getSession(sessionId);
    return Result.success(session);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 16 位面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 会话存在 | `InterviewSessionDTO` 包含会话详情和题目列表 |
| 会话不存在 | 抛出 `BusinessException(INTERVIEW_SESSION_NOT_FOUND)` |