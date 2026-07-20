---
name: ai-new-change
description: "AI 驱动的新需求变更流程：接收需求文档（Word/Excel/PDF/Markdown/文本），自动转换格式、采集需求与发现上下文缺口、交互式补齐信息、更新上下文库、最终创建 OpenSpec change。用于 '新需求'、'ai new change'、'新建变更'、'创建 change' 等场景。"
version: 2.0.0
updated: 2026-06-15

---

# AI 驱动的新需求变更流程（AI New Change）

从原始需求文档出发，完成格式转换、需求采集、缺口发现、上下文补充，最终创建标准化 OpenSpec change。全程中文交互。

---

## 触发方式

- `/ai-new-change <需求描述或文件路径>`
- `/ai-new-change`（交互式引导）
- "新需求"
- "创建一个新的 change"
- "ai new change"

---

## 输入参数

| 参数 | 必填 | 说明 | 默认值 |
|------|------|------|--------|
| 需求来源 | 是 | 需求文本、附件文档路径（.doc/.docx/.xls/.xlsx/.pdf/.md）、或直接在对话中描述 | — |

---

## 全流程概览

```
需求输入（文档/文本）
    │
    ▼
Phase 1: 格式转换 + change 名称确认 + 文档归档到 requirements/
    │
    ▼
Phase 2: 需求采集与缺口发现（调用 context-discover 技能）
    │
    ▼ 输出 .ai-sdd/requirements/{change-name}/discover-{YYYY-MM-DD}.md
    │
    ▼
Phase 2.5: 实现要求补采（抽取原始文档中的实现指示，追加到 discover 文件）
    │
    ▼
Phase 3: 用户审阅与确认
    │
    ▼
Phase 4: 上下文更新（调用 context-update 技能）
    │
    ▼
Phase 5: 创建 OpenSpec Change（openspec new change）
    │
    ▼
完成 — 输出 change 摘要
```

---

## 详细步骤

### Phase 1: 接收需求、格式转换、change 名称确认、文档归档

#### 1.1 获取需求输入

**若用户触发时已在消息中提供了需求内容（文本描述或文件路径），直接使用，跳过本步骤引导。**

否则，按需读取 `assets/templates/new-change-prompts.md` 中的「Phase 1.1 需求来源 ask-questions」段调用工具引导用户。

#### 1.2 判断格式并转换

根据输入类型处理：

| 输入类型 | 处理方式 |
|---------|---------|
| **直接文本/对话描述** | 将文本内容保留在内存中，进入 1.3 |
| **.md 文件** | 读取文件内容，进入 1.3 |
| **.doc/.docx/.xls/.xlsx/.pdf 文件** | 调用 `MarkDocsDown.py` 转换后读取结果目录中的 `.md`，进入 1.3 |

**调用转换脚本（.doc / .docx / .xls / .xlsx / .pdf）：**

```bash
python3 <skills-root>/_shared/MarkDocsDown.py "<文件路径>"
```

其中 `<skills-root>` 按本技能所在目录的父目录定位（即 `ai-new-change/` 与 `_shared/` 同级），常见取值如下，按当前安装实际探测：

- `.github/skills/`
- `.claude/skills/`
- `.cursor/skills/`
- `.opencode/skills/`
- `.qoder/skills/`
- `.trae/skills/`

> 说明：本技能复用 `_shared/MarkDocsDown.py`，与 `ai-prepare-change` 使用同一脚本，确保转换逻辑一致。默认结果目录为源文件同级的同名目录，例如 `input.docx` -> `input/input.md`、`input/resources/`；用 stdout 的 `[MarkDocsDown] Markdown:` 核对根 Markdown 实际路径。找不到 `MarkDocsDown.py` 时按上述常见路径 fallback，仍找不到则记录为阻塞。

读取规则：

1. 进入同名结果目录读取解析出的 `.md` 文件。
2. 若 Markdown 中包含图片链接或嵌入文档子链接，在 5 层目录范围内继续沿相对链接递归读取；文档子链接仍先用 `MarkDocsDown.py` 解析。
3. Markdown 文件超过 10000 行时，先征询用户同意再读取。

转换完成后展示摘要：

```
✅ 文档转换完成
- 源文件：XXX.docx
- Markdown：XXX.md（N 行）
- 抽取图片：M 张 → resources/
```

若转换脚本提示依赖安装或执行失败，先按错误修复输入路径或运行环境；不要绕过 `MarkDocsDown.py` 自行转换。

#### 1.3 推导并确认 change 名称

**按以下优先级推导 change-name（高优先级命中即停止）**：

##### 优先级 A：从 `.aibase/cache/current-requirement.json` 读取 DMP 编号

读取项目根目录下的 `.aibase/cache/current-requirement.json`（workspace 根，与 `project-profile.yaml` 同级）。

若文件存在且 `dmp` 字段非空，用 ask-questions 让用户确认：

```
header: "Change 名称"
question: "已从 .aibase/cache/current-requirement.json 读取 DMP 需求编号 '{dmp}'，是否作为 change 名称？"
options:
  - label: "{dmp}"
    description: "使用 DMP 平台需求编号"
    recommended: true
  - label: "我想用其他名称"
allowFreeformInput: true
```

##### 优先级 B：从需求文档文件名中提取编号

若优先级 A 未命中（缓存不存在或 `dmp` 为空），尝试从用户传入的**需求文档文件名/目录名**中提取编号。

提取思路：文件名中通常有一段由数字、英文、`-`、`_` 组成的编号（前缀或后缀），取出来给用户确认即可——即使提取不精确，用户也可以手动修改。

示例：
- `2026-05-3-REQ-SX-001-家庭宽带变更.docx` → 建议 `2026-05-3-REQ-SX-001`
- `DMP-12345-客户视图优化.pdf` → 建议 `DMP-12345`

若提取成功，用 ask-questions 确认（同上结构）；若失败，回退到优先级 C。

##### 优先级 C：根据需求内容推导 kebab-case

若以上两步均未命中，根据需求内容推导 kebab-case（英文小写、单词间用 `-`），用 ask-questions 确认。

记录确定后的 `{change-name}`，后续所有步骤使用此值。
```

记录确定后的 `{change-name}`，后续所有步骤使用此值。

#### 1.4 确认需求文档归档到 requirements 目录

目标归档路径：`.ai-sdd/requirements/{change-name}/`

检查需求文档（.md 格式）是否已在此目录中：

| 来源 | 检查结果 | 操作 |
|------|---------|------|
| 本来就来自 `.ai-sdd/requirements/{change-name}/` | 已在目标位置 | 跳过，无需操作 |
| 来自其他路径的 .md 文件 | 不在目标位置 | 复制到 `.ai-sdd/requirements/{change-name}/` |
| 来自 .doc/.docx/.xls/.xlsx/.pdf（已转换为 .md） | 不在目标位置 | 将转换后的 .md 复制到 `.ai-sdd/requirements/{change-name}/` |
| 直接文本/对话描述 | 没有文件 | 将文本内容写入 `.ai-sdd/requirements/{change-name}/requirement-{YYYY-MM-DD}.md` |

若目录不存在，自动创建 `.ai-sdd/requirements/{change-name}/`。

完成后输出：

```
📁 需求文档已归档 → .ai-sdd/requirements/{change-name}/XXX.md
```

#### 1.5 确认上下文目录

确认以下路径存在，若不存在提示用户检查工作区配置：

```
.ai-sdd/context/context-index.yaml  ← context-index 入口
.ai-sdd/requirements/               ← 需求特定资料
```

---

### Phase 2: 需求采集与缺口发现

**直接调用 `context-discover` 技能**，传入以下参数：

- change 名称：`{change-name}`（来自 Phase 1.3）
- 需求文档路径：`.ai-sdd/requirements/{change-name}/XXX.md`（来自 Phase 1.4）

context-discover 技能将完整执行：需求要素解析（11 个维度，含"可参考的代码"维度通过 GitNexus 主动挖掘可复用代码）、上下文覆盖度检查、交互式头脑风暴，并产出 discover 文件：

```
.ai-sdd/requirements/{change-name}/discover-{YYYY-MM-DD}.md
```

> 不要在本技能中重复实现 context-discover 的逻辑，直接调用以确保维度完整且始终保持同步。

---

### Phase 2.5: 实现要求补采

context-discover 产出 discover 文件后，重新审阅 Phase 1 归档到 `.ai-sdd/requirements/{change-name}/` 的原始需求文档，从中提取 discover 阶段可能遗漏的**非需求性的实现层面信息**，追加到 discover 文件末尾。

补采范围（已在 discover 文件中覆盖的内容不重复）：

| 补采类型 | 说明 | 示例 |
|---------|------|------|
| **技术选型指示** | 文档中明确指定的技术实现方式或约束 | "必须用 Redis 缓存"、"走 MQ 异步"、"用 XX 加密算法" |
| **代码/配置片段** | 文档中给出的代码示例、配置参考或类名/方法名引用 | 特定 SQL 片段、JSON 配置、指定调用的类名 |
| **隐含的实现约束** | 需求描述中隐含但未在 discover 11 个维度中显式提出的工程约束 | "复用 XX 现有接口不新增"、"不新增表"、"参照 XX 模块实现" |

补采结果以 `### 实现要求补采` 小节追加到 discover 文件末尾。无新增内容时标注"无需补采"并跳过。

---

### Phase 3: 用户审阅与确认

#### 3.1 展示 discover 文件内容

向用户展示完整的 discover 文件内容，并使用 ask-questions 工具确认：

```
header: "审阅 discover 文件"
question: "请审阅以上需求采集结果。是否确认？"
options:
  - label: "确认，继续下一步"
    description: "内容无误，进入上下文更新"
    recommended: true
  - label: "需要修改"
    description: "我有补充或修正"
  - label: "暂停，稍后继续"
    description: "保存当前进度，稍后再继续流程"
allowFreeformInput: true
```

#### 3.2 处理用户反馈

如果用户选择"需要修改"：
- 接收用户的补充或修正意见
- 更新 discover 文件中的对应条目
- 重新展示修改后的内容
- 再次确认

如果用户选择"暂停"：
- 确认 discover 文件已落盘到 `.ai-sdd/requirements/{change-name}/discover-{YYYY-MM-DD}.md`
- 输出恢复提示（见"恢复机制"章节）
- 结束流程

---

### Phase 4: 上下文更新

**直接调用 `context-update` 技能**，传入 discover 文件路径：

```
.ai-sdd/requirements/{change-name}/discover-{YYYY-MM-DD}.md
```

context-update 技能将负责：
- 分析 discover 内容并判定归属（通用上下文 vs change 专属上下文）
- 输出合并计划（含操作类型：追加已有文件 / 新建 change 专属文件 / 用户确认后新建通用文件）
- 等待用户确认计划后执行合并
- 更新 `context-index.yaml` 与相关目录 `README.md` / 索引

> 重要：对通用上下文目录（`changes/` 以外）的**新建文件**操作，必须经用户确认方可执行；change 专属目录可自由创建。

---

### Phase 5: 创建 OpenSpec Change

> 复用 Phase 1.3 确认的 `{change-name}`，禁止在本阶段重新推导新的change-name。

#### 5.1 创建 change

```bash
openspec new change "{change-name}"
```

若 change 已存在，提示用户选择：继续已有 change 还是重新创建。

#### 5.2 查看状态

```bash
openspec status --change "{change-name}"
```

#### 5.3 输出最终摘要

按需读取 `assets/templates/new-change-prompts.md` 中的「Phase 5.3 最终摘要」段，按其骨架填充并输出。

---

## 恢复机制

如果流程在中途暂停，重新触发时自动检查以下条件并向用户确认恢复点：

| 检测条件 | 恢复点 |
|---------|--------|
| `.ai-sdd/requirements/{change-name}/discover-*.md` 存在，且 `openspec/changes/{change-name}/` 不存在 | 从 Phase 3 继续（审阅 discover） |
| `.ai-sdd/requirements/{change-name}/discover-*.md` 存在，且 `openspec/changes/{change-name}/` 已存在 | 直接使用 `/openspec-continue-change {change-name}` 从 proposal 开始 |
| `.ai-sdd/requirements/{change-name}/` 存在但无 discover 文件 | 从 Phase 2 继续（重新执行 context-discover） |
| 以上均不存在 | 从 Phase 1 重新开始 |

---

## 与其他技能的关系

```
ai-new-change（本技能 — 编排器）
    │
    ├── Phase 1: 内置文档转换（MarkDocsDown.py）+ 文档归档
    ├── Phase 2: 调用 context-discover 技能（完整 11 维度）
    ├── Phase 3: 用户审阅确认（交互式）
    ├── Phase 4: 调用 context-update 技能
    └── Phase 5: 调用 openspec CLI（openspec new change）
```

本技能是一个**编排器（Orchestrator）**，通过调用独立技能完成各子阶段，而不是内联精简版本，确保各技能逻辑保持同步。

---

## 重要规则

1. **全程中文**：所有输出、提问、提示都使用中文，包括内部思考过程。
2. **上下文目录约定**：上下文根目录为 `.ai-sdd/context/`（SDD 工作区标准约定），requirements 根目录为 `.ai-sdd/requirements/`。`changes/` 以外的具体分类目录运行时扫描 `.ai-sdd/context/` 下实际存在的一级目录得到（标准分类如 `business / data / engineering / system / security / supplementary`），不在本技能中硬编码。
3. **核心步骤不可跳过**：Phase 2（需求采集）、Phase 3（用户确认门）、Phase 5（创建 change）为必经步骤。Phase 1 的格式转换和文档归档视输入类型决定是否执行；Phase 4 上下文更新用户可在确认计划时选择跳过。
4. **用户确认门**：Phase 3（审阅 discover）和 Phase 4（合并计划）是必经的用户确认点，不可自动跳过。
5. **幂等安全**：如果 change 已存在，提示用户选择继续已有 change 还是创建新的。
6. **文档不删除**：转换产生的中间文件（.md、图片）保留不删除。
7. **索引必须更新**：任何上下文文件的新增或修改，都必须同步更新 `context-index.yaml` 与相关目录 `README.md` / 索引；change 专属上下文优先更新 `.ai-sdd/context/changes/{change-name}/README.md`（由 context-update 技能负责）。
8. **change 名称约定**：按优先级 A（`.aibase` 缓存 `dmp`）→ B（文件名编号提取）→ C（内容推导 kebab-case）推导，高优先级命中即停止。确认后全阶段复用，禁止重新推导或读取 `.aibase` 缓存。
