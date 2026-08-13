# saveSession

## 基本信息

**方法名**: `saveSession`
**原始接口**: `InterviewPersistenceService`
**层次**: Service（持久化层）
**实现类**: `interview.guide.modules.interview.service.InterviewPersistenceService`
**源文件**: `app/src/main/java/.../InterviewPersistenceService.java`
**业务描述**: 保存新的面试会话到数据库，支持简历关联和知识库绑定

## 方法签名

```java
@Transactional(rollbackFor = Exception.class)
public InterviewSessionEntity saveSession(String sessionId, Long resumeId,
                                          int totalQuestions,
                                          List<InterviewQuestionDTO> questions,
                                          String llmProvider,
                                          String skillId,
                                          String difficulty,
                                          List<Long> knowledgeBaseIds)
```

## 业务说明

- 构建 `InterviewSessionEntity`，序列化 questions JSON
- 简历可选：有 resumeId 时关联 `ResumeEntity`
- 知识库绑定：JSON 序列化冗余字段 + 写入关联表 `InterviewSessionKnowledgeBaseEntity`
- 事务回滚：任何异常触发完整回滚

## 调用方式

```java
// 由 InterviewSessionService.createSession 内部调用
persistenceService.saveSession(sessionId, request.resumeId(),
    questions.size(), questions, request.llmProvider(), skillId, difficulty, request.knowledgeBaseIds());
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| sessionId | `String` | 16 位面试会话 ID |
| resumeId | `Long` | 简历 ID（可选） |
| totalQuestions | `int` | 题目总数 |
| questions | `List<InterviewQuestionDTO>` | 面试问题列表 |
| llmProvider | `String` | LLM 供应商 |
| skillId | `String` | 技能方向 ID |
| difficulty | `String` | 难度级别 |
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 保存成功 | `InterviewSessionEntity` 持久化实体 |
| 序列化失败 | 抛出 `BusinessException(INTERNAL_ERROR)` |