# listProviders

## 基本信息

**方法名**: `listProviders`
**原始接口**: `LlmProviderConfigService`
**层次**: Service（业务逻辑层）
**实现类**: `interview.guide.modules.llmprovider.service.LlmProviderConfigService`
**源文件**: `app/src/main/java/.../LlmProviderConfigService.java`
**业务描述**: 列出所有 LLM 供应商配置，支持文件配置和数据库配置两种模式

## 方法签名

```java
public List<ProviderDTO> listProviders()
```

## 业务说明

- 读锁保护，支持并发读取
- 非数据库模式：从 `LlmProviderProperties` 的 YAML 配置读取供应商列表
- 数据库模式：从 `LlmProviderRepository` 查询所有记录，从 `LlmGlobalSettingEntity` 获取默认供应商
- 返回的 API Key 经过脱敏处理（`maskApiKey`）

## 调用方式

```java
// 由 LlmProviderController.listProviders 调用
@GetMapping("/llm-providers")
public Result<List<ProviderDTO>> listProviders() {
    List<ProviderDTO> providers = llmProviderConfigService.listProviders();
    return Result.success(providers);
}
```

## 参数说明

无参数

## 返回值

| 情况 | 返回值 |
|------|--------|
| 查询成功 | `List<ProviderDTO>` 包含 id、baseUrl、maskedApiKey、model、embeddingModel、isDefault 等 |
| 无配置 | 空列表 |