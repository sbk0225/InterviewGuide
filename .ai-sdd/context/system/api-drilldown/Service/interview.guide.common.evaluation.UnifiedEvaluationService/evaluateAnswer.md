# evaluateAnswer

## 基本信息

**方法名**: `evaluateAnswer`
**原始接口**: `UnifiedEvaluationService`
**层次**: Service（通用评估层）
**实现类**: `interview.guide.common.evaluation.UnifiedEvaluationService`
**源文件**: `app/src/main/java/.../UnifiedEvaluationService.java`
**业务描述**: 统一评估面试答案（文字和语音面试通用），支持分批评估 + 结构化输出 + 二次汇总 + 降级兜底

## 方法签名

```java
public EvaluationReport evaluate(ChatClient chatClient,
                                 String sessionId,
                                 List<QaRecord> qaRecords,
                                 String resumeText)
public EvaluationReport evaluate(ChatClient chatClient,
                                 String sessionId,
                                 List<QaRecord> qaRecords,
                                 String resumeText,
                                 String referenceContext)
public EvaluationReport evaluate(ChatClient chatClient,
                                 String sessionId,
                                 List<QaRecord> qaRecords,
                                 String resumeText,
                                 String referenceContext,
                                 List<Long> knowledgeBaseIds)
```

## 业务说明

- 三个重载方法，逐步增加参数：`referenceContext` 和 `knowledgeBaseIds`
- 支持知识库 RAG 增强：通过 `buildEvaluationKnowledgeContext` 检索知识片段拼入参考上下文
- 分批评估：按 `evaluationBatchSize` 将问答记录分批，逐批调用 LLM 结构化输出
- 合并批次结果：合并各批次的评估分数、评语、优势和改进建议
- 二次汇总：将合并后的结果再次提交 LLM 生成最终的综合评语
- 降级兜底：任一环节失败不影响整体，提供零分降级和兜底评语

## 调用方式

```java
// 文字面试评估（AnswerEvaluationService 调用）
EvaluationReport report = unifiedEvaluationService.evaluate(
    chatClient, sessionId, qaRecords, resumeText, referenceContext, knowledgeBaseIds
);

// 语音面试评估（VoiceInterviewEvaluationService 调用）
EvaluationReport report = unifiedEvaluationService.evaluate(
    chatClient, sessionIdStr, qaRecords, null, referenceContext, knowledgeBaseIds
);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| chatClient | `ChatClient` | Spring AI 聊天客户端 |
| sessionId | `String` | 会话 ID（用于日志） |
| qaRecords | `List<QaRecord>` | 问答记录列表 |
| resumeText | `String` | 简历文本（可选，超长截断至 3000 字符） |
| referenceContext | `String` | 参考基线（可选，超长截断至 6000 字符） |
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选，用于评估阶段 RAG 增强） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 评估成功 | `EvaluationReport` 包含总分、分类评分、问题详情、优势、改进建议、参考答案 |
| 部分批次失败 | 失败批次以 0 分兜底，其余正常合并 |
| 完全失败 | 提供降级兜底评语 |