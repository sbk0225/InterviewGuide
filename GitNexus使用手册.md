# GitNexus 使用手册

> 更新时间：2026-07-20
> 项目索引：**InterviewGuide** — 360 文件，4491 符号，9889 关系，219 聚类，300 执行流程

---

## 目录

1. [GitNexus 是什么](#1-gitnexus-是什么)
2. [快速开始](#2-快速开始)
3. [CLI 命令详解](#3-cli-命令详解)
4. [MCP 工具详解](#4-mcp-工具详解)
5. [场景化工作流](#5-场景化工作流)
6. [知识图谱查询（Cypher）](#6-知识图谱查询cypher)
7. [常见问题与故障排查](#7-常见问题与故障排查)
8. [项目配置参考](#8-项目配置参考)

---

## 1. GitNexus 是什么

GitNexus 是一个**代码智能分析工具**，它通过解析源码构建知识图谱，提供：

- **代码搜索** — 按概念搜索相关执行流程，而非纯文本匹配
- **符号全景** — 查看任意函数/类的调用者、被调用者、参与的执行流程
- **影响分析** — 修改代码前评估影响范围（Who will break?）
- **变更验证** — 提交前查看当前改动影响了哪些符号和流程
- **安全重构** — 多文件协调重命名，避免遗漏

### 核心概念

| 概念 | 说明 |
|------|------|
| **符号（Symbol）** | 代码中的函数、类、接口、方法等 |
| **节点（Node）** | 知识图谱中的 File、Function、Class、Interface、Method、Community、Process |
| **边（Edge）** | 符号间关系：CALLS、IMPORTS、EXTENDS、IMPLEMENTS、DEFINES、MEMBER_OF、STEP_IN_PROCESS |
| **流程（Process）** | 一组相关执行流程，如"登录流程"、"支付流程" |
| **聚类（Community）** | 功能区域，按代码关联度自动分组 |

---

## 2. 快速开始

### 2.1 检查索引状态

```bash
# 查看当前仓库索引是否最新
gitnexus status
```

输出示例：
```
仓库: D:\SSM\repository\InterviewGuide
索引时间: 2026/7/20 15:22:53
索引提交: 50cff3f
当前提交: 690b6c3
状态: ⚠️ 已过期（重新运行 gitnexus analyze）
```

### 2.2 更新索引

```bash
# 完整重新分析（推荐在代码变更后执行）
gitnexus analyze

# 可选参数
gitnexus analyze --force       # 强制全量重建
gitnexus analyze --embeddings  # 启用语义搜索（较慢）
```

### 2.3 查看索引概览

```bash
# 列出所有已索引仓库
gitnexus list
```

### 2.4 删除索引

```bash
# 删除当前仓库索引
gitnexus clean

# 强制删除（不提示）
gitnexus clean --force
```

---

## 3. CLI 命令详解

### 3.1 `analyze` — 索引仓库

```bash
gitnexus analyze [path] [options]
```

构建知识图谱索引。首次使用或代码变更后必须执行。

| 参数 | 说明 |
|------|------|
| `path` | 要分析的仓库路径（默认当前目录） |
| `--force` | 强制全量重建 |
| `--embeddings` | 启用向量嵌入（语义搜索，默认关闭） |
| `--drop-embeddings` | 重建时丢弃已有嵌入 |

### 3.2 `status` — 索引状态

```bash
gitnexus status
```

显示索引是否最新、符号/关系数量。

### 3.3 `query` — 概念搜索

```bash
gitnexus query [options] <search_query>
```

按概念搜索相关执行流程（语义搜索，非纯文本匹配）。

| 参数 | 说明 |
|------|------|
| `-r, --repo <name>` | 目标仓库 |
| `-c, --context <text>` | 任务上下文，提升排序质量 |
| `-g, --goal <text>` | 查找目标 |
| `-l, --limit <n>` | 最多返回流程数（默认 5） |
| `--content` | 包含完整符号源码 |

**示例：**

```bash
# 查询项目架构
gitnexus query "项目架构" -r app

# 查询用户认证流程
gitnexus query "用户认证" -r app -l 3

# 带上下文查询
gitnexus query "支付处理" -r app -c "涉及退款场景"
```

### 3.4 `context` — 符号全景

```bash
gitnexus context [options] [name]
```

查看代码符号的 360 度视图：调用者、被调用者、参与流程。

| 参数 | 说明 |
|------|------|
| `-r, --repo <name>` | 目标仓库 |
| `-u, --uid <uid>` | 符号 UID（零歧义查找） |
| `-f, --file <path>` | 文件路径，消除同名歧义 |
| `--content` | 包含完整符号源码 |

**示例：**

```bash
# 查看某个类的全景
gitnexus context UserService -r app

# 指定文件消除歧义
gitnexus context UserService -r app -f app/src/main/java/.../UserService.java
```

### 3.5 `impact` — 影响分析

```bash
gitnexus impact [options] [target]
```

**编辑代码前必须执行**，评估修改符号的影响范围。

| 参数 | 说明 |
|------|------|
| `-d, --direction <dir>` | `upstream`（谁依赖我）或 `downstream`（我依赖谁） |
| `-r, --repo <name>` | 目标仓库 |
| `-u, --uid <uid>` | 符号 UID |
| `-f, --file <path>` | 文件路径，消除歧义 |
| `--kind <kind>` | 类型过滤：Function、Class、Method |
| `--depth <n>` | 遍历深度（默认 3） |
| `--include-tests` | 包含测试文件 |
| `--limit <n>` | 每层最大符号数（默认 100） |
| `--summary-only` | 仅返回计数和风险等级 |

**风险等级参考：**

| 影响范围 | 风险等级 |
|----------|----------|
| <5 符号，少量流程 | LOW |
| 5-15 符号，2-5 流程 | MEDIUM |
| >15 符号或大量流程 | HIGH |
| 关键路径（认证、支付等） | CRITICAL |

**输出深度含义：**

| 深度 | 含义 |
|------|------|
| d=1 | **WILL BREAK** — 直接调用者/导入者 |
| d=2 | **LIKELY AFFECTED** — 间接依赖 |
| d=3 | **MAY NEED TESTING** — 传递影响 |

**示例：**

```bash
# 查看谁调用了某函数（编辑前必做）
gitnexus impact validateUser -r app -d upstream

# 查看某函数依赖了哪些下游
gitnexus impact validateUser -r app -d downstream

# 仅查看总结
gitnexus impact validateUser -r app -d upstream --summary-only
```

### 3.6 `detect-changes` — 变更验证

```bash
gitnexus detect-changes [options]
```

**提交代码前必须执行**，将 git diff 映射到已索引符号和受影响流程。

| 参数 | 说明 |
|------|------|
| `-s, --scope <scope>` | 分析范围：`unstaged`（默认）、`staged`、`all`、`compare` |
| `-b, --base-ref <ref>` | compare 范围的分支/提交 |
| `-r, --repo <name>` | 目标仓库 |

**示例：**

```bash
# 检查未暂存变更的影响
gitnexus detect-changes -r app

# 检查已暂存变更的影响
gitnexus detect-changes -s staged -r app

# 与 main 分支对比
gitnexus detect-changes -s compare -b main -r app
```

### 3.7 `cypher` — 原始图查询

```bash
gitnexus cypher [options] <query>
```

对知识图谱执行原始 Cypher 查询，用于高级自定义分析。

| 参数 | 说明 |
|------|------|
| `-r, --repo <name>` | 目标仓库 |

**示例：**

```bash
# 查找所有调用某函数的调用者
gitnexus cypher "MATCH (caller)-[:CodeRelation {type: 'CALLS'}]->(f:Function {name: 'myFunc'}) RETURN caller.name, caller.filePath" -r app

# 查找特定类的所有方法
gitnexus cypher "MATCH (c:Class {name: 'UserService'})-[:CodeRelation {type: 'DEFINES'}]->(m:Method) RETURN m.name" -r app
```

### 3.8 `group` — 仓库组管理

```bash
gitnexus group <command> [options]
```

管理仓库组，用于跨索引影响分析。

```bash
# 列出所有组
gitnexus group list

# 创建组
gitnexus group create my-group

# 添加仓库到组
gitnexus group add my-group -r repo1 -r repo2
```

### 3.9 `wiki` — 生成文档

```bash
gitnexus wiki [path] [options]
```

从知识图谱生成仓库 Wiki 文档（需要 LLM API Key）。

| 参数 | 说明 |
|------|------|
| `--force` | 强制全量生成 |
| `--model <model>` | LLM 模型（默认 minimax/minimax-m2.5） |
| `--base-url <url>` | API 地址 |
| `--api-key <key>` | API 密钥 |
| `--concurrency <n>` | 并行调用数（默认 3） |

### 3.10 `doctor` — 环境诊断

```bash
gitnexus doctor
```

显示运行平台能力和嵌入配置。

### 3.11 `mcp` — 启动 MCP 服务

```bash
gitnexus mcp
```

启动 MCP 服务器（stdio 模式），供 IDE 集成使用。

---

## 4. MCP 工具详解

当 GitNexus 以 MCP 服务器方式运行时，提供以下工具：

### 4.1 `query`

```
query({query: "概念", repo: "app"})
```

按语义搜索与概念相关的执行流程，返回按流程分组的符号结果。

### 4.2 `context`

```
context({name: "符号名", repo: "app"})
```

查看符号的 360 度视图：调用者、被调用者、参与流程。

### 4.3 `impact`

```
impact({target: "符号名", direction: "upstream", repo: "app"})
```

影响面分析。**编辑前必做。**

### 4.4 `detect_changes`

```
detect_changes({repo: "app"})
```

将 git diff 映射到已索引符号，验证变更范围。**提交前必做。**

### 4.5 `rename`

```
rename({symbol_name: "旧名", new_name: "新名", dry_run: true})
```

多文件协调重命名。**禁止用文本替换方式重命名，必须使用此工具。**

### 4.6 `cypher`

```
cypher({query: "MATCH ...", repo: "app"})
```

对知识图谱执行原始 Cypher 查询。

### 4.7 `list_repos`

```
list_repos()
```

列出所有已索引仓库。

### 4.8 MCP 资源

| 资源 URI | 内容 |
|----------|------|
| `gitnexus://repo/{name}/context` | 代码库概览 + 索引新鲜度检查 |
| `gitnexus://repo/{name}/clusters` | 所有功能区域及内聚度评分 |
| `gitnexus://repo/{name}/cluster/{name}` | 区域成员及文件路径 |
| `gitnexus://repo/{name}/processes` | 所有执行流程 |
| `gitnexus://repo/{name}/process/{name}` | 特定流程的分步追踪 |
| `gitnexus://repo/{name}/schema` | 图结构 Schema（用于 Cypher 查询） |

---

## 5. 场景化工作流

### 5.1 探索代码库

> 场景：刚接手项目，想了解整体架构

```
1.  gitnexus status                               # 检查索引是否最新
2.  gitnexus query "项目架构" -r app               # 搜索架构相关流程
3.  gitnexus query "数据层" -r app                 # 搜索数据层
4.  gitnexus context 某个类 -r app                 # 深入某个类
```

### 5.2 编辑代码前评估影响

> 场景：要修改某个函数，担心破坏其他代码

```
1.  gitnexus impact 函数名 -r app -d upstream     # 看谁调用了它
2.  gitnexus impact 函数名 -r app -d downstream   # 看它依赖了谁
3.  评估风险等级，若 HIGH/CRITICAL 警告用户
4.  开始编码
```

### 5.3 调试 Bug

> 场景：某个接口报错，追踪根因

```
1.  gitnexus query "错误信息或关键词" -r app      # 找到相关流程
2.  gitnexus context 嫌疑函数 -r app              # 查看调用链
3.  gitnexus cypher "MATCH ..." -r app            # 自定义追踪
```

### 5.4 提交前验证

> 场景：改完代码，准备提交

```
1.  gitnexus detect-changes -r app                # 查看变更影响范围
2.  确认只影响预期内的符号和流程
3.  git add / git commit
```

### 5.5 安全重命名

> 场景：需要重命名一个被多处引用的函数

```
1.  gitnexus rename --symbol_name "旧名" --new_name "新名" --dry_run true
     # 预览所有修改
2.  检查 dry_run 结果，确认无误
3.  gitnexus rename --symbol_name "旧名" --new_name "新名" --dry_run false
     # 执行修改
4.  gitnexus detect-changes -r app                # 验证变更范围
```

---

## 6. 知识图谱查询（Cypher）

### 6.1 图结构

**节点类型：** File、Function、Class、Interface、Method、Community、Process

**边类型（CodeRelation.type）：** CALLS、IMPORTS、EXTENDS、IMPLEMENTS、DEFINES、MEMBER_OF、STEP_IN_PROCESS

### 6.2 常用查询

```cypher
-- 查找所有调用某函数的调用者
MATCH (caller)-[:CodeRelation {type: 'CALLS'}]->(f:Function {name: "myFunc"})
RETURN caller.name, caller.filePath

-- 查找某类定义的所有方法
MATCH (c:Class {name: "UserService"})-[:CodeRelation {type: 'DEFINES'}]->(m:Method)
RETURN m.name

-- 查找调用链（1-2层）
MATCH path = (a)-[:CodeRelation {type: 'CALLS'}*1..2]->(b:Function {name: "validatePayment"})
RETURN [n IN nodes(path) | n.name] AS chain

-- 查找某文件中的所有符号
MATCH (f:File {path: "src/main/java/.../UserService.java"})-[:CodeRelation {type: 'DEFINES'}]->(s)
RETURN s.name, labels(s)
```

---

## 7. 常见问题与故障排查

### 7.1 索引过期

```
状态: ⚠️ 已过期（重新运行 gitnexus analyze）
```

**解决：** 重新分析索引

```bash
gitnexus analyze
```

### 7.2 FTS（全文搜索）

```
FTS: available
```

全文搜索功能已可用。`gitnexus query` 依赖 FTS 进行语义搜索，按概念查找相关执行流程。

> **注意：** 如果索引是 FTS 修复前构建的，旧索引中 FTS 仍标记为 `unavailable`。重新运行 `gitnexus analyze` 即可让新索引启用 FTS。

### 7.3 嵌入搜索不可用

```
vectorSearch: unavailable
```

向量搜索默认关闭，可通过 `--embeddings` 参数启用：

```bash
gitnexus analyze --embeddings
```

### 7.4 "未找到符号"

```
context: 未找到符号
```

尝试使用 `-f` 指定文件路径消除歧义，或使用 `-u` 通过 UID 精确查找。

### 7.5 MCP 服务器未找到

确认 MCP 配置正确：

```json
{
  "gitnexus": {
    "command": "gitnexus",
    "args": ["mcp"]
  }
}
```

### 7.6 索引损坏

```bash
# 删除索引后重建
gitnexus clean --force
gitnexus analyze
```

---

## 8. 项目配置参考

### 8.1 当前项目索引信息

| 项目 | 值 |
|------|-----|
| 仓库名 | InterviewGuide |
| 索引路径 | `D:\SSM\repository\InterviewGuide` |
| 远程仓库 | `https://github.com/sbk0225/InterviewGuide` |
| 文件数 | 360 |
| 符号数 | 4,491 |
| 关系数 | 9,889 |
| 聚类数 | 219 |
| 执行流程 | 300 |
| 最后索引 | 2026-07-20 15:22:53 |

### 8.2 子仓库配置

本项目为多仓库工作区，GitNexus 调用时须指定 `repo` 参数：

| 目录 | 说明 | repo 参数 |
|------|------|-----------|
| `app/` | 后端服务（Java/SpringBoot） | `app` |
| `frontend/` | 前端页面（React） | `frontend` |

### 8.3 硬规则

1. **编辑任何函数/类/方法前**，必须运行 `impact` 评估影响范围
2. **忽略 HIGH/CRITICAL 风险**属于违规操作
3. **提交前**必须运行 `detect_changes` 验证变更范围
4. **重命名**必须使用 `rename` 工具，禁止文本查找替换

---

> 更多信息请参考官方文档：https://github.com/abhigyanpatwari/GitNexus