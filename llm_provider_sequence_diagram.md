```mermaid
sequenceDiagram
    participant Client as 前端
    participant Controller as LlmProviderController
    participant ConfigService as LlmProviderConfigService
    participant Registry as LlmProviderRegistry
    participant Encryption as ApiKeyEncryptionService
    participant ProviderRepo as LlmProviderRepository
    participant GlobalRepo as LlmGlobalSettingRepository
    participant Cache as ConcurrentHashMap
    participant LLM as OpenAiApi

    Note over Client,LLM: 创建Provider流程（数据库模式）
    Client->>Controller: POST /api/llm-provider
    Controller->>ConfigService: createProvider(request)
    ConfigService->>ConfigService: rwLock.writeLock()
    ConfigService->>ProviderRepo: existsById(providerId)
    
    alt Provider已存在
        ProviderRepo-->>ConfigService: true
        ConfigService->>ConfigService: throw PROVIDER_ALREADY_EXISTS
        ConfigService-->>Controller: BusinessException
        Controller-->>Client: Result.error()
    else Provider不存在
        ProviderRepo-->>ConfigService: false
        ConfigService->>Encryption: encrypt(apiKey)
        Encryption-->>ConfigService: EncryptedValue(nonce, ciphertext)
        ConfigService->>ProviderRepo: save(LlmProviderEntity)
        ProviderRepo-->>ConfigService: void
        ConfigService->>Registry: reload()
        Registry->>Cache: clear()
        Registry-->>ConfigService: void
        ConfigService->>ConfigService: rwLock.writeLock().unlock()
        ConfigService-->>Controller: void
        Controller-->>Client: Result.success()
    end

    Note over Client,LLM: 获取ChatClient流程（缓存机制）
    Client->>Controller: 使用Provider调用LLM
    Controller->>Registry: getChatClient(providerId)
    Registry->>Cache: computeIfAbsent(providerId)
    
    alt 缓存命中
        Cache-->>Registry: ChatClient
        Registry-->>Controller: ChatClient
    else 缓存未命中
        Cache-->>Registry: null
        Registry->>Registry: createChatClient(providerId)
        Registry->>Registry: loadProviderOrThrow(providerId)
        Registry->>ProviderRepo: findById(providerId)
        ProviderRepo-->>Registry: LlmProviderEntity
        Registry->>Encryption: decrypt(nonce, ciphertext)
        Encryption-->>Registry: plainApiKey
        Registry->>Registry: buildChatModel(providerId)
        Registry->>LLM: ApiPathResolver.buildOpenAiApi(baseUrl, apiKey)
        LLM-->>Registry: OpenAiApi
        Registry->>Registry: new OpenAiChatModel(api, options)
        Registry->>Registry: buildDefaultAdvisors(providerId)
        Registry->>Cache: put(providerId, ChatClient)
        Registry-->>Controller: ChatClient
    end

    Note over Client,LLM: 更新Provider流程
    Client->>Controller: PUT /api/llm-provider/{id}
    Controller->>ConfigService: updateProvider(id, request)
    ConfigService->>ConfigService: rwLock.writeLock()
    ConfigService->>ProviderRepo: findById(id)
    ProviderRepo-->>ConfigService: LlmProviderEntity
    
    alt 更新API密钥
        ConfigService->>Encryption: encrypt(newApiKey)
        Encryption-->>ConfigService: EncryptedValue
        ConfigService->>ConfigService: entity.setApiKeyNonce/setApiKeyCiphertext
    end
    
    ConfigService->>ConfigService: 更新其他字段(baseUrl, model, etc.)
    ConfigService->>ProviderRepo: save(entity)
    ProviderRepo-->>ConfigService: void
    ConfigService->>Registry: reload()
    Registry->>Cache: clear()
    Registry-->>ConfigService: void
    ConfigService->>ConfigService: rwLock.writeLock().unlock()
    ConfigService-->>Controller: void
    Controller-->>Client: Result.success()

    Note over Client,LLM: 测试Provider连接流程
    Client->>Controller: POST /api/llm-provider/{id}/test
    Controller->>ConfigService: testProvider(id)
    ConfigService->>ConfigService: rwLock.readLock()
    ConfigService->>ProviderRepo: findById(id)
    ProviderRepo-->>ConfigService: LlmProviderEntity
    ConfigService->>Encryption: decrypt(nonce, ciphertext)
    Encryption-->>ConfigService: plainApiKey
    ConfigService->>LLM: 构建OpenAiApi并发送测试请求
    alt 连接成功
        LLM-->>ConfigService: 200 OK
        ConfigService->>ConfigService: rwLock.readLock().unlock()
        ConfigService-->>Controller: ProviderTestResult(success)
        Controller-->>Client: Result.success(result)
    else 连接失败
        LLM-->>ConfigService: Error
        ConfigService->>ConfigService: rwLock.readLock().unlock()
        ConfigService-->>Controller: ProviderTestResult(failure)
        Controller-->>Client: Result.success(result)
    end

    Note over Client,LLM: 设置默认Provider流程
    Client->>Controller: POST /api/llm-provider/default
    Controller->>ConfigService: updateDefaultProvider(request)
    ConfigService->>ConfigService: rwLock.writeLock()
    ConfigService->>ProviderRepo: findById(providerId)
    ProviderRepo-->>ConfigService: LlmProviderEntity
    ConfigService->>GlobalRepo: findById(SINGLETON_ID)
    GlobalRepo-->>ConfigService: LlmGlobalSettingEntity
    ConfigService->>ConfigService: setting.setDefaultChatProviderId(providerId)
    ConfigService->>GlobalRepo: save(setting)
    GlobalRepo-->>ConfigService: void
    ConfigService->>Registry: reload()
    Registry->>Cache: clear()
    Registry-->>ConfigService: void
    ConfigService->>ConfigService: rwLock.writeLock().unlock()
    ConfigService-->>Controller: void
    Controller-->>Client: Result.success()

    Note over Client,LLM: 删除Provider流程
    Client->>Controller: DELETE /api/llm-provider/{id}
    Controller->>ConfigService: deleteProvider(id)
    ConfigService->>ConfigService: rwLock.writeLock()
    ConfigService->>ProviderRepo: findById(id)
    ProviderRepo-->>ConfigService: LlmProviderEntity
    
    alt Provider是内置的或默认的
        ConfigService->>ConfigService: throw PROVIDER_DELETE_NOT_ALLOWED
        ConfigService-->>Controller: BusinessException
        Controller-->>Client: Result.error()
    else 允许删除
        ProviderRepo-->>ConfigService: void
        ConfigService->>ProviderRepo: deleteById(id)
        ProviderRepo-->>ConfigService: void
        ConfigService->>Registry: reload()
        Registry->>Cache: clear()
        Registry-->>ConfigService: void
        ConfigService->>ConfigService: rwLock.writeLock().unlock()
        ConfigService-->>Controller: void
        Controller-->>Client: Result.success()
    end
```