# 开发任务 — 打通模拟面试与知识库（RAG 增强出题）

> 依据 `design.md` 生成；按 scope 动态裁剪，仅保留当前变更需要的 Phase。每个任务必须包含明确交付物、验收标准和 Trace/来源引用。

---

## Phase 1：数据库层

- [x] 1.1 `interview_sessions` 表新增 `knowledge_base_ids` 列
  - Trace: D-DB-001
  - Design 来源：design.md § 数据库表 DDL 草案
  - 操作：alter
  - 文件：`app/.../sql/`（DDL 脚本）
  - 编排：
    1. 生成 DDL：`ALTER TABLE interview_sessions ADD COLUMN knowledge_base_ids TEXT;`
    2. 将 DDL 写入 `app/src/main/resources/sql/` 目录下的迁移脚本文件
    3. 执行前征询用户同意
  - 验收：
    - DDL 可安全执行，无冲突
    - 列定义与 design 一致（TEXT, 可空）

- [x] 1.2 新建 `interview_session_knowledge_bases` 关联表
  - Trace: D-DB-002
  - Design 来源：design.md § D2, § 数据库表 DDL 草案
  - 操作：create
  - 文件：`app/.../sql/`（DDL 脚本）
  - 编排：
    1. 生成 DDL：
       ```sql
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
    2. 将 DDL 写入迁移脚本文件
    3. 执行前征询用户同意
  - 验收：
    - 表结构、索引、唯一约束与 design 完全一致
    - 外键关系隐含（session_id → interview_sessions, knowledge_base_id → knowledge_bases）

---

## Phase 2：实体层

- [x] 2.1 修改 `InterviewSessionEntity` 新增 `knowledgeBaseIds` 字段
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 实体层
  - 操作：modify
  - 文件：`app/.../interview/model/InterviewSessionEntity.java`
  - 编排：
    1. 新增字段：`@Column(columnDefinition = "TEXT") private String knowledgeBaseIds;`
    2. 添加 getter/setter
    3. 字段类型为 `String`，存储 JSON 数组格式如 `"[1,2,3]"`
  - 验收：
    - 字段定义正确，JSON 序列化/反序列化兼容
    - 不影响现有序列化行为

- [x] 2.2 新建 `InterviewSessionKnowledgeBaseEntity`
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 实体层
  - 操作：add
  - 文件：`app/.../interview/model/InterviewSessionKnowledgeBaseEntity.java`
  - 编排：
    1. 创建 Entity 类，使用 `@Entity` 和 `@Table(name = "interview_session_knowledge_bases")`
    2. 字段：`id` (Long, PK), `sessionId` (String), `knowledgeBaseId` (Long), `createdAt` (LocalDateTime)
    3. 添加 getter/setter
  - 验收：
    - 实体字段与 DDL 列一一对应
    - 可被 JPA Repository 正常持久化

- [x] 2.3 DTO 变更：`CreateInterviewRequest` 新增 `knowledgeBaseIds`
  - Trace: D-BE-001
  - Design 来源：design.md § 详细设计 — DTO 变更
  - 操作：modify
  - 文件：`app/.../interview/dto/CreateInterviewRequest.java`
  - 编排：
    1. 新增字段：`private List<Long> knowledgeBaseIds;`
    2. 添加 getter/setter
  - 验收：
    - 字段可选，默认 null
    - JSON 反序列化兼容

- [x] 2.4 DTO 变更：`CreateSessionRequest`（语音）新增 `knowledgeBaseIds`
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — DTO 变更
  - 操作：modify
  - 文件：`app/.../voiceinterview/dto/CreateSessionRequest.java`
  - 编排：
    1. 新增字段：`private List<Long> knowledgeBaseIds;`
    2. 添加 getter/setter
  - 验收：
    - 字段可选，默认 null
    - JSON 反序列化兼容

- [x] 2.5 DTO 变更：`InterviewSessionDTO` 新增 `knowledgeBaseIds` 和 `knowledgeBaseDegraded`
  - Trace: D-BE-001, D-BE-002
  - Design 来源：design.md § 详细设计 — DTO 变更
  - 操作：modify
  - 文件：`app/.../interview/dto/InterviewSessionDTO.java`
  - 编排：
    1. 新增字段：`private List<Long> knowledgeBaseIds;`
    2. 新增字段：`private boolean knowledgeBaseDegraded;`
    3. 添加 getter/setter
  - 验收：
    - 字段正确映射到 JSON 响应

- [x] 2.6 DTO 变更：`InterviewQuestionDTO` 新增 `knowledgeBaseDegraded`
  - Trace: D-BE-001
  - Design 来源：design.md § 详细设计 — DTO 变更
  - 操作：modify
  - 文件：`app/.../interview/dto/InterviewQuestionDTO.java`
  - 编排：
    1. 新增字段：`private boolean knowledgeBaseDegraded;`
    2. 添加 getter/setter
  - 验收：
    - 降级时正确设置为 true

---

## Phase 3：数据访问层

- [x] 3.1 新建 `InterviewSessionKnowledgeBaseRepository`
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 数据访问层
  - 操作：add
  - 文件：`app/.../interview/repository/InterviewSessionKnowledgeBaseRepository.java`
  - 编排：
    1. 创建 `@Repository` 接口，继承 `JpaRepository<InterviewSessionKnowledgeBaseEntity, Long>`
    2. 新增方法：`List<InterviewSessionKnowledgeBaseEntity> findBySessionId(String sessionId);`
    3. 新增方法：`void deleteBySessionId(String sessionId);`
  - 验收：
    - 查询方法正确生成 SQL
    - 可正常 CRUD

---

## Phase 4：业务服务层

- [x] 4.1 修改 `InterviewQuestionService` — 注入 `KnowledgeBaseVectorService` 并新增 RAG 检索逻辑
  - Trace: D-BE-001, D-BE-003
  - Design 来源：design.md § D1, § 详细设计 — 业务服务层
  - 操作：modify
  - 文件：`app/.../interview/service/InterviewQuestionService.java`
  - 编排：
    1. 注入 `KnowledgeBaseVectorService knowledgeBaseVectorService`
    2. 修改 `generateQuestionsBySkill()` 方法签名，新增 `List<Long> knowledgeBaseIds` 参数
    3. 在 `resolveSkill()` 和 `resolveDifficulty()` 之后、构建 Prompt variables 之前，新增 RAG 检索步骤：
       - 若 knowledgeBaseIds 非空：
         a. 构建检索 query = `skill.getName() + " " + difficultyDesc`
         b. 使用 `CompletableFuture` 包装 `knowledgeBaseVectorService.similaritySearch(query, knowledgeBaseIds, 5, 0.5)`，设置超时 5s
         c. 检索成功且结果非空：拼接为 `knowledgeContext` 字符串
         d. 超时/异常/结果为空：记录降级日志，`knowledgeContext = null`
       - 若 knowledgeBaseIds 为空：`knowledgeContext = null`
    4. 将 `knowledgeContext` 注入 Prompt variables 的 `knowledgeContext` 占位符
    5. 修改所有调用方，同步传递 knowledgeBaseIds 参数
    6. 返回结果中标记 `knowledgeBaseDegraded`（知识库检索降级时 = true）
  - 验收：
    - 检索结果正确注入 Prompt
    - 检索超时 5s 后降级，不阻塞出题流程
    - 无知识库时完全不影响现有逻辑
    - 降级标记正确返回

- [x] 4.2 修改 `InterviewSessionService.createSession()` — 透传 knowledgeBaseIds
  - Trace: D-BE-001, D-BE-002
  - Design 来源：design.md § 详细设计 — 业务服务层
  - 操作：modify
  - 文件：`app/.../interview/service/InterviewSessionService.java`
  - 编排：
    1. 从 `CreateInterviewRequest` 获取 `knowledgeBaseIds`
    2. 调用 `questionService.generateQuestionsBySkill()` 时传入 `knowledgeBaseIds`
    3. 调用 `persistenceService.saveSession()` 时传入 `knowledgeBaseIds`
    4. 在 `CachedSession`（Redis）中增加 `knowledgeBaseIds` 字段
  - 验收：
    - knowledgeBaseIds 正确透传到出题服务和持久化服务
    - Redis 缓存中包含知识库关联信息

- [x] 4.3 修改 `InterviewPersistenceService.saveSession()` — 同步写入关联表
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 业务服务层
  - 操作：modify
  - 文件：`app/.../interview/service/InterviewPersistenceService.java`
  - 编排：
    1. 新增参数 `List<Long> knowledgeBaseIds`
    2. 保存 Session 后，若 knowledgeBaseIds 非空，批量构建 `InterviewSessionKnowledgeBaseEntity` 列表
    3. 调用 `interviewSessionKnowledgeBaseRepository.saveAll()` 写入关联表
    4. 将 knowledgeBaseIds JSON 序列化后写入 `InterviewSessionEntity.knowledgeBaseIds` 冗余字段
    5. 事务内执行（Session 保存 + 关联表写入在同一事务中）
  - 验收：
    - 关联记录在事务内写入
    - 冗余字段与关联表数据一致
    - knowledgeBaseIds 为空时不写入关联表

- [x] 4.4 修改 `VoiceInterviewService.createSession()` — 透传 knowledgeBaseIds
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 业务服务层
  - 操作：modify
  - 文件：`app/.../voiceinterview/service/VoiceInterviewService.java`
  - 编排：
    1. 从 `CreateSessionRequest` 获取 `knowledgeBaseIds`
    2. 透传到出题流程（若语音面试也走 `InterviewQuestionService`，则透传；否则同步修改语音出题逻辑）
    3. 保存 `VoiceInterviewSessionEntity` 时记录 knowledgeBaseIds
  - 验收：
    - 语音面试创建时正确透传知识库关联
    - 语音面试出题自动受益于 RAG 增强

- [x] 4.5 修改 `UnifiedEvaluationService.evaluate()` — 评估阶段 RAG 增强
  - Trace: D-BE-004
  - Design 来源：design.md § 详细设计 — 业务服务层, § 评估阶段数据流
  - 操作：modify
  - 文件：`app/.../common/evaluation/UnifiedEvaluationService.java`
  - 编排：
    1. 方法签名新增 `List<Long> knowledgeBaseIds` 参数（可选）
    2. 若 knowledgeBaseIds 非空，执行知识库检索（同出题检索逻辑，复用 query 构建 + 超时 + 降级）
    3. 将检索结果拼入 `referenceContext` 参数（当前参数用于简历参考基线，知识库内容作为补充上下文拼接）
    4. 评估阶段降级为纯 LLM 模式，不向前端返回降级提示
    5. 修改调用方 `EvaluateStreamConsumer` 和 `VoiceEvaluateStreamConsumer` 传递 knowledgeBaseIds
  - 验收：
    - 评估阶段正确使用知识库内容增强参考答案
    - 检索失败时静默降级，不影响评估报告生成
    - 无知识库时完全不影响现有评估逻辑

- [x] 4.6 配置项：RAG 检索参数常量化
  - Trace: D-BE-001, D-BE-003
  - Design 来源：contracts.md § 5. 配置契约
  - 操作：config
  - 文件：`app/.../interview/config/`（或 `application.yml`）
  - 编排：
    1. 将 RAG 检索超时（5s）、相似度阈值（0.5）、topK（5）定义为配置常量
    2. 可在 `application.yml` 中覆盖
  - 验收：
    - 配置项可按需调整
    - 默认值与 design 一致

---

## Phase 5：对外接口层（Controller / DTO）

- [x] 5.1 修改 `InterviewController` — 透传 knowledgeBaseIds
  - Trace: D-BE-001
  - Design 来源：design.md § 详细设计 — 接口层
  - 操作：modify
  - 文件：`app/.../interview/InterviewController.java`
  - 编排：
    1. 创建面试接口从 `CreateInterviewRequest` 获取 `knowledgeBaseIds`
    2. 透传到 `interviewSessionService.createSession()`
  - 验收：
    - 创建面试接口正确接收和透传 knowledgeBaseIds

- [x] 5.2 修改 `VoiceInterviewController` — 透传 knowledgeBaseIds
  - Trace: D-BE-002
  - Design 来源：design.md § 详细设计 — 接口层
  - 操作：modify
  - 文件：`app/.../voiceinterview/controller/VoiceInterviewController.java`
  - 编排：
    1. 创建语音面试接口从 `CreateSessionRequest` 获取 `knowledgeBaseIds`
    2. 透传到 `voiceInterviewService.createSession()`
  - 验收：
    - 创建语音面试接口正确接收和透传 knowledgeBaseIds

---

## Phase 9+：前端

- [x] 9.1 修改 `UnifiedInterviewModal` — 新增知识库多选区域
  - Trace: D-FE-001
  - Design 来源：design.md § 前端设计 — UnifiedInterviewModal
  - 操作：modify
  - 文件：`frontend/src/components/UnifiedInterviewModal.tsx`
  - 编排：
    1. `UnifiedInterviewConfig` 接口新增 `knowledgeBaseIds?: number[]`
    2. 弹窗打开时调用 `GET /api/knowledge-bases?vectorizeStatus=COMPLETED` 获取可选知识库列表
    3. 在"高级选项"可折叠区域内新增知识库多选区域：
       - 搜索输入框：支持按名称过滤知识库
       - Checkbox 列表：选择一个或多个知识库
       - 选中项同步到 `UnifiedInterviewConfig.knowledgeBaseIds`
  - 验收：
    - 知识库列表正确加载，仅显示已向量化完成的知识库
    - 搜索过滤正常
    - 选中项在创建面试时正确传递

- [x] 9.2 修改 `InterviewPage` — 透传 knowledgeBaseIds 并处理降级提示
  - Trace: D-FE-003
  - Design 来源：design.md § 前端设计 — InterviewPage
  - 操作：modify
  - 文件：`frontend/src/pages/InterviewPage.tsx`
  - 编排：
    1. 调用创建面试 API 时传入 `config.knowledgeBaseIds`
    2. 出题返回结果中检查 `knowledgeBaseDegraded` 标记
    3. 若为 true 展示降级提示 Toast
  - 验收：
    - knowledgeBaseIds 正确传递到 API 请求
    - 降级时 Toast 提示正确展示

- [x] 9.3 修改 `InterviewDetailPanel` — 展示关联知识库
  - Trace: D-FE-002
  - Design 来源：design.md § 前端设计 — InterviewDetailPanel
  - 操作：modify
  - 文件：`frontend/src/components/InterviewDetailPanel.tsx`
  - 编排：
    1. 新增"关联知识库"展示区域
    2. 从面试详情接口获取关联知识库列表
    3. 展示知识库名称列表
    4. 每个知识库名称可点击跳转到 `/knowledge-base/:id`
    5. 知识库已删除时标注"已删除"且不可点击
  - 验收：
    - 关联知识库正确展示
    - 点击跳转正常
    - 已删除知识库正确标注

- [x] 9.4 语音面试入口 — 透传 knowledgeBaseIds
  - Trace: D-FE-003
  - Design 来源：design.md § 前端设计 — API 调用层
  - 操作：modify
  - 文件：`frontend/src/...`（语音面试入口页面/组件）
  - 编排：
    1. 调用创建语音面试 API 时传入 `knowledgeBaseIds`
  - 验收：
    - 语音面试创建请求正确携带 knowledgeBaseIds

---

## Phase T-A：测试

- [x] T-A.1 单元测试：`InterviewQuestionService` RAG 检索逻辑
  - Trace: D-BE-001
  - Design 来源：contracts.md § 2. 接口契约
  - 操作：test
  - 文件：`app/src/test/java/.../interview/service/InterviewQuestionServiceTest.java`
  - 编排：
    1. Mock `KnowledgeBaseVectorService.similaritySearch()`
    2. 测试场景：
       - 检索成功且结果非空 → knowledgeContext 正确注入 Prompt
       - 检索超时 → 降级，knowledgeContext = null，degraded = true
       - 检索结果为空 → 降级，degraded = true
       - knowledgeBaseIds 为空 → 不检索，degraded = false
  - 验收：
    - 所有测试场景通过
    - 降级标记正确

- [x] T-A.2 单元测试：`InterviewPersistenceService` 关联表写入
  - Trace: D-BE-002
  - Design 来源：contracts.md § 2. 接口契约, § 3. 数据契约
  - 操作：test
  - 文件：`app/src/test/java/.../interview/service/InterviewPersistenceServiceTest.java`
  - 编排：
    1. Mock `InterviewSessionKnowledgeBaseRepository`
    2. 测试场景：knowledgeBaseIds 非空时正确写入关联表
    3. 测试场景：knowledgeBaseIds 为空时不写入关联表
  - 验收：
    - 关联表写入逻辑正确
    - 事务边界正确

- [x] T-A.3 单元测试：`UnifiedEvaluationService` 评估 RAG 增强
  - Trace: D-BE-004
  - Design 来源：contracts.md § 2. 接口契约
  - 操作：test
  - 文件：`app/src/test/java/.../common/evaluation/UnifiedEvaluationServiceTest.java`
  - 编排：
    1. Mock `KnowledgeBaseVectorService.similaritySearch()`
    2. 测试场景：知识库检索结果正确拼入 referenceContext
    3. 测试场景：检索失败时静默降级，不抛异常
  - 验收：
    - 评估阶段 RAG 增强逻辑正确
    - 降级行为符合预期

- [x] T-A.4 人工验证清单
  - Trace: 全量
  - Design 来源：contracts.md § 6. 前端契约
  - 操作：verify
  - 文件：`openspec/changes/rag-enhanced-interview/`
  - 编排：
    1. 验证知识库选择 → 创建面试 → 出题包含知识库内容
    2. 验证知识库检索超时 → 降级提示展示
    3. 验证无知识库时 → 完全不影响现有流程
    4. 验证评估报告 → 包含知识库增强内容
    5. 验证面试详情页 → 关联知识库正确展示
    6. 验证语音面试 → 同样受益于 RAG 增强
  - 验收：
    - 所有人工验证场景通过

---

## 任务依赖关系

```
Phase 1 (DDL) → Phase 2 (Entity/DTO) → Phase 3 (Repository) → Phase 4 (Service) → Phase 5 (Controller)
                                                                ↓
                                                           Phase 9+ (Frontend)
                                                                ↓
                                                           Phase T-A (Test)
```

**说明**：
- Phase 1 必须先于 Phase 2-3 执行（DDL 是实体和数据访问层的前提）
- Phase 2 (Entity/DTO) 必须先于 Phase 3-4-5（实体和数据访问层是服务层和接口层的前提）
- Phase 4 (Service) 必须先于 Phase 5 (Controller)（服务层是接口层的前提）
- Phase 9+ (Frontend) 可与 Phase 4-5 并行（前后端通过 API 契约解耦）
- Phase T-A (Test) 依赖对应实现完成后执行