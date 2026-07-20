# Perspective Guide

本文件给出各视角的通用扫描策略。所有名称、层级、仓库范围都必须来自 `project-profile.yaml` 和源码证据；示例只使用占位符。

## 通用输入

每个视角开始前先准备：

- `repositories[]`：仓库名、路径、类型、语言、框架、显示名、角色、中心类型、GitNexus repo 参数。
- `architecture.backend_layers[]`：后端层级别名与 kind；不存在则按源码结构归纳。
- `frontend`：前端源码根与框架；不存在则从仓库结构探测。
- `database`：数据库类型；不存在则只描述代码访问到的存储。
- `evidence_matrix`：节点、边、证据、置信度、待确认项。

## 1. overall-architecture

### 生成条件

始终生成。

### 目标

展示 profile 中的多仓库全景、仓库类型、中心/层级分组，以及确定或候选的跨仓库关系。

### 分析策略

1. 按 `repo_type`、`center_type`、`repo_role`、`backend_layers` 分组；字段缺失时分到 `unknown` 或按语言/框架弱分类。
2. 对每个仓库查询入口、核心能力、配置和数据访问：

   ```text
   gitnexus_query({repo: "<gitnexus_repo>", query: "入口 核心能力 路由 服务 配置 数据访问", limit: 10})
   ```

3. 发现关系时必须按 `direct-call`、`gateway-route`、`service-registry`、`db-config-dispatch`、`shared-data`、`message-event`、`batch-task` 分类。
4. 没有直接调用但存在配置映射时，使用虚线边和对应标签。

### 图形建议

```mermaid
graph TD
    subgraph frontends["Frontend Repositories"]
        frontend_a["<display_name>\n<frontend-repo>/"]:::frontend
    end
    subgraph backend_centers["Backend / Service Repositories"]
        backend_a["<display_name>\n<backend-repo>/"]:::backend
    end
    config_a["<routing/config evidence>\n<file-or-table>"]:::store

    frontend_a -->|"网关路由 HIGH"| backend_a
    config_a -.->|"配置分发 MEDIUM"| backend_a
```

### 输出

- `overall-architecture/README.md`
- `overall-architecture/<repo-id>/README.md`

## 2. module-capability

### 生成条件

仓库数大于 1，或 profile 中存在 `role`、`center_type`、`backend_layers`。

### 目标

说明每个仓库/中心提供什么能力，哪些能力由代码入口证实，哪些只来自 profile 描述。

### 分析策略

1. 以 profile 的 `display_name`、`role` 作为初始候选，不直接当作事实结论。
2. 用 GitNexus 和文件阅读验证能力入口：

   ```text
   gitnexus_query({repo: "<gitnexus_repo>", query: "核心功能 业务能力 service handler endpoint adapter controller", limit: 15})
   ```

3. 对能力按入口、服务、数据、外部依赖归类。
4. 如果一个能力由动态配置触发，记录配置源和目标实现。

### 输出

- `module-capability/README.md`
- `module-capability/<repo-id>/README.md`

## 3. entry-route-map

### 生成条件

存在前端、API、网关、RPC provider/consumer、消息消费者、任务入口或入口配置。

### 目标

把“入口在哪里、如何路由到实现”讲清楚，尤其适合前端和后端没有直接调用、通过网关或配置动态分发的系统。

### 分析策略

1. 前端：查路由、菜单、页面入口、request wrapper、API 常量、代理配置。
2. 后端：查 controller/adapter/provider/consumer/handler/task/listener。
3. 配置：查 YAML、properties、XML、JSON、SQL、字典/配置表、注册中心配置。
4. 关联入口和实现：优先使用明确的 path/service code/operation code/topic/job name；名称相似只能作为候选。

### 查询模板

```text
gitnexus_query({repo: "<gitnexus_repo>", query: "路由 菜单 页面 request api proxy serviceCode endpoint", limit: 20})
gitnexus_query({repo: "<gitnexus_repo>", query: "adapter controller provider consumer listener task job handler", limit: 20})
gitnexus_query({repo: "<gitnexus_repo>", query: "gateway route registry serviceCode operationCode sceneCode mapping", limit: 20})
```

### 图形建议

```mermaid
graph LR
    page["<page-or-entry>\n<frontend-path>"]:::frontend
    route_config["<route/config>\n<file-or-table>"]:::store
    entry["<backend-entry>\n<backend-path>"]:::entry
    impl["<implementation>\n<source-path>"]:::backend

    page -->|"请求/事件 HIGH"| route_config
    route_config -.->|"动态路由 MEDIUM"| entry
    entry -->|"处理 HIGH"| impl
```

## 4. dynamic-dispatch-map

### 生成条件

发现任一动态装配证据：service code、operation code、scene code、配置表、规则表、流程表、网关路由、服务注册、动态组件注册、feature flag、脚本化分发。

### 目标

单独呈现系统如何通过配置和运行时规则组装能力，避免误画成静态直接调用。

### 分析策略

1. 搜索配置关键字和表访问：

   ```text
   gitnexus_query({repo: "<gitnexus_repo>", query: "serviceCode operationCode sceneCode route mapping registry config table rule workflow dispatch", limit: 20})
   ```

2. 查 SQL、mapper、DAO、repository 中访问的配置表或字典表。
3. 把“配置源 -> 分发器 -> 目标实现”拆成三段，不能省略分发器。
4. 如果目标实现无法定位，只记录到待确认项，不画成确定边。

### 关系表字段

| 字段 | 说明 |
| --- | --- |
| config source | 文件、表、注册项或 profile 字段 |
| dispatch key | service code、topic、route、operation、rule id 等 |
| dispatcher | 网关、工厂、规则引擎、任务调度器、动态组件加载器 |
| target | 已定位的代码实现或候选实现 |
| confidence | HIGH/MEDIUM/LOW/UNKNOWN |

## 5. request-lifecycle

### 生成条件

至少能找到一条从入口到服务、数据或外部系统的证据链。

### 目标

展示典型请求、事件或任务的端到端生命周期。链路可以是 HTTP、RPC、消息、批处理或配置驱动，不限于同步请求。

### 分析策略

1. 从入口节点开始：前端页面、API endpoint、消息 topic、job、外部回调、命令入口。
2. 每一步都记录证据；无法确认的跳转不要串进主链路。
3. 如果通过配置分发，引用 `dynamic-dispatch-map` 中的证据。
4. 链路中出现数据库表时，引用 `data-ownership`。

### 图形建议

```mermaid
sequenceDiagram
    participant Entry as <entry>
    participant Dispatcher as <dispatcher/config>
    participant Service as <service implementation>
    participant Store as <data store>

    Entry->>Dispatcher: route or dispatch key
    Dispatcher-->>Service: resolved target
    Service->>Store: read/write
```

## 6. data-ownership

### 生成条件

存在数据库、DAO、mapper、repository、SQL、实体映射或配置表。

### 目标

说明数据归属、共享表访问、配置表分发、读写方向。共享同一表是数据耦合，不等同于服务调用。

### 分析策略

1. 每个后端仓库查询实体和数据访问：

   ```text
   gitnexus_query({repo: "<gitnexus_repo>", query: "DAO mapper repository SQL table entity model insert update select", limit: 20})
   ```

2. 对表按访问仓库聚合：owner、writer、reader、config-consumer。
3. 标出配置表、规则表、字典表、业务主表、流水/日志表。
4. 多仓库写同一表或跨中心共享配置表必须进入风险/待确认项。

### 图形建议

```mermaid
graph TD
    repo_a["<repo-a>\nwriter"]:::backend
    repo_b["<repo-b>\nreader"]:::backend
    table_x["<table-or-collection>\n<database-type>"]:::store

    repo_a -->|"写 HIGH"| table_x
    repo_b -->|"读 HIGH"| table_x
```

## 7. dependency-map

### 生成条件

仓库数大于 1，或单仓库内部模块复杂。

### 目标

区分编译依赖、运行时调用、配置依赖和共享数据依赖。

### 分析策略

1. 读取构建依赖：Maven/Gradle/npm/pnpm/yarn/其它包管理文件。
2. 读取运行时依赖：GitNexus 调用链、RPC/HTTP/MQ 配置。
3. 读取配置依赖：配置中心、服务注册、动态路由、表配置。
4. 图中不要把不同依赖类型混成一条无标签边。

## 8. external-integrations

### 生成条件

发现外部 URL、SDK、消息中间件、第三方服务、外部数据库、文件交换、回调接口或手工导入导出。

### 分析策略

```text
gitnexus_query({repo: "<gitnexus_repo>", query: "外部接口 third party http url sdk callback mq queue topic ftp file exchange", limit: 20})
```

外部系统节点必须是叶子节点。不要为本代码库外的系统编造内部结构。

## 9. frontend-page-map

### 生成条件

存在 `repo_type` 以 `frontend` 开头的仓库。

### 目标

展示前端应用的页面、路由、动态组件、请求包装和后端入口映射。适配多前端，不假设只有一个 PC 或 H5 应用。

### 分析策略

1. 根据框架查路由和页面入口；框架未知时先列源码目录再定位 router/menu/pages/views。
2. 查 API client/request wrapper/proxy/mock/env 配置。
3. 若前端只发 service code 或统一网关请求，边连接到 gateway/config 节点，不直接连到后端实现。
4. 多前端共享同一网关或同一动态配置时，以共享配置节点表达。

## 10. batch-event-orchestration

### 生成条件

发现 job、task、scheduler、cron、ET、listener、consumer、producer、topic、queue、event 或批处理配置。

### 目标

展示后台任务和异步事件如何触发、分发、落库或调用其它服务。

### 分析策略

1. 查任务入口和调度配置。
2. 查消息生产者/消费者和 topic/queue 配置。
3. 查任务参数表、流程表、状态表。
4. 区分“调度触发”“消息触发”“配置触发”“人工触发”。

## 视角间引用

- `request-lifecycle` 引用 `entry-route-map` 和 `dynamic-dispatch-map` 的入口/分发证据。
- `overall-architecture` 只展示高层关系；细节下钻到专门视角。
- `data-ownership` 只表达数据关系；不要把共享表访问画成服务调用。
- `dependency-map` 可以引用其它视角的边，但必须保留依赖类型。

## 输出质量门禁

1. 没有 profile 之外的具体项目名、仓库名、中心名示例。
2. 每条边都有证据、关系类型、置信度。
3. 动态配置和网关关系未被伪装成直接调用。
4. Mermaid 图节点数可读；复杂图拆分。
5. 待确认项明确列出缺失证据，而不是写成结论。
