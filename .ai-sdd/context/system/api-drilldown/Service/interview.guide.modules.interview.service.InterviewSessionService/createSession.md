# createSession

## 基本信息

**方法名**: `createSession`
**原始接口**: `InterviewSessionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewSessionService`
**源文件**: `app/src/main/java/.../InterviewSessionService.java`
**业务描述**: 创建新的面试会话，支持 resume 关联和知识库绑定

## 方法签名

```java
public InterviewSessionDTO createSession(CreateInterviewRequest request)
```

## 业务说明

- 如果指定了 `resumeId` 且未强制创建（`forceCreate` 为空或 false），会先检查是否有未完成的会话，存在则直接返回现有会话
- 自动生成 16 位 sessionId，使用 `skillId` 和 `difficulty` 默认值（可为空）
- 通过 `InterviewQuestionService` 生成面试题目，支持简历文本、知识库增强、历史问题去重
- 会话保存到 Redis 缓存（主存储）和数据库（持久化兜底）
- 支持知识库 ID 列表绑定（JSON 序列化存储）

## 调用方式

```java
// 由 InterviewController.createSession 调用
@PostMapping("/sessions")
public Result<InterviewSessionDTO> createSession(@Valid @RequestBody CreateInterviewRequest request) {
    InterviewSessionDTO session = interviewSessionService.createSession(request);
    return Result.success(session);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| request.resumeId | `Long` | 简历 ID（可选） |
| request.forceCreate | `Boolean` | 是否强制创建新会话（可选） |
| request.skillId | `String` | 面试技能方向 ID（可选，默认 `java`） |
| request.difficulty | `String` | 难度级别（可选，默认 `mid`） |
| request.questionCount | `Integer` | 题目数量 |
| request.resumeText | `String` | 简历文本（可选） |
| request.llmProvider | `String` | LLM 供应商（可选） |
| request.knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选） |
| request.customCategories | `List<CategoryDTO>` | 自定义分类（可选） |
| request.jdText | `String` | JD 文本（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 创建成功 | `InterviewSessionDTO` 包含 sessionId、题目列表、状态等 |
| 存在未完成会话（非强制） | 返回已有会话的 DTO |
| 参数校验失败 | 抛出 `BusinessException` |

## 出题模式路由（questionMode）

`createSession()` 按 `questionMode` 路由出题策略（question-bank change，2026-08-13）：

| questionMode | 路由方法 |
|--------------|----------|
| `llm_only`（默认） | `generateQuestionsBySkill()` — 纯 LLM 出题 |
| `from_bank` | `generateQuestionsFromBank()` — 从题库出题 |
| `hybrid` | `generateHybridQuestions()` — 混合出题 |

> 收藏状态查询约定（D2）：检查某题是否已收藏用 `GET /api/question-bank/by-session?sessionId=&questionIndex=`，返回 null 表示未收藏。

<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->