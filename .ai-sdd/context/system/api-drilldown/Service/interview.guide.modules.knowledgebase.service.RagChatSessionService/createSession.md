# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `RagChatSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.knowledgebase.service.RagChatSessionService`
**源文件**: `app/src/main/java/.../RagChatSessionService.java`
**业务描述**: 创建 RAG 知识库聊天会话

## 方法签名

```java
@Transactional
public SessionDTO createSession(CreateSessionRequest request)
```

## 业务说明

- 验证所有知识库 ID 是否存在，不存在时抛出 `BusinessException(NOT_FOUND)`
- 自动生成会话标题：单知识库使用知识库名，多知识库使用 `N 个知识库对话`
- 保存 `RagChatSessionEntity` 到数据库，包含知识库关联

## 调用方式

```java
// 由 RagChatController.createSession 调用
@PostMapping("/rag-chat/sessions")
public Result<SessionDTO> createSession(@Valid @RequestBody CreateSessionRequest request) {
    SessionDTO session = ragChatSessionService.createSession(request);
    return Result.success(session);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request.title | `String` | 会话标题（可选，为空时自动生成） |
| request.knowledgeBaseIds | `List<Long>` | 知识库 ID 列表 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 创建成功 | `SessionDTO` 包含 id、title、createdAt 等 |
| 部分知识库不存在 | 抛出 `BusinessException(NOT_FOUND)` |