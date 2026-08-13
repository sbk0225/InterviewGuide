# deleteSession

## 基本信息

**方法名**: `deleteSession`
**原始接口**: `RagChatSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.RagChatSessionService`
**源文件**: `app/src/main/java/.../RagChatSessionService.java`
**业务描述**: 删除 RAG 聊天会话（级联删除关联消息）

## 方法签名

```java
@Transactional
public void deleteSession(Long sessionId)
```

## 业务说明

- 先检查会话是否存在，不存在时抛出 `BusinessException(NOT_FOUND)`
- 通过 JPA 级联删除关联的 `RagChatMessageEntity`
- 不可恢复，删除前应由前端确认

## 调用方式

```java
// 由 RagChatController 调用（通过 DELETE 请求）
@DeleteMapping("/rag-chat/sessions/{sessionId}")
public Result<Void> deleteSession(@PathVariable Long sessionId) {
    ragChatSessionService.deleteSession(sessionId);
    return Result.success();
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `Long` | RAG 会话 ID |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 删除成功 | `void` |
| 会话不存在 | 抛出 `BusinessException(NOT_FOUND)` |