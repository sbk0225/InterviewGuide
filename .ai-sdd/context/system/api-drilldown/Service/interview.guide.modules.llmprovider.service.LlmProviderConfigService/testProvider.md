# testProvider

## 基本信息

**方法名**: `testProvider`
**原始接口**: `LlmProviderConfigService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.llmprovider.service.LlmProviderConfigService`
**源文件**: `app/src/main/java/.../LlmProviderConfigService.java`
**业务描述**: 测试指定 LLM 供应商的连接可用性

## 方法签名

```java
public ProviderTestResult testProvider(String id)
```

## 业务说明

- 读锁保护
- 非数据库模式：从 YAML 配置加载供应商信息
- 数据库模式：从数据库加载并解密 API Key
- 执行实际连接测试（调用 `doTestProvider` 方法）
- 返回测试结果包含成功状态和消息

## 调用方式

```java
// 由 LlmProviderController.testProvider 调用
@PostMapping("/llm-providers/{id}/test")
public Result<ProviderTestResult> testProvider(@PathVariable String id) {
    ProviderTestResult result = llmProviderConfigService.testProvider(id);
    return Result.success(result);
}
```

## 参数说明

| 参数 | 类型 | 说明 |
|------|------|------|
| id | `String` | 供应商 ID（如 dashscope、glm 等） |

## 返回值

| 情况 | 返回值 |
|------|--------|
| 连接成功 | `ProviderTestResult` 包含 `success=true` 和提示消息 |
| 连接失败 | `ProviderTestResult` 包含 `success=false` 和错误消息 |
| 供应商不存在 | 抛出 `BusinessException` |