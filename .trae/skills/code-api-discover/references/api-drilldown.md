# Drilldown 子流程：服务/API 方法深度下钻

本文档是 `code-api-discover` 的子流程参考，**不是独立 skill**。在 `code-api-discover` Step 6 中按需读取并按以下步骤完整执行。

对单个服务/API 方法做全链路深度分析，递归追踪每一层的调用关系，最终输出完整的调用链、数据表清单和业务语义推理；完成后把生成的方法文档沉淀到本地 `api-drilldown` 资料库，并更新对应 README 索引供后续检索。

**适用接口范围**：后端对前端暴露的接口（如 HTTP/RPC/BFF 层）、后端各层次对上层或外部系统暴露的接口（如 Service、DAO、Adapter、外部集成适配层等）。

---

## 输入

### 必选

| 参数        | 说明                  | 示例                |
| ----------- | --------------------- | ------------------- |
| 方法名      | 要分析的方法名称      | `queryDomainItem`  |

### 可选

| 参数             | 默认值              | 说明                                                                       |
| ---------------- | ------------------- | -------------------------------------------------------------------------- |
| 接口/类名        | 自动发现            | 指定入口接口或实现类（如 `IExampleService`），避免歧义                |
| mode             | `simple`            | 输出模式：`simple`（基本信息、签名、调用方式、业务流程概述）/ `deep`（全量） |
| root             | 读 profile 推断    | 后端代码根目录（`repositories[].path`，type=backend） |
| max-depth        | `6`                 | 最大递归追踪深度（仅 `deep` 模式有效）                                     |
| output-dir       | 见步骤 5            | 输出根目录，按 `context_overrides.api_drilldown_paths[0]` 解析，默认 `.ai-sdd/context/system/api-drilldown/` |
| module           | 读 profile 推断     | API 层次目录名（从 profile 的层次 alias/name/kind 派生） |
| source-iface     | 自动推导            | 显式指定原始接口/类全限定名（用于子目录命名）              |

### 模式说明

| 模式     | 触发方式             | 生成章节                                                           | 执行步骤         |
| -------- | -------------------- | ------------------------------------------------------------------ | ---------------- |
| `simple` | 默认                 | 基本信息、方法签名、调用方式、业务流程概述                         | 1 -> 2 -> 5（精简）|
| `deep`   | 显式 `mode=deep`     | 以上全部 + 调用链、数据库表、返回值结构                            | 1 -> 2 -> 3 -> 4 -> 5（完整）|

---

## 前置准备：读取 project-profile.yaml

从工作区根读取 `project-profile.yaml`，提取以下字段：

| 字段                              | 用途                                                               |
| --------------------------------- | ------------------------------------------------------------------ |
| `project.name`                    | 项目标识，用于报告和本地文档元数据                          |
| `repositories[type=backend]`（及 fullstack 后端模块） | `path` -> 后端代码根；按主流程解析出的 `resolved_gitnexus_repo` -> GitNexus `repo` 参数。**不含** `type=components`（无 CSF 接口） |
| `architecture.backend_layers[]`   | 推断 `api_level`（与 `name`、`alias` 或 `kind` 匹配）|

> **若 profile 缺失或字段不完整**：先提示用户补全 `project-profile.yaml`，不得用占位符或推断值替代。

---

## 步骤

### 1. 定位目标方法

使用 GitNexus 定位目标方法的符号（`<repo>` = 主流程解析出的 `resolved_gitnexus_repo`）：

```
mcp__gitnexus__context({name: "<methodName>", repo: "<repo>"})
```

- 如返回 `ambiguous`，从候选列表中选择**实现类**（如 `*Impl` / `*ServiceImpl`）中的方法，优先入口层（如 `appsrc/` / `inter/` 包路径）
- 如指定了接口名，使用 `file_path` 参数精确匹配

### 2. 获取方法代码与调用关系

```
mcp__gitnexus__context({
  uid: "<选定的方法uid>",
  repo: "<repo>",
  include_content: true
})
```

记录：`symbol.content`（方法源码）、`outgoing.calls`（直接调用列表）、`incoming.calls`（上游调用方）。

**自动识别 API 风格**：从方法源码和 `outgoing.calls` 符号名中探索实际调用模式，**不依赖 profile 中的单一 `api_style` 字段**（一个项目内很可能存在多种 API 风格共存）。常见风格及其识别特征：

| API 风格 | 代码特征（下面任一匹配即可判定） |
| --- | --- |
| **服务工厂/RPC 代理** | `ServiceFactory.getService(IExampleService.class)` / `<ExampleServiceFactory>.getExampleService()` / `<ServiceFactory>.getMode(...)` |
| **Spring 依赖注入** | `@Autowired` / `@Resource` 字段高频出现；调用形式为 `xxxService.method()` |
| **Dubbo RPC** | `@DubboReference` / `@Reference` / `DubboProxyFactory` |
| **ESB/SOAP** | `EsbSoapUtil.invokeMethod(...)` / `EsbClient.call(...)` / WSDL 源文件 |
| **MyBatis/DAO** | `xxxMapper.selectXxx()` / `xxxMapper.insertXxx()` / `@Mapper` 接口 |
| **HTTP REST** | `RestTemplate` / `WebClient` / `OkHttpClient` / `HttpClient` / `@FeignClient` |
| **直接数据库** | `JdbcTemplate` / `super.queryData()` / `super.saveData()` / JDBC `Connection` |
| **消息队列** | `kafkaTemplate.send()` / `rabbitTemplate.convertAndSend()` / MQ 生产者方法 |

同一方法内可同时存在多种风格（如内部调 Spring Service 就也走 ESB），应分别标注，不强行归一。

### 3. 递归追踪调用链（仅 `deep` 模式）

> **`simple` 模式跳过此步骤**，直接进入步骤 5。

对 `outgoing.calls` 中每个调用目标递归分析（最多 `max-depth` 层），根据步骤 2 自动识别的 API 风格应用对应的追踪策略：

| API 风格 | 典型调用模式 | 递归追踪策略 |
| --- | --- | --- |
| **服务工厂/RPC 代理** | `ServiceFactory.getService(...)` / `<ExampleServiceFactory>.getExampleService()` | 追入实现类，继续递归 |
| **Spring 依赖注入** | `@Autowired xxxService.method()` / `xxxMapper.selectXxx()` | 追入实现类，截止于 Mapper |
| **Dubbo RPC** | `@DubboReference IXxxFacade.method()` | 记录远程接口名，不展开内部实现 |
| **ESB/SOAP** | `EsbSoapUtil.invokeMethod(...)` | 记录 ESB 接口编码，不进一步递归 |
| **MyBatis/DAO** | `xxxMapper.selectXxx()` / `super.queryData()` | **终止点**，记录操作的表名 |
| **HTTP REST** | `RestTemplate` / `@FeignClient` | 记录目标 URL 或 FeignClient 接口名 |

**递归终止条件**：到达 BO/DAO 边界、工具/辅助方法（Transfer / Helper / Util）、远程调用（ESB/Dubbo/HTTP）、超过最大深度、已访问过该方法。

### 4. 验证框架 Value Object 字段（仅 `deep` 模式，关键防幻觉步骤）

> **`simple` 模式跳过此步骤**，直接进入步骤 5。

当调用链遇到**框架 JAR 中的 Value Object 接口**（源码不在本地代码库）时，**禁止从数据库列名推断 Java getter 名称**。必须通过 `grep_search` 搜索本地代码库中的真实使用模式来提取字段列表。

**为什么需要这一步**：框架的 BO 映射规则不一定遵循列名->驼峰转换。例如 `STATUS_CD` 对应的 getter 不是 `getStatusCd()` 而是 `getState()`，直接推断会产生编译错误。

**框架 Value Object 判定规则**（按 `repositories[].framework` 与包路径推断）：

- 仅暴露接口、本地仓库无实现类
- 包路径属于第三方框架命名空间（如 `com.vendor.framework.*`、`com.*-api` Maven 模块）
- GitNexus context 返回无 `content`（框架符号）

**提取方式**：

```
grep_search({
  query: "<varType>\\w*\\.get\\w+\\(",
  isRegexp: true,
  includePattern: "**/*.java"
})
```

**交叉验证**：同一 getter 在 ≥2 个不同源文件中出现 -> 视为已确认；仅 1 处出现 -> 标记为未验证、不纳入输出。

### 5. 生成下钻文档

#### 5.1 确定输出基目录

**输出根目录**（运行时按以下优先级解析）：

1. `project-profile.yaml -> context_overrides.api_drilldown_paths[0]`（若已配置，取列表第一项作为写入根）；
2. 默认 `.ai-sdd/context/system/api-drilldown/`（约定值，兜底）。

**层级目录推断**（由 `architecture.backend_layers` 的 `alias/name/kind` 派生）：

1. 根据步骤 1 定位到的方法所在层次，从 `backend_layers` 中匹配对应条目（按 `alias`、`name` 或 `kind` 匹配）；
2. 优先取匹配条目的 `alias`，无 `alias` 时取 `name`，仍为空时取 `kind`；若值含 `/`，**只取 `/` 前面部分**，并规范化为空格/路径分隔符安全的目录名；
3. 最终写入目录为 `<api_drilldown_root>/<module>/`，其中 `<module>` 只能来自 profile 派生值。

**示例**（以默认根为例）：

- `<profile-layer-alias>/adapter` -> `<root>/<profile-layer-alias>/`
- `<profile-layer-name>` -> `<root>/<normalized-layer-name>/`
- `<profile-layer-kind>` -> `<root>/<normalized-layer-kind>/`

> 若目录不存在则**新建**；若该目录第一次使用，**同时创建 `README.md`**（索引文件），后续每次新增方法**追加一行**到索引表。

#### 5.2 文件路径与生成方式

文件路径固定为：

```
<api_drilldown_root>/<module>/<interface_fqcn>/<method_name>.md
```

其中 `<module>` 为 5.1 推断的层级目录，`<interface_fqcn>` 为原始接口/类的完整 FQCN（不含方法名）。

**示例**：

- 接口 `com.example.<module>.<DomainServiceImpl>.<methodName>`（属 profile 派生的 `<module>` 层）
- 输出文件：`<root>/<module>/com.example.<module>.<DomainServiceImpl>/<methodName>.md`

**生成方式**：AI 按 `../assets/templates/drilldown-output.md` 直接组织文档内容并通过编辑工具写入上述路径，**不依赖任何脚本生成内容**（同级 `../scripts/drilldown.py` 为历史遗留，当前流程不再调用）。

#### 5.3 标准化输出模板

按需读取 `../assets/templates/drilldown-output.md`，按其结构生成文档：

- `simple` 模式：使用模板中的 `simple` 骨架。
- `deep` 模式：在 `simple` 骨架之后顺序追加 `deep` 章节。
- 章节顺序、标题措辞、`## 基本信息` 节的字段名均以模板为准，不得变更。

### 6. 更新本地 README 索引

由 AI 通过编辑工具直接维护，**无需依赖脚本**：

1. 确认层级 README 路径：`<api_drilldown_root>/<module>/README.md`（root 来自 5.1）。
2. 若 README 不存在，按同层级现有 README 风格创建最小索引骨架（包含表头：方法名 / 接口 FQCN / 业务描述 / 源文件 / 链接）。
3. 追加或更新该方法的索引行，至少包含方法名、接口 FQCN、业务描述、源文件和相对链接。
4. 若索引中已存在相同 `接口FQCN + 方法名`，更新原行，不重复追加。

### 7. 综合反馈

向用户输出：
1. 文档落地路径（含完整三级目录）
2. 本地 README 索引更新结果
3. 关键发现（数据表清单、跨服务/API 调用、潜在风险点）

---

## 输出示例

```
✅ 已生成下钻文档：
   <api_drilldown_root>/<module>/com.example.domain/DomainServiceImpl/methodName.md

✅ 已更新本地索引：
   <api_drilldown_root>/<module>/README.md

📋 关键发现：
   - 调用链 12 个节点，最深 4 层
   - 涉及数据表：T_DOMAIN_MAIN（读）、T_DOMAIN_DETAIL（读）
   - 跨服务/API 调用：IExternalDomainService.queryByMap
```

---

## 注意事项

- **绝对禁止**：对框架 Value Object 接口编造未经代码库搜索验证的 getter 名
- **暂不调用注册工具**：本流程只生成本地文档并更新本地 README 索引，不调用任何 API 注册 MCP 工具
- **目录结构固定**：始终为 `<api_drilldown_root>/<module>/<package_name>/<method_name>.md`
- **多次执行幂等**：相同 `module + package_name + method_name` 的文档可覆盖重写；README 索引应更新原行，不重复追加
- **接口范围**：本流程适用于任何层次对外暴露的接口，包括后端对前端的 HTTP/RPC 接口、各层间的服务接口（Service/DAO/Adapter 等按 profile 与源码识别），目的是沉淀可复用或可修改的接口知识
- **唯一落盘范围**：本子流程只写方法文档和层级 README 索引；不得生成或合并 API 候选清单、API 总表、api-catalog 或 context-index 条目
