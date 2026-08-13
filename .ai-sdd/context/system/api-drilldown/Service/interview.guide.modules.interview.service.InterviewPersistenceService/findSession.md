# findSession

## 基本信息

**方法名**: `findSession`
**原始接口**: `InterviewPersistenceService`
**层次**: Service（持久化层）
**实现类**: `interview.guide.modules.interview.service.InterviewPersistenceService`
**源文件**: `app/src/main/java/.../InterviewPersistenceService.java`
**业务描述**: 根据会话 ID 查找面试会话

## 方法签名

```java
public Optional<InterviewSessionEntity> findBySessionId(String sessionId)
```

## 业务说明

- 直接委托 `InterviewSessionRepository.findBySessionId` 查询
- 返回 `Optional`，调用方自行处理空值

## 调用方式

```java
// 由 InterviewSessionService 多处调用
Optional<InterviewSessionEntity> entityOpt = persistenceService.findBySessionId(sessionId);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 面试会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 会话存在 | `Optional<InterviewSessionEntity>` 包含实体 |
| 会话不存在 | `Optional.empty()` |