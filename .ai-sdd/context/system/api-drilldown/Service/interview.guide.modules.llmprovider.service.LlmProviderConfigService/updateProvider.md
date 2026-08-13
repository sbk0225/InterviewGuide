# updateProvider

## 基本信息

**方法名**: `updateProvider`
**原始接口**: `LlmProviderConfigService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.llmprovider.service.LlmProviderConfigService`
**源文件**: `app/src/main/java/.../LlmProviderConfigService.java`
**业务描述**: 更新 LLM 供应商配置

## 方法签名

```java
@Transactional
public void updateProvider(String id, UpdateProviderRequest request)
```

## 业务说明

- 写锁保护，防止并发更新
- 非数据库模式：更新 YAML 和 .env 文件
- 数据库模式：更新 `LlmProviderEntity` 字段，API Key 加密存储
- 可更新字段：baseUrl、model、apiKey、embeddingModel、embeddingDimensions、supportsEmbedding、temperature
- 更新后调用 `LlmProviderRegistry.reload()` 刷新运行时注册表

## 调用方式

```java
// 由 LlmProviderController.updateProvider 调用
@PutMapping("/llm-providers/{id}")
public Result<Void> updateProvider(@PathVariable String id, @Valid @RequestBody UpdateProviderRequest request) {
    llmProviderConfigService.updateProvider(id, request);
    return Result.success();
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `String` | 供应商 ID（如 dashscope、glm 等） |
| request.baseUrl | `String` | API 基础地址（可选） |
| request.model | `String` | 模型名称（可选） |
| request.apiKey | `String` | API Key（可选，更新时重新加密） |
| request.embeddingModel | `String` | Embedding 模型名称（可选） |
| request.embeddingDimensions | `Integer` | Embedding 向量维度（可选） |
| request.supportsEmbedding | `Boolean` | 是否支持 Embedding（可选） |
| request.temperature | `Double` | 温度参数（可选） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 更新成功 | `void` |
| 供应商不存在 | 抛出 `BusinessException` |
| 参数校验失败 | 抛出 `BusinessException(BAD_REQUEST)` |