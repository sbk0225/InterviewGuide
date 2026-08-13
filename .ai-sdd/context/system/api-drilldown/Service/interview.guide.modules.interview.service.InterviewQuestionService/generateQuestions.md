# generateQuestions

## 基本信息

**方法名**: `generateQuestions`
**原始接口**: `InterviewQuestionService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.interview.service.InterviewQuestionService`
**源文件**: `app/src/main/java/.../InterviewQuestionService.java`
**业务描述**: 生成面试题目（无简历模式 / 有简历并行出题 / 降级兜底）

## 方法签名

```java
public List<InterviewQuestionDTO> generateQuestionsBySkill(
    String llmProvider,
    String skillId,
    String difficulty,
    String resumeText,
    int questionCount,
    List<HistoricalQuestion> historicalQuestions,
    List<CategoryDTO> customCategories,
    String jdText,
    List<Long> knowledgeBaseIds)
```

## 业务说明

- 无简历模式：单次调用 `generateDirectionOnly` 生成全部方向题
- 有简历模式：并行生成简历题（60%）和方向题（40%），使用虚拟线程
- 支持知识库 RAG 检索：通过 `KnowledgeBaseVectorService` 检索相关文档拼入 prompt
- 支持历史问题去重：传入 `historicalQuestions` 避免重复出题
- 支持自定义分类和 JD 文本
- 降级兜底：任一分支失败不影响另一分支，双向失败时使用预置问题回退

## 调用方式

```java
// 由 InterviewSessionService.createSession 内部调用
List<InterviewQuestionDTO> questions = questionService.generateQuestionsBySkill(
    request.llmProvider(),
    skillId,
    difficulty,
    request.resumeText(),
    request.questionCount(),
    historicalQuestions,
    request.customCategories(),
    request.jdText(),
    request.knowledgeBaseIds()
);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| llmProvider | `String` | LLM 供应商名称 |
| skillId | `String` | 面试技能方向 ID |
| difficulty | `String` | 难度级别（junior/mid/senior） |
| resumeText | `String` | 简历文本（可选，为空时无简历模式） |
| questionCount | `int` | 题目总数 |
| historicalQuestions | `List<HistoricalQuestion>` | 历史问题列表（用于去重） |
| customCategories | `List<CategoryDTO>` | 自定义分类（可选） |
| jdText | `String` | JD 文本（可选） |
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 生成成功 | `List<InterviewQuestionDTO>` 包含问题文本、分类、追问题等 |
| 部分失败 | 降级至另一分支或全量方向题 |
| 完全失败 | 预置兜底问题列表 |