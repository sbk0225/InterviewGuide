# updateProvider

## 基本信息

**方法名**: `updateProvider`
**原始接口**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**层次**: `Controller`
**实现类**: `interview.guide.modules.llmprovider.controller.LlmProviderController`
**源文件**: `app/src/main/java/interview/guide/modules/llmprovider/controller/LlmProviderController.java`
**业务描述**: 更新 LLM 供应商配置

## 方法签名

```java
@PutMapping("/api/llm-provider/{id}")
@RateLimit(dimension = RateLimit.Dimension.GLOBAL, count = 5)
public Result<Void> updateProvider(@PathVariable String id,
    @RequestBody UpdateProviderRequest request)
```

## 业务说明

更新指定 LLM 供应商的配置信息，如 API Key、模型名称、端点地址等。

## 调用方式

Spring Boot REST Controller，通过 HTTP PUT 调用：

```java
// HTTP PUT /api/llm-provider/{id}
// Content-Type: application/json
// Body: {"apiKey": "...", "modelName": "gpt-4", ...}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `String` | 供应商 ID（路径变量） |
| request | `UpdateProviderRequest` | 更新请求，包含 API Key、模型配置等 |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 成功 | `Result.success()` |