# listSessions

## 基本信息

**方法名**: `listSessions`
**原始接口**: `RagChatSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.RagChatSessionService`
**源文件**: `app/src/main/java/.../RagChatSessionService.java`
**业务描述**: 获取 RAG 聊天会话列表（置顶优先，按更新时间倒序）

## 方法签名

```java
public List<SessionListItemDTO> listSessions()
```

## 业务说明

- 查询所有会话，按 `isPinned` 置顶优先，再按 `updatedAt` 降序排列
- 不包含会话消息内容，仅返回会话元信息

## 调用方式

```java
// 由 RagChatController.listSessions 调用
@GetMapping("/rag-chat/sessions")
public Result<List<SessionListItemDTO>> listSessions() {
    List<SessionListItemDTO> sessions = ragChatSessionService.listSessions();
    return Result.success(sessions);
}
```

## 参数说明

无参数

## 返回值

| 情况 | 返回值 |
|------|--------|
| 查询成功 | `List<SessionListItemDTO>` 会话列表 |
| 无会话 | 空列表 |