# buildEvaluationKnowledgeContext

## 基本信息

**方法名**: `buildEvaluationKnowledgeContext`
**原始接口**: `UnifiedEvaluationService`
**层次**: Service（通用评估层）
**实现类**: `interview.guide.common.evaluation.UnifiedEvaluationService`
**源文件**: `app/src/main/java/.../UnifiedEvaluationService.java`
**业务描述**: 构建评估阶段的知识库 RAG 上下文，通过向量检索获取与问答记录相关的知识片段

## 方法签名

```java
public String buildEvaluationKnowledgeContext(List<Long> knowledgeBaseIds, List<QaRecord> qaRecords)
```

## 业务说明

- 当 `knowledgeBaseIds` 不为空时，从问答记录中提取关键词（问题+类别）
- 通过 `KnowledgeBaseVectorService` 进行向量检索，获取相关文档片段
- 将检索结果拼接为上下文文本，供 LLM 评估时参考
- 如果知识库检索不可用，返回 null

## 调用方式

```java
// 由 UnifiedEvaluationService.evaluate 内部调用
String knowledgeContext = buildEvaluationKnowledgeContext(knowledgeBaseIds, qaRecords);
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| knowledgeBaseIds | `List<Long>` | 知识库 ID 列表（可选，null 或空时跳过检索） |
| qaRecords | `List<QaRecord>` | 问答记录列表，用于提取检索关键词 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 检索成功 | `String` 包含知识片段文本，用于拼接 referenceContext |
| 无知识库或无问答 | `null` |