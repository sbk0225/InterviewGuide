# 系统设计 — 打通模拟面试与知识库（RAG 增强出题）

> 设计模式：direct（`project-profile.yaml` → `sdd.design-mode: direct`）
> 状态：正式设计，基于已确认的 proposal + specs 生成。

---

## Context

### 背景

模拟面试平台当前出题和评估流程完全基于 LLM 通用知识 + 用户简历内容，无法利用用户已上传到知识库的专业文档。知识库模块已具备向量检索能力（`KnowledgeBaseVectorService.similaritySearch`），但该能力仅服务于 RAG 对话查询，与面试出题、评估流程割裂。

**来源**：proposal.md § AS-IS / TO-BE

### 当前状态

1. **出题流程**：`InterviewQuestionService.generateQuestionsBySkill()` 接收 skillId、difficulty、resumeText 等参数，通过 Prompt 模板调用 LLM 生成题目。无简历时走 `generateDirectionOnly()`，有简历时并行调用简历题（60%）和方向题（40%）。
   - 证据：`app/.../interview/service/InterviewQuestionService.java:120-170`
2. **知识库向量检索**：`KnowledgeBaseVectorService.similaritySearch(query, knowledgeBaseIds, topK, minScore)` 已支持按知识库 ID 列表过滤、相似度阈值过滤和降级回退，可直接复用。
   - 证据：`app/.../knowledgebase/service/KnowledgeBaseVectorService.java:90-130`
3. **评估流程**：`UnifiedEvaluationService.evaluate(chatClient, sessionId, qaRecords, resumeText, referenceContext)` 已有 `referenceContext` 参数，原用于简历内容作为参考基线，可扩展为承载知识库检索结果。
   - 证据：`app/.../common/evaluation/UnifiedEvaluationService.java:97-130`
4. **面试会话实体**：`InterviewSessionEntity` 目前无知识库关联字段。会话创建通过 `InterviewSessionService.createSession(CreateInterviewRequest)` → `persistenceService.saveSession()` 写入数据库。
   - 证据：`app/.../interview/model/InterviewSessionEntity.java:13-80`、`app/.../interview/service/InterviewSessionService.java:60-110`
5. **语音面试**：`VoiceInterviewService.createSession(CreateSessionRequest)` 创建语音会话，`CreateSessionRequest` 无 knowledgeBaseIds 字段。
   - 证据：`app/.../voiceinterview/dto/CreateSessionRequest.java:1-31`
6. **前端**：`UnifiedInterviewModal` 负责面试配置弹窗，当前无知识库选择区域。
   - 证据：`frontend/src/components/UnifiedInterviewModal.tsx:1-249`

### 约束

| 约束 | 来源 | 类型 |
|------|------|------|
| 知识库检索超时 5s 后降级 | specs § rag-enhanced-question-generation Scenario: 检索超时降级 | 功能 |
| 相似度阈值 0.5，低于丢弃 | specs § rag-enhanced-question-generation Scenario: 检索结果质量不足降级 | 功能 |
| knowledgeBaseIds 为空时沿用现有逻辑 | specs § rag-enhanced-question-generation Scenario: 未选择知识库 | 向后兼容 |
| 文字面试和语音面试共用 RAG 增强逻辑 | proposal § TO-BE 第4点 | 架构 |
| 降级时向前端返回提示信息 | specs § rag-enhanced-question-generation Scenario: 检索超时降级 | 功能 |
| 评估阶段降级对用户透明（不展示提示） | specs § interview-evaluation Scenario: 评估阶段检索超时 | 功能 |
| 检索 Query 结合 Skill 方向名称 + 难度构建 | proposal § 待确认项 D1 | 设计 |
| 出题响应时间增量 < 3s | proposal § 已知风险 | 性能 |
| 仅已向量化完成的知识库可选 | specs § interview-knowledge-binding Scenario: 选择知识库 | 功能 |

---

## Goals / Non-Goals

### Goals

1. **出题 RAG 增强**：在 `InterviewQuestionService.generateQuestionsBySkill()` 中注入知识库向量检索步骤，将检索结果片段注入 LLM 出题 Prompt，使题目内容贴近用户专业知识库。
2. **面试-知识库关联**：支持创建面试时选择知识库，关联关系持久化到数据库，面试详情页展示关联知识库。
3. **评估 RAG 增强**：复用 `UnifiedEvaluationService.evaluate()` 已有的 `referenceContext` 参数，传入知识库检索结果，增强参考答案质量。
4. **降级兜底**：检索失败/超时/结果为空/质量不足时，自动降级为纯 LLM 模式，不阻塞面试流程。
5. **语音面试兼容**：语音面试出题和评估共用同一套 RAG 增强逻辑。

### Non-Goals

- 知识库自动关联推荐（根据 Skill 方向自动推荐）
- 知识库内容实时增量向量化
- 基于知识库的追问生成（仅影响首轮出题和评估）
- 知识库文档权限控制变更
- 来源：proposal § 不包含

---

## Decisions

### D1：RAG 检索注入位置 — 在 `generateQuestionsBySkill()` 方法内，LLM 调用前

**理由**：出题主入口 `generateQuestionsBySkill()` 是唯一调用 LLM 生成题目的方法。将 RAG 检索步骤插入该方法内部（在构建 Prompt 变量之前），可以最小化改动面，且文字面试和语音面试（通过 `VoiceInterviewService` 内部调用同一出题逻辑）自动受益。

**替代方案 A**：在 `InterviewSessionService.createSession()` 中先检索再传入。拒绝原因：会话服务不应关心出题细节；语音面试 `VoiceInterviewService` 有独立的会话创建流程，会导致重复代码。

**替代方案 B**：抽取独立的 `RagEnhancedQuestionService` 包装类。拒绝原因：过度抽象，当前需求只在出题流程中增加一个检索步骤，不需要独立服务层。

**证据**：`InterviewQuestionService.generateQuestionsBySkill()` 是唯一调用方（GitNexus impact: LOW, 0 upstream callers），`InterviewSessionService.createSession():78` 直接调用该方法。

**影响**：`InterviewQuestionService` 需新增 `KnowledgeBaseVectorService` 依赖和 `knowledgeBaseIds` 参数。`InterviewSessionService.createSession()` 需透传 `knowledgeBaseIds`。

---

### D2：知识库关联存储 — 新建 `interview_session_knowledge_bases` 关联表

**理由**：知识库与面试会话是多对多关系（一个面试可选多个知识库，一个知识库可被多个面试关联）。使用独立关联表符合数据库范式，支持按知识库查询关联的面试列表，且便于后续扩展（如记录检索时的向量化状态快照）。

**替代方案 A**：在 `interview_sessions` 表新增 JSON 列存储 knowledgeBaseIds。拒绝原因：JSON 列不支持高效的反向查询（按知识库查面试），且不利于后续扩展关联元数据。

**替代方案 B**：在 `interview_sessions` 表新增逗号分隔字符串列。拒绝原因：违反第一范式，查询和索引效率低。

**证据**：`InterviewSessionEntity` 当前无知识库关联字段（L13-L80），`interview_sessions` 表已存在多个索引。

**影响**：需新增 DDL 创建关联表；`InterviewSessionEntity` 新增 `@OneToMany` 关联（或通过 Repository 查询）；`InterviewPersistenceService.saveSession()` 需同步写入关联表。

---

### D3：RAG 检索 Query 构建策略 — Skill 方向名称 + 难度描述

**理由**：已确认决策（proposal § 待确认项 D1）。Skill 方向名称（如"Java 后端"）和难度（如"中级/1-3年经验"）组合能有效约束检索范围，提高检索结果与面试方向的相关性。

**替代方案 A**：只用 Skill 名称。拒绝原因：缺少难度维度，检索结果可能偏离目标难度层次。

**替代方案 B**：加入简历内容。拒绝原因：知识库检索的目的是利用专业知识库，而非简历内容；简历内容已单独作为 LLM Prompt 上下文。

**影响**：检索 Query 格式为 `"{skillName} {difficultyDescription}"`，截断至合理长度。

---

### D3A：后端中心归属决策

由于本项目仅有一个后端仓库 `app`（`type: backend`, `center_type: BSV`），所有变更均在 `app` 仓库内完成，不涉及跨中心调用。

| 维度 | 决策 |
|------|------|
| 数据域 | 面试会话（interview_sessions） + 知识库关联（新表） |
| 目标表/DAO | `interview_sessions`（已有）、`interview_session_knowledge_bases`（新增） |
| 实施仓库 | `app`（唯一后端仓库） |
| 判断依据 | 面试会话数据归属面试模块，知识库关联是面试会话的扩展属性 |
| 跨中心调用 | 不涉及（单仓库） |

---

### D3B：同步/异步处理决策

| 场景 | 模式 | 判断依据 |
|------|------|---------|
| 出题阶段 RAG 检索 | **同步** | 检索结果必须在 LLM 调用前获取，阻塞等待是合理的；检索超时 5s 兜底 |
| 评估阶段 RAG 检索 | **同步**（在已有异步评估任务内） | 评估任务本身已通过 Redis Stream 异步执行，检索作为评估子步骤在任务内同步执行即可 |
| 会话创建 | **同步** | 无变化，仅透传 knowledgeBaseIds 参数 |

**用户体验影响**：出题时增加检索耗时（目标 < 3s），超时 5s 后降级。评估阶段透明，用户无感知。

**失败与补偿边界**：检索失败/超时/结果为空/质量不足 → 降级为纯 LLM 模式，不阻塞流程，不重试。

---

### D3C：异步业务组件设计

不涉及。本需求无新增异步任务组件，评估阶段复用已有 `EvaluateStreamProducer` / `VoiceEvaluateStreamProducer`。

---

## 详细设计

### 后端服务层设计

#### 1. 实体层（Entity）

**`InterviewSessionEntity` 修改**（`app/.../interview/model/InterviewSessionEntity.java`）：

| 变更 | 字段 | 类型 | 说明 |
|------|------|------|------|
| 新增 | `knowledgeBaseIds` | `String`（TEXT/JSON） | 存储关联知识库 ID 列表的 JSON 数组，如 `"[1, 2, 3]"`。作为冗余字段方便出题和评估时快速获取，关联表作为主数据源。 |

**新增 `InterviewSessionKnowledgeBaseEntity`**（`app/.../interview/model/InterviewSessionKnowledgeBaseEntity.java`）：

```java
@Entity
@Table(name = "interview_session_knowledge_bases")
public class InterviewSessionKnowledgeBaseEntity {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "session_id", nullable = false, length = 36)
    private String sessionId;

    @Column(name = "knowledge_base_id", nullable = false)
    private Long knowledgeBaseId;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;
}
```

#### 2. 数据访问层（Repository）

**新增 `InterviewSessionKnowledgeBaseRepository`**（`app/.../interview/repository/`）：

| 方法 | 用途 |
|------|------|
| `findBySessionId(String sessionId)` | 按会话 ID 查询关联的知识库 ID 列表 |
| `deleteBySessionId(String sessionId)` | 删除会话的知识库关联 |
| `saveAll(List<InterviewSessionKnowledgeBaseEntity>)` | 批量保存关联关系 |

#### 3. 业务服务层（Service）

**`InterviewQuestionService` 修改**（`app/.../interview/service/InterviewQuestionService.java`）：

- **新增依赖注入**：`KnowledgeBaseVectorService`
- **方法签名变更**：`generateQuestionsBySkill()` 新增参数 `List<Long> knowledgeBaseIds`
- **新增方法**：`enrichPromptWithKnowledgeBase()` — 执行知识库检索并将结果注入 Prompt 变量

```
generateQuestionsBySkill(llmProvider, skillId, difficulty, resumeText, questionCount,
    historicalQuestions, customCategories, jdText, knowledgeBaseIds)  // 新增 knowledgeBaseIds

内部流程：
1. 现有逻辑：resolveSkill → resolveDifficulty → 判断 hasResume
2. 【新增】if knowledgeBaseIds 非空：
   a. 构建检索 query = skill.name() + " " + difficultyDesc
   b. 调用 knowledgeBaseVectorService.similaritySearch(query, knowledgeBaseIds, topK=5, minScore=0.5)
   c. 设置超时 5s（CompletableFuture.orTimeout）
   d. 若检索成功且有结果：拼接为 knowledgeContext 字符串
   e. 若超时/异常/结果为空：记录降级日志，knowledgeContext = null
3. 将 knowledgeContext 注入 Prompt variables（新增占位符）
4. 现有逻辑：调用 LLM 生成题目
5. 返回结果中包含降级标记（如有）
```

**`InterviewSessionService.createSession()` 修改**（`app/.../interview/service/InterviewSessionService.java`）：

- 透传 `request.knowledgeBaseIds()` 到 `questionService.generateQuestionsBySkill()`
- 调用 `persistenceService.saveSession()` 时传入 knowledgeBaseIds
- 在 `CachedSession`（Redis）中增加 knowledgeBaseIds 字段

**`InterviewPersistenceService.saveSession()` 修改**（`app/.../interview/service/InterviewPersistenceService.java`）：

- 新增参数 `List<Long> knowledgeBaseIds`
- 保存 Session 后，批量写入 `interview_session_knowledge_bases` 表
- 将 knowledgeBaseIds JSON 写入 `InterviewSessionEntity.knowledgeBaseIds` 冗余字段

**`VoiceInterviewService.createSession()` 修改**（`app/.../voiceinterview/service/VoiceInterviewService.java`）：

- 透传 `request.getKnowledgeBaseIds()` 到出题流程（如果语音面试也走 `InterviewQuestionService`，则透传；否则需同步修改语音出题逻辑）
- 保存 `VoiceInterviewSessionEntity` 时记录 knowledgeBaseIds

**`UnifiedEvaluationService.evaluate()` 修改**（`app/.../common/evaluation/UnifiedEvaluationService.java`）：

- 评估入口接收 `List<Long> knowledgeBaseIds` 参数
- 若 knowledgeBaseIds 非空，执行知识库检索（同出题检索逻辑，复用同样的 query 构建 + 超时 + 降级）
- 将检索结果传入已有的 `referenceContext` 参数（当前该参数用于简历参考基线，知识库内容作为补充上下文拼接）
- 评估阶段降级为纯 LLM 模式，不向前端返回降级提示

#### 4. 接口层（Controller）

**`InterviewController` 修改**（`app/.../interview/controller/`）：

- `CreateInterviewRequest` 新增 `List<Long> knowledgeBaseIds`（可选，默认 null/empty）
- 创建面试接口透传该参数

**`VoiceInterviewController` 修改**（`app/.../voiceinterview/controller/`）：

- `CreateSessionRequest` 新增 `List<Long> knowledgeBaseIds`（可选）

#### 5. DTO 变更

| DTO | 变更 | 字段 |
|-----|------|------|
| `CreateInterviewRequest` | 新增 | `List<Long> knowledgeBaseIds` |
| `CreateSessionRequest`（voice） | 新增 | `List<Long> knowledgeBaseIds` |
| `InterviewSessionDTO` | 新增 | `List<Long> knowledgeBaseIds`、`boolean knowledgeBaseDegraded`（降级标记） |
| `InterviewQuestionDTO` | 新增 | `boolean knowledgeBaseDegraded`（降级标记） |

---

### 前端设计

> 技术栈：React + TypeScript + Tailwind CSS（来源：`project-profile.yaml` → `repositories[].framework: React`）

#### 路由与组件

| 路由 | 页面/组件 | 变更类型 | 说明 |
|------|----------|---------|------|
| `/interview` | `InterviewPage` | 修改 | 透传 knowledgeBaseIds 到创建请求 |
| — | `UnifiedInterviewModal` | 修改 | 新增知识库多选区域（高级选项内） |
| `/interview/:sessionId` | `InterviewDetailPanel` | 修改 | 展示关联知识库列表，支持点击跳转 |

#### `UnifiedInterviewModal` 变更

**新增知识库选择区域**（位于"高级选项"可折叠区域内）：

1. **数据加载**：弹窗打开时调用知识库列表 API，筛选 `vectorizeStatus === 'COMPLETED'` 的知识库
2. **搜索框**：知识库列表顶部增加搜索输入框，支持按名称过滤
3. **多选列表**：Checkbox 列表，支持选择一个或多个知识库
4. **状态同步**：选中项写入 `UnifiedInterviewConfig.knowledgeBaseIds`

**`UnifiedInterviewConfig` 接口新增**：

```typescript
knowledgeBaseIds?: number[];  // 可选
```

#### `InterviewPage` 变更

- 调用创建面试 API 时传入 `config.knowledgeBaseIds`
- 出题返回结果中检查 `knowledgeBaseDegraded` 标记，若为 true 展示降级提示 Toast

#### `InterviewDetailPanel` 变更

- 新增"关联知识库"区域，展示知识库名称列表
- 每个知识库名称可点击，跳转到 `/knowledge-base/:id`
- 知识库已删除时标注"已删除"且不可点击

#### API 调用层

| 调用 | 方法 | 端点 | 变更 |
|------|------|------|------|
| 获取可选知识库列表 | GET | `/api/knowledge-bases?vectorizeStatus=COMPLETED` | 复用已有 |
| 创建文字面试 | POST | `/api/interview/sessions` | 入参新增 `knowledgeBaseIds` |
| 创建语音面试 | POST | `/api/voice-interview/sessions` | 入参新增 `knowledgeBaseIds` |
| 获取面试详情 | GET | `/api/interview/sessions/{id}` | 出参新增 `knowledgeBaseIds`、关联知识库详情 |

---

### 数据流图

```mermaid
sequenceDiagram
    participant FE as 前端
    participant IC as InterviewController
    participant ISS as InterviewSessionService
    participant IQS as InterviewQuestionService
    participant KBVS as KnowledgeBaseVectorService
    participant LLM as LLM 服务
    participant DB as PostgreSQL

    FE->>IC: POST /api/interview/sessions {..., knowledgeBaseIds: [1,2]}
    IC->>ISS: createSession(request)
    ISS->>IQS: generateQuestionsBySkill(..., knowledgeBaseIds)

    alt 有知识库
        IQS->>KBVS: similaritySearch(query, [1,2], topK=5, minScore=0.5)
        alt 检索成功且有结果
            KBVS-->>IQS: [Document...]
            IQS->>IQS: 拼接 knowledgeContext
        else 超时/异常/结果为空
            IQS->>IQS: knowledgeContext = null, 标记 degraded=true
        end
    else 无知识库
        IQS->>IQS: knowledgeContext = null, degraded=false
    end

    IQS->>LLM: ChatClient.call(prompt + knowledgeContext)
    LLM-->>IQS: 题目列表
    IQS-->>ISS: List<InterviewQuestionDTO> + degraded标记
    ISS->>DB: saveSession(sessionId, ..., knowledgeBaseIds)
    ISS->>DB: INSERT interview_session_knowledge_bases
    ISS-->>IC: InterviewSessionDTO
    IC-->>FE: {..., knowledgeBaseDegraded: true/false}
```

### 评估阶段数据流

```mermaid
sequenceDiagram
    participant EVAL as EvaluateStreamConsumer
    participant UES as UnifiedEvaluationService
    participant KBVS as KnowledgeBaseVectorService
    participant LLM as LLM 服务

    EVAL->>UES: evaluate(chatClient, sessionId, qaRecords, resumeText, knowledgeBaseIds)

    alt 有知识库
        UES->>KBVS: similaritySearch(query, knowledgeBaseIds, topK=5, minScore=0.5)
        alt 检索成功
            KBVS-->>UES: [Document...]
            UES->>UES: 拼接 referenceContext
        else 检索失败/超时
            UES->>UES: referenceContext 仅含简历内容，静默降级
        end
    else 无知识库
        UES->>UES: referenceContext 仅含简历内容
    end

    UES->>LLM: evaluateBatch(systemPrompt, userPrompt + referenceContext)
    LLM-->>UES: 评估报告
    UES-->>EVAL: EvaluationReport
```

---

### 异常处理与兜底策略

| 场景 | 后端处理 | 前端表现 | 兜底 |
|------|---------|---------|------|
| 知识库检索超时（>5s） | `CompletableFuture.orTimeout(5s)`，降级日志 | 出题：展示"知识库检索超时，已切换为通用出题模式" | 纯 LLM 出题 |
| 检索结果相似度 < 0.5 | `minScore=0.5` 过滤，结果为空时降级 | 出题：展示"知识库中未找到足够相关内容" | 纯 LLM 出题 |
| 检索结果为空 | 降级日志 | 出题：展示降级提示 | 纯 LLM 出题 |
| 所选知识库全部未向量化 | 查询时过滤，结果为空降级 | 出题：展示"所选知识库尚不可用" | 纯 LLM 出题 |
| 部分知识库向量化完成 | 仅对已完成的知识库检索 | 正常出题（无降级提示） | 正常流程 |
| 评估阶段检索超时 | 静默降级，不抛异常 | 无提示，评估报告正常生成 | 纯 LLM 评估 |
| LLM 服务不可用 | 抛出 `BusinessException` | 展示"AI 服务暂时不可用" | 无（阻塞） |
| 知识库已删除 | 关联表记录保留，详情页标注"已删除" | 展示"已删除"标签，不可点击 | 展示历史记录 |

---

### 数据库表 DDL 草案

| 表名 | 用途 | 关键字段 | 索引/约束 | 新建/修改 | 证据/出处 |
|------|------|---------|----------|----------|----------|
| `interview_sessions` | 面试会话 | 新增 `knowledge_base_ids TEXT`（JSON 冗余列） | — | 修改 | InterviewSessionEntity |
| `interview_session_knowledge_bases` | 面试-知识库关联 | `id BIGSERIAL PK`, `session_id VARCHAR(36) NOT NULL`, `knowledge_base_id BIGINT NOT NULL`, `created_at TIMESTAMP NOT NULL DEFAULT NOW()` | `UK(session_id, knowledge_base_id)`, `IDX(session_id)`, `IDX(knowledge_base_id)` | 新建 | 本设计 D2 |

**DDL 草案**（apply 阶段按此生成正式脚本）：

```sql
-- interview_sessions 修改
ALTER TABLE interview_sessions ADD COLUMN knowledge_base_ids TEXT;

-- interview_session_knowledge_bases 新建
CREATE TABLE interview_session_knowledge_bases (
    id BIGSERIAL PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL,
    knowledge_base_id BIGINT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uk_session_kb UNIQUE (session_id, knowledge_base_id)
);
CREATE INDEX idx_iskb_session_id ON interview_session_knowledge_bases(session_id);
CREATE INDEX idx_iskb_knowledge_base_id ON interview_session_knowledge_bases(knowledge_base_id);
```

- 表/字段命名约定：snake_case，遵循项目已有规范
- 字符集：UTF-8（PostgreSQL 默认）
- 分区/分表策略：不涉及
- 初始化数据：不涉及

---

### Risks / Trade-offs

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| **R1**：知识库检索增加出题延迟 | 用户体验下降 | 超时 5s 兜底；检索耗时目标 < 3s；使用 `CompletableFuture.orTimeout()` 精确控制 |
| **R2**：知识库向量化质量参差不齐 | 检索命中率低，频繁降级 | 相似度阈值 0.5 兜底；降级后用户仍可获得通用出题体验 |
| **R3**：`knowledgeBaseIds` 冗余字段与关联表数据不一致 | 出题/评估使用过期关联数据 | 关联表为主数据源；冗余字段仅在保存时写入，读取时优先从关联表查询 |

---

### 可复用接口清单

| 接口/方法 | 归属类 | 用途 | 复用方式 |
|----------|--------|------|---------|
| `similaritySearch(query, kbIds, topK, minScore)` | `KnowledgeBaseVectorService` | 向量检索 | 直接调用 |
| `evaluate(chatClient, sessionId, qaRecords, resumeText, referenceContext)` | `UnifiedEvaluationService` | 评估报告生成 | 传入 knowledgeContext 作为 referenceContext |
| `saveSession(...)` | `InterviewPersistenceService` | 持久化会话 | 修改：新增 knowledgeBaseIds 参数 |
| `getSession(sessionId)` | `InterviewSessionService` | 获取会话详情 | 修改：出参新增知识库关联信息 |

---

### 已澄清项

| 问题 | 结论 | 来源 |
|------|------|------|
| D1 | 检索 Query = Skill 方向名称 + 难度描述 | proposal § 待确认项 |
| D2 | 最低相似度阈值 0.5 | proposal § 待确认项 |
| D3 | 检索超时 5s | proposal § 待确认项 |
| D4 | 知识库选择在"高级选项"可折叠区域 | proposal § 待确认项 |
| D5 | 评估阶段也启用 RAG 增强 | proposal § 待确认项 |
| D6 | 知识库多选区域顶部增加搜索框 | proposal § 待确认项 |
| D7 | 面试详情页展示关联知识库，可点击跳转 | proposal § 待确认项 |

---

### 待确认项

无待确认项。所有设计决策已通过 proposal 阶段确认。