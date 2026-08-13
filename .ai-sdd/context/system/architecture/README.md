<!--
【文档说明】
承载内容：架构扫描视角文档索引，列出本期所有生成的视角文档及适用范围。
生成方式：由 code-arch-scan 技能基于 project-profile.yaml 和 GitNexus 源码证据自动生成。
加载建议：需要理解系统架构、模块关系、调用链路时加载。
-->
# 架构视角文档索引

> 本文档由 [code-arch-scan] 基于 `project-profile.yaml` 和 GitNexus 源码证据生成。

## 仓库表

| 仓库名 | 显示名 | 路径 | 类型 | 语言/框架 | GitNexus 索引 |
|--------|--------|------|------|-----------|---------------|
| `app` | 后端服务 | `app/` | backend (BSV) | Java 21, Spring Boot 4.0, Gradle | `InterviewGuide` (service: `app/`) |
| `frontend` | 前端页面 | `frontend/` | frontend-pc | React 18, TypeScript, Vite 5 | `InterviewGuide` (service: `frontend/`) |

> 两个仓库合并索引为单一 GitNexus 仓库 `InterviewGuide`，通过 `service` 参数按路径前缀区分。

## 适用视角清单

| 视角 ID | 文档 | 生成条件 | 状态 |
|---------|------|----------|------|
| `overall-architecture` | [整体架构](overall-architecture.md) | 始终生成 | 已生成 |
| `module-capability` | [模块能力](module-capability.md) | 仓库数 >= 2 | 已生成 |
| `entry-route-map` | [入口路由](entry-route-map.md) | 存在前端和 API 入口 | 已生成 |
| `request-lifecycle` | [请求生命周期](request-lifecycle.md) | 能找到端到端证据链 | 已生成 |
| `data-ownership` | [数据归属](data-ownership.md) | 存在数据库 | 已生成 |
| `dependency-map` | [依赖关系](dependency-map.md) | 仓库数 >= 2 | 已生成 |
| `external-integrations` | [外部集成](external-integrations.md) | 发现外部系统 | 已生成 |
| `frontend-page-map` | [前端页面](frontend-page-map.md) | 存在前端仓库 | 已生成 |

## 不适用视角及原因

| 视角 ID | 不适用原因 |
|---------|-----------|
| `dynamic-dispatch-map` | 未发现 service code、配置表、注册中心、动态组件等动态分发机制 |
| `batch-event-orchestration` | 仅有 2 个简单 `@Scheduled` 任务（ScheduleStatusUpdater 每小时 cron、VoiceInterviewWebSocketHandler 30s 心跳），无复杂编排 |

## 已有人工文档（`system/` 目录，保留不变）

| 文档 | 路径 | 说明 |
|------|------|------|
| 系统整体架构 | `system/系统整体架构（architecture-overview）.md` | 已有人工维护，保留不变 |
| 系统模块与能力视图 | `system/系统模块与能力视图（system-structure-capability）.md` | 已有人工维护，保留不变 |
| 系统交互关系与调用链 | `system/系统交互关系与调用链（integration-map）.md` | 已有人工维护，保留不变 |
| 核心业务分层模型 | `system/核心业务分层模型（core-layered-model）.md` | 已有人工维护，保留不变 |

## 范围说明

- 本次扫描覆盖 profile 中定义的 2 个仓库：`app`（后端）和 `frontend`（前端）。
- 代码证据来源：GitNexus 索引 `InterviewGuide`（4711 个符号，10204 条关系，300 条执行流）。
- 间接关系检查涵盖：网关路由、配置分发、共享数据、消息事件、批处理任务。
- 未发现间接关系类型（MQ、服务注册、动态路由、共享表），已在对应文档中注明。