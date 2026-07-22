# PRD：打通模拟面试与知识库 — RAG 增强出题

> 版本：v1.0 | 日期：2026-07-21 | 优先级：P0 | 状态：待评审

---

## 1. 需求背景

### 1.1 现状

当前系统存在两个独立的核心能力，彼此割裂：

| 能力 | 现状 |
|------|------|
| **知识库(RAG)** | 用户可上传 PDF/DOCX/Markdown 文档，系统自动分块 + 向量化，支持基于知识库的问答对话 |
| **模拟面试** | 基于 Skill 驱动出题（10+ 方向），LLM 动态生成面试题目，支持文字面试和语音面试 |

**问题：** 面试出题完全依赖 LLM 的通用知识，无法利用用户上传的知识库内容。例如，用户上传了《Spring Cloud 微服务实战》文档，模拟面试时出题方向仍然是"Java 后端"的通用题，而不是基于该文档内容的针对性问题。

### 1.2 用户痛点

- 用户上传了大量专业资料到知识库，但面试时无法体现这些资料的价值
- 面试题目与用户关心的领域（上传的文档）脱节，练习效果不理想
- 知识库变成了一个孤立的"问答助手"，与核心面试功能没有联动

---

## 2. 需求目标

### 2.1 核心目标

**让模拟面试（文字 + 语音）能够基于用户选择的知识库文档，通过 RAG 检索增强出题，使面试题目更贴近用户上传的专业资料。**

### 2.2 量化指标

| 指标 | 目标值 |
|------|--------|
| 知识库关联的面试题与知识库内容的相关度 | > 80%（人工评估） |
| 出题接口响应时间增量 | < 3s（对比现网出题） |
| 支持的面试类型 | 文字面试 + 语音面试 |
| 可选知识库数量 | 1-N 个（多选） |

---

## 3. 功能范围

### 3.1 包含功能

| 编号 | 功能 | 说明 |
|------|------|------|
| F1 | 创建面试时选择知识库 | 在面试配置弹窗中增加知识库多选，查询用户已上传的知识库列表 |
| F2 | RAG 增强出题 | 出题时检索关联知识库内容，注入 Prompt 上下文，生成知识库相关题目 |
| F3 | 参考答案增强 | 评估答案时，也基于知识库内容生成更准确的参考答案 |
| F4 | 面试记录关联知识库 | 面试会话/记录中展示本次面试关联的知识库，方便回溯 |
| F5 | 语音面试兼容 | 语音面试的面试配置中也支持选择知识库 |

### 3.2 不包含功能

| 编号 | 功能 | 说明 |
|------|------|------|
| N1 | 知识库内容的题目自动抽取/预生成 | 本期不涉及，仅做动态 RAG 检索 |
| N2 | 知识库题目存入题库 | 依赖后续"题库管理"需求 |
| N3 | 知识库关联的面试统计分析 | 依赖后续"面试数据分析看板"需求 |

---

## 4. 用户流程

### 4.1 文字面试流程

```mermaid
flowchart TD
    A([用户进入面试中心]) --> B[点击"开始面试"]
    B --> C[配置弹窗：选择 Skill / 难度 / 题数]
    C --> D{是否选择知识库?}
    D -->|是| E[多选知识库文档]
    D -->|否| F[不选择，沿用现有纯 LLM 出题]
    E --> G[点击"开始面试"]
    F --> G
    G --> H{出题时}
    H -->|关联了知识库| I[RAG 检索知识库内容片段]
    H -->|未关联知识库| J[纯 LLM 出题 现有逻辑]
    I --> K[将检索片段注入 Prompt 上下文]
    K --> L[LLM 生成题目]
    J --> L
    L --> M[进入面试页面，展示题目]
    M --> N[用户答题]
    N --> O[AI 评估答案]
    O --> P{参考答案生成}
    P -->|关联了知识库| Q[基于知识库内容生成参考答案]
    P -->|未关联| R[LLM 生成通用参考答案]
    Q --> S[展示评估结果]
    R --> S
```

### 4.2 语音面试流程

语音面试复用相同逻辑，在创建语音面试会话时同样支持选择知识库。

---

## 5. 功能详述

### F1：创建面试时选择知识库

**触发条件**：用户在面试配置弹窗中点击"选择知识库"

**交互设计**：
- 在现有面试配置弹窗（`UnifiedInterviewModal`）中新增"知识库"区域
- 展示已上传的知识库列表（名称 + 分类 + 文件大小），支持多选
- 默认不选择（保持向后兼容）
- 选择后展示已选知识库标签，可取消选择

**数据模型变更**：
- `CreateInterviewRequest` 新增字段：`List<Long> knowledgeBaseIds`（可选，为空时不启用 RAG）

**API 依赖**：
- 复用 `GET /api/knowledgebase` → 获取知识库列表
- 复用 `GET /api/knowledgebase/categories` → 获取分类

### F2：RAG 增强出题

**触发条件**：`knowledgeBaseIds` 非空时，出题过程启用 RAG 增强

**处理流程**：
1. 根据 `skillId` 和 `difficulty` 确定出题方向
2. 调用 `KnowledgeBaseQueryService` 检索关联知识库中的相关内容
   - 检索 query：基于 Skill 方向 + 当前面试阶段构建
   - 检索参数：topK=5, minScore=0.5
3. 将检索到的文档片段注入出题 Prompt 的上下文
4. LLM 基于知识库内容 + Skill 方向生成题目
5. 题目中允许引用知识库中的概念、术语、场景

**Prompt 设计**：
```
你是一位专业的面试官。请基于以下知识库内容，为 {skillId} 方向生成 {questionCount} 道面试题。

知识库参考内容：
{检索到的文档片段}

要求：
- 题目应紧密围绕知识库内容，考察候选人对这些知识的理解
- 允许在题干中引用知识库中的具体概念、术语或场景
- 难度为 {difficulty}，题目应有层次递进
```

**技术约束**：
- 知识库检索不得阻塞出题主流程，超时 5s 后降级为纯 LLM 出题
- 检索结果为空时，降级为纯 LLM 出题并提示用户"知识库中未检索到相关内容，将使用通用出题"

### F3：参考答案增强

**触发条件**：面试关联了知识库，且评估阶段需要生成参考答案

**处理流程**：
1. 评估服务（`UnifiedEvaluationService`）在生成参考答案时，额外检索关联知识库
2. 将检索到的知识库内容注入参考答案生成 Prompt
3. 参考答案中标注"基于知识库《XXX》内容"

### F4：面试记录关联知识库

**触发条件**：面试创建时关联了知识库

**数据变更**：
- `InterviewSessionEntity` 新增字段：`knowledgeBaseIds`（JSON 或关联表）
- 面试详情页（`InterviewDetailPanel`）展示本次面试关联的知识库列表

### F5：语音面试兼容

**变更范围**：
- `VoiceInterviewController.createSession` 的 `CreateSessionRequest` 增加 `knowledgeBaseIds`
- 语音面试出题流程复用相同的 RAG 增强逻辑

---

## 6. 技术方案概要

### 6.1 后端变更

| 模块 | 变更内容 |
|------|----------|
| `interview/model/CreateInterviewRequest` | 新增 `List<Long> knowledgeBaseIds` 字段 |
| `interview/service/InterviewQuestionService` | 注入 `KnowledgeBaseQueryService`，出题前检索知识库 |
| `interview/model/InterviewSessionEntity` | 新增 `knowledgeBaseIds` 字段（JSON 或关联表） |
| `interview/InterviewController` | 创建面试时接收并传递 `knowledgeBaseIds` |
| `voiceinterview/dto/CreateSessionRequest` | 新增 `List<Long> knowledgeBaseIds` 字段 |
| `voiceinterview/service/VoiceInterviewService` | 出题前检索知识库 |
| `common/evaluation/UnifiedEvaluationService` | 评估时检索知识库增强参考答案 |
| 数据库 | 新增 `interview_session_knowledge_bases` 关联表 |

### 6.2 前端变更

| 模块 | 变更内容 |
|------|----------|
| `components/UnifiedInterviewModal` | 新增知识库多选区域 |
| `pages/InterviewHubPage` | 传递知识库选择到创建面试流程 |
| `pages/VoiceInterviewPage` | 传递知识库选择到创建语音面试 |
| `components/InterviewDetailPanel` | 展示关联知识库列表 |
| `api/interview.ts` | `CreateInterviewRequest` 增加 `knowledgeBaseIds` |
| `api/voiceInterview.ts` | `CreateSessionRequest` 增加 `knowledgeBaseIds` |

### 6.3 数据库变更

```sql
-- 面试会话与知识库关联表
CREATE TABLE interview_session_knowledge_bases (
    session_id BIGINT NOT NULL,
    knowledge_base_id BIGINT NOT NULL,
    PRIMARY KEY (session_id, knowledge_base_id),
    FOREIGN KEY (session_id) REFERENCES interview_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (knowledge_base_id) REFERENCES knowledge_bases(id) ON DELETE CASCADE
);
```

---

## 7. 非功能需求

### 7.1 性能

- 知识库检索不得阻塞出题主流程，超时 5s 后降级
- 检索结果为空时优雅降级

### 7.2 兼容性

- 向后兼容：`knowledgeBaseIds` 为空时，完全沿用现有逻辑
- 语音面试和文字面试共用同一套 RAG 增强逻辑

### 7.3 安全

- 用户只能选择自己拥有的知识库（依赖后续"多用户系统"需求，当前暂不做限制）

---

## 8. 验收标准

| 编号 | 验收项 | 验收方式 |
|------|--------|----------|
| AC1 | 创建面试时能看到知识库选择入口 | 人工走查 |
| AC2 | 选择知识库后，面试题目与知识库内容相关 | 人工评估 |
| AC3 | 不选择知识库时，面试流程与现有完全一致 | 回归测试 |
| AC4 | 语音面试同样支持知识库选择 | 人工走查 |
| AC5 | 面试详情页展示关联的知识库 | 人工走查 |
| AC6 | 知识库检索超时或为空时，降级为通用出题 | 测试验证 |

---

## 9. 风险与依赖

| 风险 | 影响 | 缓解措施 |
|------|------|----------|
| RAG 检索延迟影响出题体验 | 创建面试等待时间变长 | 设置 5s 超时 + 降级兜底 |
| 知识库内容与 Skill 方向不匹配 | 检索结果无意义 | 降级为通用出题 |
| 知识库内容质量差 | 题目质量下降 | 依赖用户上传高质量文档 |

---

## 10. 附录

### 10.1 相关文件

| 文件 | 说明 |
|------|------|
| `app/.../interview/model/CreateInterviewRequest.java` | 面试创建请求，需新增 `knowledgeBaseIds` |
| `app/.../interview/service/InterviewQuestionService.java` | 出题服务，需注入 RAG 检索 |
| `app/.../knowledgebase/service/KnowledgeBaseQueryService.java` | 知识库检索服务，复用 |
| `app/.../common/evaluation/UnifiedEvaluationService.java` | 统一评估服务，需增强参考答案 |
| `frontend/src/components/UnifiedInterviewModal.tsx` | 面试配置弹窗，需增加知识库选择 |
| `frontend/src/api/knowledgebase.ts` | 知识库 API，复用 |

### 10.2 术语说明

| 术语 | 说明 |
|------|------|
| RAG | Retrieval-Augmented Generation，检索增强生成 |
| Skill | 面试方向（如 java-backend, frontend 等），定义考察范围 |
| 降级 | 当 RAG 检索不可用时，回退到纯 LLM 出题 |