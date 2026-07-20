# 架构文档输出模板

`code-arch-scan` 步骤 4/5 生成文档时按本文件组织。所有名称来自 `project-profile.yaml` 和源码证据，示例仅用占位符。

## 视角文档结构（Step 4）

每个视角目录至少包含 `.ai-sdd/context/system/architecture/<perspective-id>/README.md`：

````markdown
# <视角名称>

## 范围
<涉及哪些仓库、入口、层级，来自 profile 的哪些字段>

## 架构图

```mermaid
graph LR
    ...
```

## 节点清单
| 节点 ID | 名称 | 仓库 | 类型 | 证据 |
| --- | --- | --- | --- | --- |

## 关系证据
| 来源 | 目标 | 关系类型 | 置信度 | 证据 |
| --- | --- | --- | --- | --- |

## 待确认项
- <证据不足或冲突的关系>
````

## 节点下钻文档结构（Step 4 递归下钻）

每个可下钻节点创建 `.ai-sdd/context/system/architecture/<perspective-id>/<node-id>/README.md`，包含：职责、代码路径、入口/出口、内部结构图、关键类/配置、关系证据、待确认项。

## 顶层 Mermaid 调色板示例

```mermaid
graph LR
    frontend-app["<frontend display_name>\n<frontend-repo>/"]:::frontend
    gateway-entry["<gateway/entry>\n<path-or-config>"]:::entry
    backend-center["<backend display_name>\n<backend-repo>/"]:::backend
    fullstack-repo["<fullstack display_name>\n<fullstack-repo>/\n(多层组件·运行时分离)"]:::fullstack
    config-store["<config table/file>\n<path-or-table>"]:::store

    frontend-app -->|"网关路由 HIGH"| gateway-entry
    gateway-entry -.->|"配置分发 MEDIUM"| backend-center
    gateway-entry -.->|"配置分发 MEDIUM"| fullstack-repo
    config-store -.->|"动态映射 MEDIUM"| backend-center

    classDef frontend fill:#89dceb,stroke:#16708a,color:#111
    classDef backend fill:#fab387,stroke:#9a4d11,color:#111
    classDef fullstack fill:#f9e2af,stroke:#9a7d11,color:#111
    classDef entry fill:#89b4fa,stroke:#235a97,color:#111
    classDef store fill:#a6e3a1,stroke:#27723a,color:#111
    classDef external fill:#c0c0c0,stroke:#555,color:#111
```

## 架构自检记录（Step 5.5，追加到各视角 README 末尾）

```markdown
## 架构自检记录（Step 5.5）

| 检查项 | 结果 | 处置 |
| --- | --- | --- |
| Profile 仓库全覆盖 | 通过 / <X 个仓库未覆盖> | <已补充 / 待确认，原因：…> |
| 孤立节点 | 通过 / <节点列表> | <已标待确认 / 已补关系> |
| 前端→后端连接 | 通过 / 断连 | <已补路径 / 确认无直接路径，通过网关> |
| 动态分发节点 | 通过 / 分发器缺失 | <已补节点 / 已标待确认> |
| HIGH 边抽检 | 通过 / <X 条降级> | <已更新置信度> |
| 间接关系补查 | 通过 / <X 条新增> | <已补充到关系证据表> |
| Mermaid 一致性 | 通过 / <问题项> | <已修复 / 已标待确认> |
```

全部通过且无新增时可简写为：「架构自检（Step 5.5）：全部通过，无新增关系。」
