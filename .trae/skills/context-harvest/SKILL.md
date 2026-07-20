---
name: context-harvest
description: "开发后知识回流：从已完成的 change 中抽取新增知识（术语、规则、API、表字段、枚举、约束），判断归属并生成回流合并计划。用于 '知识回流'、'context harvest'、'回收上下文'、'从开发中提取知识' 等场景。"
version: 2.0.0
updated: 2026-06-15

---
# 知识回流（Context Harvest）

从已完成（或接近完成）的 change 开发过程中，自动提取新增的业务知识、技术发现和设计决策，整理成可注入上下文库的结构化回流报告。

---

## 触发方式

- `/context-harvest <change-name>`
- `/context-harvest`（从 OpenSpec 上下文推断当前 change）
- "回收一下这个需求的知识"
- "从开发中提取新知识"
- "context harvest"
- "知识回流"

---

## 输入

| 输入源 | 说明 | 是否必须 |
|--------|------|---------|
| change artifacts | `openspec/changes/{change-name}/` 下的 proposal / specs / design / tasks | 是 |
| change 上下文 | `.ai-sdd/context/changes/{change-name}/` 下的所有文件 | 是（如存在） |
| discover 文件 | `.ai-sdd/requirements/{change-name}/discover-*.md` | 否（如存在） |
| 代码差异 | `git diff` 或 GitNexus `detect_changes` | 推荐 |
| 测试结论 | 测试报告、review notes | 否 |

---

## 步骤

### 1. 收集素材

#### 1.1 加载 change artifacts

按顺序读取 `openspec/changes/{change-name}/` 下的文件：

1. `proposal.md` — 业务目标、范围、待确认项及其最终结论
2. `specs/` — 功能规格（Capabilities、Requirements、Scenarios）
3. `design.md` — 技术设计（模块归属、接口选型、数据变更、调用链）
4. `tasks.md` — 任务分解（每个 Phase 的实现细节）

#### 1.2 加载 change 专属上下文

读取 `.ai-sdd/context/changes/{change-name}/` 下的所有文件。重点关注：

- `补充设计约束（design-constraints）.md` — 实现过程中发现的额外约束
- discover 文件中的需求澄清和设计决策

#### 1.3 获取代码差异

运行时读取 `project-profile.yaml -> repositories[]`，对每个仓库分别执行 GitNexus / git diff，**禁止在本技能中硬编码具体仓库名清单**：

```text
# 对 repositories[] 中的每个 repo（取 gitnexus_index，缺省取 name）执行：
gitnexus_detect_changes({repo: "<gitnexus_index>"})

# 同时按 repositories[].path 执行：
git diff <main_branch>..HEAD --stat
git diff <main_branch>..HEAD -- <repositories[i].path>
```

其中：
- `<main_branch>` 默认使用 `main`；若项目主分支为 `master` 等，从仓库 `git branch` 或用户确认获取，**不**从 `project-profile.yaml` 读取（V2.1 画像无 `git_workflow` 节）。
- 每个 repo 的 `type` 由 profile 决定（backend / frontend-pc / frontend-h5），用于后续分类汇总；不在本文中预先写死分类。

#### 1.4 加载测试结论（如有）

- `.ai-sdd/artifacts/changes/{change-name}/reports/{repo}/` 下的测试报告
- change 对应的 review notes

---

### 2. 知识抽取

从步骤 1 收集的素材中，系统地抽取以下七类知识：

#### 2.1 术语与业务对象

| 抽取内容 | 判断依据 |
|---------|---------|
| 新出现的业务术语/缩写 | artifacts 中使用但 `business/` 下领域术语类文档中未定义的术语 |
| 业务对象的新属性/关系 | 开发中发现的核心业务实体之间的新关联（具体实体见项目 `business/` 下的领域术语文档） |
| 术语的更精确定义 | 原有模糊定义在开发中被澄清的 |

#### 2.2 业务规则与校验逻辑

| 抽取内容 | 判断依据 |
|---------|---------|
| 新增的校验规则 | 代码中实现但通用上下文未记录的规则 |
| 修正的规则理解 | 开发中发现的规则误解或歧义澄清 |
| 规则的优先级/执行顺序 | 多个规则间的冲突解决方案 |

#### 2.3 API 知识

| 抽取内容 | 判断依据 |
|---------|---------|
| 新调用的服务/API 方法及其用法 | design/tasks 中发现的新接口调用 |
| API 调用的注意事项/坑 | 开发中踩过的 API 使用陷阱 |
| 参数约定/返回值含义 | 文档未记录但开发中发现的约定 |

#### 2.4 数据表/字段知识

| 抽取内容 | 判断依据 |
|---------|---------|
| 新增的 DDL（表/字段） | tasks 中的 DDL 定义 |
| 字段含义的澄清 | 开发中发现的字段语义 |
| 表间关系的发现 | 开发中揭示的隐式关联 |

#### 2.5 枚举值与字典

| 抽取内容 | 判断依据 |
|---------|---------|
| 新增的枚举定义 | 代码中使用但 `data/` 下枚举字典类文档未收录的 |
| 枚举值的语义澄清 | 原有枚举值含义不明确的被澄清 |

#### 2.6 工程约束与模式

| 抽取内容 | 判断依据 |
|---------|---------|
| 新发现的编码模式 | 可被后续需求复用的实现模式 |
| 踩坑记录 | 开发中遇到的非预期行为 |
| 设计约束的补充 | 实现中发现的新约束 |

#### 2.7 设计决策

| 抽取内容 | 判断依据 |
|---------|---------|
| 关键的"为什么这么做"决策 | proposal/design 中的 trade-off 分析 |
| 被否决的方案及原因 | 备选方案被排除的理由（避免后来者再次尝试） |

---

### 3. 归属判断

对每条抽取的知识，判断其归属：

| 归属 | 判断标准 | 目标 |
|------|---------|------|
| **通用上下文** | 对未来其他需求也有参考价值的 | `.ai-sdd/context/{分类}/` |
| **change 专属** | 仅对当前需求有意义的临时约束 | 保留在 `changes/{change-name}/` |
| **已覆盖/重复** | 现有上下文已有相同或更好的描述 | 跳过 |

归属判断原则：

- **宁可通用，不要专属** — 如果有合理理由认为知识对未来需求有用，归入通用
- **权威源优先** — 如果现有上下文已有描述，且新知识仅是补充细节，合并到现有文件
- **冲突时标记** — 如果新知识与现有上下文矛盾，标记为冲突项，不自动覆盖

---

### 4. 去重与冲突检查

#### 4.1 去重

对每条知识候选项，对照现有上下文进行去重：

```
检查路径：.ai-sdd/context/{对应分类}/ 下的相关文件
比对方式：语义去重（不是文本精确匹配）
```

去重结果标记：

- ✅ **新增** — 现有上下文中无此信息
- 🔄 **补充** — 现有上下文有基础描述，本次知识可补充细节
- ⏭️ **重复** — 现有上下文已有同等或更优描述，跳过
- ⚠️ **冲突** — 与现有上下文矛盾，需人工确认

#### 4.2 冲突处理

对标记为冲突的知识项：

- 明确列出"现有描述"和"新发现"的差异
- 分析可能的原因（上下文过时？需求特殊？理解偏差？）
- 给出建议（更新现有 / 保留现有 / 两者共存并区分适用场景）

---

### 5. 生成回流报告

输出到文件：

```
.ai-sdd/requirements/{change-name}/harvest-{date}.md
```

#### 5.1 报告格式

按需读取 `assets/templates/harvest-report.md`，按其结构写入回流报告。

---

### 6. 确认与引导

向用户展示报告摘要，按需读取 `assets/templates/harvest-report.md` 中的 §Phase 6 ask-questions 模板调用 ask-questions 工具确认。

---

## 与其他技能的关系

```
开发完成
   │
   ▼
openspec-verify-change     ← 验证实现是否符合 artifacts
   │
   ▼
context-harvest（本技能）   ← 从开发过程中提取新增知识
   │
   ▼ 输出 harvest-{date}.md
   │
   ▼ 用户确认
   │
   ▼
context-update             ← 将已确认知识注入通用上下文
   │
   ▼
openspec-archive-change    ← 归档 change
```

---

## 重要规则

1. **不直接修改上下文** — 本技能只产出回流报告，实际注入由 `context-update` 执行。
2. **权威源优先** — 现有通用上下文中的描述，除非明确有误，否则不建议覆盖。
3. **冲突不自动解决** — 冲突项必须由用户确认处理方式。
4. **来源可追溯** — 每条知识都标注来源（哪个 artifact、哪段代码、哪个测试结论），方便核实。
5. **增量而非全量** — 只收割"新增"的知识，不复制已有上下文中的内容。
6. **通用优先** — 有复用价值的知识优先归入通用上下文，减少知识孤岛。
7. **格式对齐现有文件** — 建议注入的内容格式需与目标文件现有风格一致。
