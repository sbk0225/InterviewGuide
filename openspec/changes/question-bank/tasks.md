# 实现任务：面试问题收藏与题库管理

> 基于 design.md 分解生成。每个任务通过 `Trace:` 引用 Design Trace Matrix 编号。
> 实施仓库：`app`（后端），`frontend`（前端）

---

## Phase 1：数据库层

> 涉及 `app` 仓库。新增 `question_bank` 和 `question_bank_tags` 两张表，执行 DDL 前须征得用户同意。

### 1.1 编写 `question_bank` 表 DDL 脚本

| 字段 | 值 |
|------|----|
| 操作类型 | DDL |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/sql/V1__create_question_bank.sql` |
| 业务逻辑 | 按 design.md §10.1 DDL 草案创建 `question_bank` 表，包含 `id`(BIGSERIAL PK)、`user_id`(BIGINT NOT NULL)、`session_id`(VARCHAR(16) NOT NULL FK)、`question_index`(INT NOT NULL)、`question`(TEXT NOT NULL)、`question_md5`(VARCHAR(32) NOT NULL)、`question_type`(VARCHAR(32) DEFAULT 'GENERAL')、`category`(VARCHAR(64))、`score`(INT)、`feedback`(TEXT)、`tags`(TEXT[] DEFAULT '{}')、`note`(TEXT)、`created_at`(TIMESTAMP DEFAULT CURRENT_TIMESTAMP)、`updated_at`(TIMESTAMP DEFAULT CURRENT_TIMESTAMP) 字段 |
| 约束 | 唯一约束 `(user_id, session_id, question_md5)`；外键 `(session_id) → interview_session(session_id) ON DELETE CASCADE` |
| 索引 | `idx_question_bank_user_id`(user_id)、`idx_question_bank_category`(category)、`idx_question_bank_tags`(tags GIN)、`idx_question_bank_score`(score) |
| 执行门禁 | 执行前须征得用户同意，仅允许输出执行计划与命令预览 |
| 验收标准 | `question_bank` 表创建成功，含所有字段、约束和索引；`\d question_bank` 确认结构正确 |

**Trace:** D-DB-01

### 1.2 编写 `question_bank_tags` 表 DDL 脚本

| 字段 | 值 |
|------|----|
| 操作类型 | DDL |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/sql/V2__create_question_bank_tags.sql` |
| 业务逻辑 | 按 design.md §10.2 DDL 草案创建 `question_bank_tags` 表，包含 `id`(BIGSERIAL PK)、`user_id`(BIGINT NOT NULL)、`name`(VARCHAR(64) NOT NULL)、`is_preset`(BOOLEAN DEFAULT FALSE)、`created_at`(TIMESTAMP DEFAULT CURRENT_TIMESTAMP) 字段 |
| 约束 | 唯一约束 `(user_id, name)` |
| 索引 | `idx_question_bank_tags_user_id`(user_id) |
| 执行门禁 | 执行前须征得用户同意 |
| 验收标准 | `question_bank_tags` 表创建成功，含所有字段、约束和索引 |

**Trace:** D-DB-02

### 1.3 编写预设标签种子数据 DML 脚本

| 字段 | 值 |
|------|----|
| 操作类型 | DML |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/sql/V3__seed_preset_tags.sql` |
| 业务逻辑 | 按 design.md §10.3 插入预设标签：待复习、已掌握、重点、易错，`user_id=0`，`is_preset=true`，使用 `ON CONFLICT DO NOTHING` 保证幂等 |
| 执行门禁 | 执行前须征得用户同意 |
| 验收标准 | 4 条预设标签记录插入 `question_bank_tags` 表，重复执行不报错 |

**Trace:** D-DB-03

---

## Phase 2：实体层

> 涉及 `app` 仓库。新增实体类映射两张新表。

### 2.1 新增 `QuestionBankEntity` 实体类

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/entity/QuestionBankEntity.java` |
| 业务逻辑 | JPA 实体，映射 `question_bank` 表。字段：`id`(Long, PK, 自增)、`userId`(Long, @Column(name="user_id"))、`sessionId`(String)、`questionIndex`(int)、`question`(String, @Lob)、`questionMd5`(String, @Column(name="question_md5"))、`questionType`(String, @Column(name="question_type"))、`category`(String)、`score`(Integer)、`feedback`(String, @Lob)、`tags`(List\<String\>, @Column(columnDefinition="TEXT[]"))、`note`(String, @Lob)、`createdAt`(LocalDateTime)、`updatedAt`(LocalDateTime) |
| 验收标准 | 实体类编译通过，字段映射正确，JPA 元模型生成无误 |

**Trace:** D-ENTITY-01

### 2.2 新增 `QuestionBankTagEntity` 实体类

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/entity/QuestionBankTagEntity.java` |
| 业务逻辑 | JPA 实体，映射 `question_bank_tags` 表。字段：`id`(Long, PK, 自增)、`userId`(Long)、`name`(String)、`isPreset`(Boolean, @Column(name="is_preset"))、`createdAt`(LocalDateTime) |
| 验收标准 | 实体类编译通过，字段映射正确 |

**Trace:** D-ENTITY-02

---

## Phase 3：数据访问层

> 涉及 `app` 仓库。新增 Repository 接口，复用 Spring Data JPA 标准方法。

### 3.1 新增 `QuestionBankRepository` 接口

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/repository/QuestionBankRepository.java` |
| 业务逻辑 | 继承 `JpaRepository<QuestionBankEntity, Long>`。新增以下自定义查询方法：<br>1. `findByUserIdAndSessionIdAndQuestionMd5(userId, sessionId, questionMd5)`：用于幂等判断<br>2. `findByUserId(userId, Pageable)`：分页查询用户收藏<br>3. `findByUserIdAndCategory(userId, category, Pageable)`：按分类筛选<br>4. `findByUserIdAndScoreBetween(userId, min, max, Pageable)`：按评分区间筛选<br>5. `findByUserIdAndTagsContaining(userId, tag, Pageable)`：按标签筛选（使用 `@Query` + `ANY(tags)`）<br>6. `deleteBySessionId(sessionId)`：级联删除<br>7. `findByUserIdAndSessionIdAndQuestionIndex(userId, sessionId, questionIndex)`：查询某题是否已收藏 |
| 验收标准 | Repository 接口编译通过，基础 CRUD 方法可用，自定义查询方法 JPQL 正确 |

**Trace:** D-DAO-01

### 3.2 新增 `QuestionBankTagRepository` 接口

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/repository/QuestionBankTagRepository.java` |
| 业务逻辑 | 继承 `JpaRepository<QuestionBankTagEntity, Long>`。新增自定义查询方法：<br>1. `findByUserIdOrderByName(userId)`：获取用户标签列表<br>2. `findByUserIdAndName(userId, name)`：按名称查找标签（用于校验重复）<br>3. `findByIsPresetTrue()`：获取所有预设标签 |
| 验收标准 | Repository 接口编译通过，自定义查询方法 JPQL 正确 |

**Trace:** D-DAO-02

---

## Phase 4：业务服务层

> 涉及 `app` 仓库。新增 3 个 Service 类，修改 2 个现有 Service 类。

### 4.1 新增 `QuestionBankService` — 收藏管理

#### 4.1.1 `collectQuestion(userId, sessionId, questionIndex, tags, note)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankDTO collectQuestion(Long userId, String sessionId, int questionIndex, List<String> tags, String note)` |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankService.java` |
| 业务逻辑 | 1. 校验 session 存在性 → 复用已有接口：`interviewSessionService.getSession(sessionId)`<br>2. 获取题目详情 → 复用已有接口：`persistenceService.findBySessionId(sessionId)` + `questionIndex` 定位<br>3. 计算 `question_md5` = MD5(question 原文)<br>4. 校验 `tags` 数量 ≤ 10，`note` 长度 ≤ 10000<br>5. 调用 `QuestionBankRepository.save()` — 利用 `ON CONFLICT (user_id, session_id, question_md5) DO UPDATE` 实现幂等<br>6. 返回 `QuestionBankDTO` |
| 事务控制 | 写入需控制事务（@Transactional） |
| 验收标准 | 收藏成功返回 DTO；重复收藏更新 tags/note/updated_at 不报错；session 不存在返回 404 |

**Trace:** D-BSV-01

#### 4.1.2 `uncollectQuestion(userId, questionBankId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void uncollectQuestion(Long userId, Long questionBankId)` |
| 涉及文件 | 同 4.1.1 |
| 业务逻辑 | 1. 校验记录归属：`questionBankRepository.findById(questionBankId)` + check `userId`<br>2. 调用 `repository.delete()` 删除 |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 取消收藏成功，记录从表删除；ID 不存在返回 404 |

**Trace:** D-BSV-02

#### 4.1.3 `listQuestions(userId, page, size, category, tags, scoreMin, scoreMax)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public Page<QuestionBankDTO> listQuestions(Long userId, int page, int size, String category, List<String> tags, Integer scoreMin, Integer scoreMax)` |
| 涉及文件 | 同 4.1.1 |
| 业务逻辑 | 1. 默认 `size=20` 从配置读取<br>2. 按筛选条件动态构建 Specification 查询（JPA Criteria）：<br>   - `category` 不为空时按分类筛选<br>   - `tags` 不为空时按标签筛选（`ANY(tags)`）<br>   - `scoreMin`/`scoreMax` 不为空时按评分区间筛选<br>3. 调用 `repository.findAll(spec, pageable)`<br>4. 返回 `Page<QuestionBankDTO>`（不包含 `note` 字段） |
| 事务控制 | 查询无事务 |
| 验收标准 | 分页查询正常；各筛选条件组合生效；笔记内容不返回 |

**Trace:** D-BSV-03

#### 4.1.4 `getQuestionDetail(userId, questionBankId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankDTO getQuestionDetail(Long userId, Long questionBankId)` |
| 涉及文件 | 同 4.1.1 |
| 业务逻辑 | 1. 查询 `repository.findById(questionBankId)`<br>2. 校验归属 `userId`<br>3. 返回完整 DTO（含 `note` 字段） |
| 事务控制 | 查询无事务 |
| 验收标准 | 返回完整题目详情含笔记；ID 不存在返回 404 |

**Trace:** D-BSV-04

#### 4.1.5 `getQuestionBySession(userId, sessionId, questionIndex)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankDTO getQuestionBySession(Long userId, String sessionId, int questionIndex)` |
| 涉及文件 | 同 4.1.1 |
| 业务逻辑 | 按 `userId + sessionId + questionIndex` 查询 `repository.findByUserIdAndSessionIdAndQuestionIndex()`，未找到返回 `null` |
| 事务控制 | 查询无事务 |
| 验收标准 | 已收藏返回 DTO；未收藏返回 null |

**Trace:** D-BSV-05

#### 4.1.6 `deleteBySessionId(sessionId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void deleteBySessionId(String sessionId)` |
| 涉及文件 | 同 4.1.1 |
| 业务逻辑 | 调用 `repository.deleteBySessionId(sessionId)`，DB 级联删除已由外键 `ON DELETE CASCADE` 保证，此方法作为审计/清理备用 |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 方法编译通过，调用时删除对应 session 的所有收藏记录 |

**Trace:** D-BSV-06

### 4.2 新增 `QuestionBankTagService` — 标签管理

#### 4.2.1 `listTags(userId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public List<QuestionBankTagDTO> listTags(Long userId)` |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankTagService.java` |
| 业务逻辑 | 查询 `WHERE user_id = :userId OR is_preset = true ORDER BY name`，返回标签列表，`questionCount` 通过 `SELECT COUNT(*) FROM question_bank WHERE :tagName = ANY(tags)` 计算 |
| 事务控制 | 查询无事务 |
| 验收标准 | 返回用户自定义标签 + 预设标签的合并列表，标签含关联题目计数 |

**Trace:** D-BSV-07

#### 4.2.2 `createTag(userId, tagName)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankTagDTO createTag(Long userId, String tagName)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 校验 `tagName` 长度 ≤ 64 且非空<br>2. 校验 `tagName` 是否已存在（`findByUserIdAndName(userId, tagName)`）<br>3. 保存并返回 DTO |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 标签创建成功；重复名称返回 400 |

**Trace:** D-BSV-08

#### 4.2.3 `renameTag(userId, tagId, newName)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankTagDTO renameTag(Long userId, Long tagId, String newName)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 查询标签（`findById` + 校验归属 `userId`，预设标签不可重命名）<br>2. 更新 `question_bank_tags` 表 name<br>3. 同步更新 `question_bank` 表：`UPDATE question_bank SET tags = array_replace(tags, '旧名', '新名') WHERE userId = :userId AND '旧名' = ANY(tags)` |
| 事务控制 | 写入需控制事务（两步操作在同一事务中） |
| 验收标准 | 标签名更新成功；所有带该标签的收藏题目 tags 数组同步更新 |

**Trace:** D-BSV-09

#### 4.2.4 `mergeTags(userId, sourceTagId, targetTagId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void mergeTags(Long userId, Long sourceTagId, Long targetTagId)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 查询两个标签（校验归属 `userId`）<br>2. 获取源标签名和目标标签名<br>3. 更新 `question_bank`：`UPDATE question_bank SET tags = array_replace(tags, '源标签名', '目标标签名') WHERE userId = :userId AND '源标签名' = ANY(tags)`<br>4. 删除 `question_bank_tags` 的源标签记录 |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 源标签合并到目标标签；源标签删除；所有带源标签的题目 tags 数组更新为目标标签 |

**Trace:** D-BSV-10

#### 4.2.5 `deleteTag(userId, tagId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void deleteTag(Long userId, Long tagId)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 查询标签（校验归属 `userId`，预设标签不可删除）<br>2. 获取标签名<br>3. 更新 `question_bank`：`UPDATE question_bank SET tags = array_remove(tags, '标签名') WHERE userId = :userId AND '标签名' = ANY(tags)`<br>4. 删除 `question_bank_tags` 记录 |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 标签删除；所有带该标签的题目 tags 数组移除该值 |

**Trace:** D-BSV-11

#### 4.2.6 `addTagToQuestion(userId, questionBankId, tagName)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void addTagToQuestion(Long userId, Long questionBankId, String tagName)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 查询题目记录（校验归属 `userId`）<br>2. 校验当前 tags 数量 < 10<br>3. 校验 `tagName` 在 `question_bank_tags` 中存在（用户标签或预设标签）<br>4. 执行 `UPDATE question_bank SET tags = array_append(tags, 'tagName') WHERE id = :questionBankId AND NOT ('tagName' = ANY(tags))` |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 标签添加到题目；重复添加不报错（幂等）；超 10 个返回 400 |

**Trace:** D-BSV-12

#### 4.2.7 `removeTagFromQuestion(userId, questionBankId, tagName)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void removeTagFromQuestion(Long userId, Long questionBankId, String tagName)` |
| 涉及文件 | 同 4.2.1 |
| 业务逻辑 | 1. 查询题目记录（校验归属 `userId`）<br>2. 执行 `UPDATE question_bank SET tags = array_remove(tags, 'tagName') WHERE id = :questionBankId` |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 标签从题目移除；标签不存在时幂等不报错 |

**Trace:** D-BSV-13

### 4.3 新增 `QuestionBankNoteService` — 笔记管理

#### 4.3.1 `updateNote(userId, questionBankId, note)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public QuestionBankDTO updateNote(Long userId, Long questionBankId, String note)` |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankNoteService.java` |
| 业务逻辑 | 1. 查询题目记录（校验归属 `userId`）<br>2. 校验 `note` 长度 ≤ 10000<br>3. 更新 `note` 字段 |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 笔记更新成功；超长返回 400 |

**Trace:** D-BSV-14

#### 4.3.2 `deleteNote(userId, questionBankId)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public void deleteNote(Long userId, Long questionBankId)` |
| 涉及文件 | 同 4.3.1 |
| 业务逻辑 | 1. 查询题目记录（校验归属 `userId`）<br>2. 置 `note` 为 NULL |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 笔记置为 NULL，记录保留 |

**Trace:** D-BSV-15

### 4.4 修改 `InterviewQuestionService` — 新增出题方法

#### 4.4.1 新增 `generateQuestionsFromBank(userId, skillId, difficulty, count, categoryFilter, tagFilter)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public List<InterviewQuestionDTO> generateQuestionsFromBank(Long userId, String skillId, String difficulty, int count, String categoryFilter, List<String> tagFilter)` |
| 涉及文件 | `app/src/main/java/interview/guide/modules/interview/service/InterviewQuestionService.java` |
| 业务逻辑 | 1. 按 `userId` + `categoryFilter`(可选) + `tagFilter`(可选) 查询 `question_bank` 表<br>2. 按 `created_at DESC`（收藏时间倒序，近期优先）排序<br>3. 取前 `count` 条<br>4. 转换为 `List<InterviewQuestionDTO>` 返回<br>5. 若查询结果为空或不足 `count` 条，**降级为纯 LLM 出题模式**（调用 `generateQuestionsBySkill()`） |
| 事务控制 | 查询无事务 |
| 验收标准 | 从题库成功抽取题目并返回；题库不足时降级为纯 LLM 出题；降级时记录日志 |

**Trace:** D-BSV-16

#### 4.4.2 新增 `generateHybridQuestions(...)`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 方法签名 | `public List<InterviewQuestionDTO> generateHybridQuestions(Long userId, String llmProvider, String skillId, String difficulty, String resumeText, int questionCount, List<HistoricalQuestion> historicalQuestions, List<CategoryDTO> customCategories, String jdText, List<Long> knowledgeBaseIds, int hybridRatio)` |
| 涉及文件 | 同 4.4.1 |
| 业务逻辑 | 1. 计算题库题数 = `questionCount * hybridRatio / 100` 向下取整<br>2. 调用 `generateQuestionsFromBank()` 从题库抽取（含降级逻辑）<br>3. 计算 LLM 补齐数 = `questionCount - 实际抽取数`<br>4. 若 LLM 补齐数 > 0，调用 `generateQuestionsBySkill()` 生成 LLM 题目（调整 `questionCount` 参数）<br>5. 合并题库题 + LLM 题（交替排列：先题库题，再 LLM 题，整体按 `score` 降序）<br>6. 两者均 0 则降级纯 LLM 出题 |
| 事务控制 | 混合出题中题库查询无事务，LLM 调用无事务 |
| 验收标准 | 按比例混合出题成功；题库不足时 LLM 补齐；两者均 0 时降级纯 LLM |

**Trace:** D-BSV-17

### 4.5 修改 `InterviewSessionService.createSession()` — 路由逻辑

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 方法签名 | 不变（入参 `CreateInterviewRequest` 扩展） |
| 涉及文件 | `app/src/main/java/interview/guide/modules/interview/service/InterviewSessionService.java` |
| 业务逻辑 | 在现有 `createSession()` 方法中增加路由逻辑：<br>1. 解析 `request.questionMode()`<br>2. `llm_only`：保持现有逻辑，调用 `generateQuestionsBySkill()`<br>3. `from_bank`：调用 `interviewQuestionService.generateQuestionsFromBank()`<br>4. `hybrid`：调用 `interviewQuestionService.generateHybridQuestions()`<br>5. 其余逻辑（会话创建、Redis 缓存等）保持不变 |
| 事务控制 | 保持现有事务控制不变 |
| 验收标准 | 三种模式均能正确路由到对应出题方法；`llm_only` 行为无变化（向后兼容） |

**Trace:** D-BSV-18

### 4.6 预设标签初始化

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/service/QuestionBankTagService.java` |
| 业务逻辑 | 在 `QuestionBankTagService` 上添加 `@PostConstruct` 方法，应用启动时检查 `question_bank_tags` 表中 `is_preset=true` 的记录是否存在，若不存在则插入预设标签（待复习/已掌握/重点/易错） |
| 事务控制 | 写入需控制事务 |
| 验收标准 | 应用启动后预设标签自动创建；重复启动不重复插入 |

**Trace:** D-BSV-19

---

## Phase 5：对外接口层

> 涉及 `app` 仓库。新增 `QuestionBankController`，修改 `InterviewController`。

### 5.1 新增 `QuestionBankController` — 题库管理 API

#### 5.1.1 `POST /api/question-bank/collect` — 收藏题目

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/questionbank/controller/QuestionBankController.java` |
| 请求体 | `{ sessionId: String, questionIndex: int, tags?: String[], note?: String }` |
| 委托目标 | `QuestionBankService.collectQuestion(userId, sessionId, questionIndex, tags, note)` |
| 参数映射 | 从请求体解析 + 从 SecurityContext 获取 `userId` |
| 验收标准 | 收藏成功返回 200 + DTO；参数校验失败返回 400 |

**Trace:** D-CSF-01, D-BSV-01

#### 5.1.2 `DELETE /api/question-bank/{id}` — 取消收藏

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 委托目标 | `QuestionBankService.uncollectQuestion(userId, id)` |
| 验收标准 | 取消成功返回 200；记录不存在返回 404 |

**Trace:** D-CSF-02, D-BSV-02

#### 5.1.3 `GET /api/question-bank` — 题库列表

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 查询参数 | `page`, `size`, `category?`, `tags?`, `scoreMin?`, `scoreMax?` |
| 委托目标 | `QuestionBankService.listQuestions(userId, page, size, category, tags, scoreMin, scoreMax)` |
| 验收标准 | 分页查询正常；筛选条件组合生效；笔记不返回 |

**Trace:** D-CSF-03, D-BSV-03

#### 5.1.4 `GET /api/question-bank/{id}` — 题目详情

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 委托目标 | `QuestionBankService.getQuestionDetail(userId, id)` |
| 验收标准 | 返回完整详情（含笔记）；记录不存在返回 404 |

**Trace:** D-CSF-04, D-BSV-04

#### 5.1.5 `GET /api/question-bank/by-session` — 检查是否已收藏

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 查询参数 | `sessionId`, `questionIndex` |
| 委托目标 | `QuestionBankService.getQuestionBySession(userId, sessionId, questionIndex)` |
| 验收标准 | 已收藏返回 DTO；未收藏返回 200 + null |

**Trace:** D-CSF-05, D-BSV-05

#### 5.1.6 `PUT /api/question-bank/{id}/note` — 更新笔记

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 请求体 | `{ note: String }` |
| 委托目标 | `QuestionBankNoteService.updateNote(userId, id, note)` |
| 验收标准 | 笔记更新成功；超长返回 400 |

**Trace:** D-CSF-06, D-BSV-14

#### 5.1.7 `DELETE /api/question-bank/{id}/note` — 删除笔记

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 委托目标 | `QuestionBankNoteService.deleteNote(userId, id)` |
| 验收标准 | 笔记置 NULL；记录不存在返回 404 |

**Trace:** D-CSF-07, D-BSV-15

#### 5.1.8 `POST /api/question-bank/{id}/tags` — 添加题目标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 请求体 | `{ tagName: String }` |
| 委托目标 | `QuestionBankTagService.addTagToQuestion(userId, id, tagName)` |
| 验收标准 | 标签添加成功；超 10 个返回 400 |

**Trace:** D-CSF-08, D-BSV-12

#### 5.1.9 `DELETE /api/question-bank/{id}/tags` — 移除题目标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 查询参数 | `tagName` |
| 委托目标 | `QuestionBankTagService.removeTagFromQuestion(userId, id, tagName)` |
| 验收标准 | 标签移除成功；标签不存在时幂等 |

**Trace:** D-CSF-09, D-BSV-13

### 5.2 新增 `QuestionBankController` — 标签管理 API

#### 5.2.1 `GET /api/question-bank/tags` — 获取标签列表

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 委托目标 | `QuestionBankTagService.listTags(userId)` |
| 验收标准 | 返回标签列表（含预设标签） |

**Trace:** D-CSF-10, D-BSV-07

#### 5.2.2 `POST /api/question-bank/tags` — 创建标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 请求体 | `{ name: String }` |
| 委托目标 | `QuestionBankTagService.createTag(userId, name)` |
| 验收标准 | 标签创建成功；重复名称返回 400 |

**Trace:** D-CSF-11, D-BSV-08

#### 5.2.3 `PUT /api/question-bank/tags/{id}` — 重命名标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 请求体 | `{ name: String }` |
| 委托目标 | `QuestionBankTagService.renameTag(userId, id, name)` |
| 验收标准 | 标签重命名成功；预设标签不可重命名返回 400 |

**Trace:** D-CSF-12, D-BSV-09

#### 5.2.4 `POST /api/question-bank/tags/{sourceId}/merge` — 合并标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 查询参数 | `targetId` |
| 委托目标 | `QuestionBankTagService.mergeTags(userId, sourceId, targetId)` |
| 验收标准 | 源标签合并到目标标签，源标签删除 |

**Trace:** D-CSF-13, D-BSV-10

#### 5.2.5 `DELETE /api/question-bank/tags/{id}` — 删除标签

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | 同 5.1.1 |
| 委托目标 | `QuestionBankTagService.deleteTag(userId, id)` |
| 验收标准 | 标签删除成功；预设标签不可删除返回 400 |

**Trace:** D-CSF-14, D-BSV-11

### 5.3 修改 `InterviewController.createSession()` — 扩展请求体

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 涉及文件 | `app/src/main/java/interview/guide/modules/interview/controller/InterviewController.java` |
| 变更内容 | `CreateInterviewRequest` 扩展可选字段：`questionMode`(String, 默认 "llm_only")、`hybridRatio`(Integer, 可选 25/50/75)、`categoryFilter`(String, 可选)、`tagFilter`(List\<String\>, 可选) |
| 委托目标 | 不修改 Controller 委托逻辑，仅修改 DTO 定义 |
| 验收标准 | 现有请求不传新增字段时行为不变（向后兼容） |

**Trace:** D-CSF-15, D-BSV-18

### 5.4 配置任务：BSV/CSF 服务配置

| 字段 | 值 |
|------|----|
| 操作类型 | 配置 |
| 涉及文件 | 无（人工配置） |
| 说明 | 若当前项目有 API 网关或 CSF 服务注册配置，请联系运维人员完成 `QuestionBankController` 各接口的 API 网关或 CSF 服务配置，确保前端可通过网关访问新增的 `/api/question-bank/*` 路由 |
| 验收标准 | 人工确认配置完成，接口可正常访问 |

**Trace:** D-CONFIG-01

---

## 前端任务

> 涉及 `frontend` 仓库。新增页面/组件/API 层，修改现有页面。

### F.1 新增前端 API 层 — `questionBankApi`

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/api/questionBank.ts` |
| 业务逻辑 | 按 design.md §6.3.3 定义 14 个 API 函数，对接后端接口。使用现有 `request` HTTP 客户端。函数签名：`collectQuestion`, `uncollectQuestion`, `listQuestions`, `getQuestionDetail`, `checkCollected`, `updateNote`, `deleteNote`, `addTag`, `removeTag`, `listTags`, `createTag`, `renameTag`, `mergeTags`, `deleteTag` |
| 验收标准 | 14 个 API 函数编译通过，调用后端接口返回正确数据 |

**Trace:** D-FE-01

### F.2 新增前端类型定义

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/types/interview.ts`（扩展）+ `frontend/src/types/questionBank.ts`（新增） |
| 业务逻辑 | 按 design.md §6.3.4 定义类型：`QuestionBankItem`, `QuestionBankTag`, `QuestionBankQuery`, `CreateInterviewRequest` 扩展字段 |
| 验收标准 | 类型定义编译通过，IDE 类型提示正常 |

**Trace:** D-FE-02

### F.3 新增前端路由配置

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/router/index.ts` 或对应路由配置 |
| 业务逻辑 | 添加路由 `/question-bank` → `QuestionBankPage` 组件 |
| 验收标准 | 路由配置正确，访问 `/question-bank` 正确加载组件 |

**Trace:** D-FE-10

### F.4 新增 `QuestionBankPage` 页面

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/pages/QuestionBank/index.tsx` |
| 业务逻辑 | 1. 分页列表展示收藏题目（每项显示：题目原文、分类、评分、标签、收藏时间）<br>2. 搜索筛选区：按分类、标签、评分区间筛选<br>3. 每项操作：取消收藏、查看详情（弹窗）<br>4. 对接后端接口：`questionBankApi.listQuestions()`<br>5. 默认分页 size=20，滚动加载或分页器 |
| 验收标准 | 页面正常加载；分页正常；筛选条件组合生效；取消收藏即时刷新 |

**Trace:** D-FE-03

### F.5 新增 `QuestionDetailModal` 弹窗

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/components/QuestionDetailModal.tsx` |
| 业务逻辑 | 1. 展示题目完整信息（题目原文、类型、分类、AI 评分、评估反馈、标签、笔记）<br>2. 笔记编辑区：Markdown 编辑器，实时字符计数（≤10000）<br>3. 标签管理：添加/移除标签<br>4. 跳转源会话按钮（传入 `sessionId`）<br>5. 对接：`getQuestionDetail()`, `updateNote()`, `addTag()`, `removeTag()` |
| 验收标准 | 弹窗正常展示题目详情；笔记可编辑保存；标签可添加移除；跳转源会话跳转正确 |

**Trace:** D-FE-04

### F.6 新增 `TagManageModal` 弹窗

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `frontend/src/components/TagManageModal.tsx` |
| 业务逻辑 | 1. 展示标签列表（含预设标签和自定义标签，区分标识）<br>2. 创建自定义标签<br>3. 重命名自定义标签<br>4. 合并标签（选择源标签和目标标签）<br>5. 删除自定义标签<br>6. 对接：`listTags()`, `createTag()`, `renameTag()`, `mergeTags()`, `deleteTag()` |
| 验收标准 | 弹窗正常展示标签列表；CRUD 操作正常；预设标签不可删除/重命名 |

**Trace:** D-FE-05

### F.7 修改 `InterviewPage` — 面试中收藏按钮

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 涉及文件 | `frontend/src/pages/InterviewPage.tsx` 或对应组件 |
| 业务逻辑 | 每个题目展示区增加"收藏"按钮，点击后调用 `questionBankApi.collectQuestion()`。按钮状态：未收藏时显示"收藏"图标，已收藏时显示"已收藏"（实心图标）。通过 `checkCollected()` 初始化状态 |
| 验收标准 | 收藏按钮正常显示；点击收藏成功；状态切换正确 |

**Trace:** D-FE-06

### F.8 修改 `InterviewReportPage` — 报告页收藏入口

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 涉及文件 | `frontend/src/pages/InterviewReportPage.tsx` 或对应组件 |
| 业务逻辑 | 每题增加"收藏"入口，调用 `questionBankApi.collectQuestion()`，含 sessionId 和 questionIndex |
| 验收标准 | 报告页每题显示收藏入口；收藏成功提示 |

**Trace:** D-FE-07

### F.9 修改 `InterviewHistoryPage` — 历史详情页收藏入口

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 涉及文件 | `frontend/src/pages/InterviewHistoryPage.tsx` 或对应组件 |
| 业务逻辑 | 每题增加"收藏"入口，同报告页逻辑 |
| 验收标准 | 历史详情页每题显示收藏入口；收藏成功 |

**Trace:** D-FE-08

### F.10 修改 `UnifiedInterviewModal` — 出题模式选择

| 字段 | 值 |
|------|----|
| 操作类型 | 修改 |
| 涉及文件 | `frontend/src/components/UnifiedInterviewModal.tsx` |
| 业务逻辑 | 在现有配置区增加"出题模式"选择区域：<br>1. 单选按钮组：纯 LLM 出题 / 从题库出题 / 混合出题<br>2. 选择"混合出题"时展示比例选择：25% / 50% / 75%<br>3. 选择"从题库出题"或"混合出题"时展示分类筛选和标签筛选（可选）<br>4. 提交时扩展 `CreateInterviewRequest` 传入 `questionMode`, `hybridRatio`, `categoryFilter`, `tagFilter` |
| 验收标准 | 出题模式选择正常；三种模式提交参数正确（向后兼容，未选时默认为 llm_only） |

**Trace:** D-FE-09

---

## Phase T-A：Mock 单元测试

> 涉及 `app` 仓库。新增接口和修改接口均需覆盖 Mock 单元测试。

### T-A.1 QuestionBankService 单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试范围 | `collectQuestion`, `uncollectQuestion`, `listQuestions`, `getQuestionDetail`, `getQuestionBySession`, `deleteBySessionId` 共 6 个公共方法 |
| 测试要求 | 覆盖主流程、参数校验失败、记录不存在、重复收藏（幂等）等场景 |
| 验收标准 | 所有公共方法分支覆盖 ≥ 80%，Mock 测试通过 |

**Trace:** D-TEST-01

### T-A.2 QuestionBankTagService 单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 测试范围 | `listTags`, `createTag`, `renameTag`, `mergeTags`, `deleteTag`, `addTagToQuestion`, `removeTagFromQuestion` 共 7 个公共方法 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试要求 | 覆盖主流程、标签名重复、标签数量超限、预设标签不可删除/重命名、标签同步更新等场景 |
| 验收标准 | 所有公共方法分支覆盖 ≥ 80%，Mock 测试通过 |

**Trace:** D-TEST-02

### T-A.3 QuestionBankNoteService 单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 测试范围 | `updateNote`, `deleteNote` 共 2 个公共方法 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试要求 | 覆盖主流程、笔记超长校验、记录不存在等场景 |
| 验收标准 | 所有公共方法分支覆盖 ≥ 80%，Mock 测试通过 |

**Trace:** D-TEST-03

### T-A.4 InterviewQuestionService 新增方法单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 测试范围 | `generateQuestionsFromBank`, `generateHybridQuestions` 共 2 个公共方法 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试要求 | 覆盖主流程、题库不足降级、题库 0 题降级、混合比例计算等场景 |
| 验收标准 | 所有公共方法分支覆盖 ≥ 80%，Mock 测试通过 |

**Trace:** D-TEST-04

### T-A.5 InterviewSessionService.createSession 路由逻辑单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 测试范围 | `createSession` 三种出题模式路由 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试要求 | 覆盖 `llm_only`, `from_bank`, `hybrid` 三种模式路由；`llm_only` 行为不变（向后兼容） |
| 验收标准 | 三种路由路径均覆盖，Mock 测试通过 |

**Trace:** D-TEST-05

### T-A.6 QuestionBankController 单元测试

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 测试范围 | 14 个 Controller 接口方法 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/test-sources/app/` 下 |
| 测试要求 | 覆盖参数校验、成功返回、异常返回等场景 |
| 验收标准 | 所有接口方法覆盖，Mock 测试通过 |

**Trace:** D-TEST-06

### T-A.7 生成测试报告

| 字段 | 值 |
|------|----|
| 操作类型 | 新增 |
| 涉及文件 | `.ai-sdd/artifacts/changes/question-bank/reports/app/` 下 |
| 业务逻辑 | 汇总所有 Mock 单元测试执行结果，生成测试覆盖率报告 |
| 验收标准 | 测试报告生成，覆盖率 ≥ 80% |

**Trace:** D-TEST-07

---

## Design Trace Matrix 索引

| Trace ID | 类型 | 说明 | 涉及任务 |
|----------|------|------|---------|
| D-DB-01 | DDL | question_bank 表 CREATE | 1.1 |
| D-DB-02 | DDL | question_bank_tags 表 CREATE | 1.2 |
| D-DB-03 | DML | 预设标签种子数据 | 1.3 |
| D-ENTITY-01 | 新增 | QuestionBankEntity | 2.1 |
| D-ENTITY-02 | 新增 | QuestionBankTagEntity | 2.2 |
| D-DAO-01 | 新增 | QuestionBankRepository | 3.1 |
| D-DAO-02 | 新增 | QuestionBankTagRepository | 3.2 |
| D-BSV-01 | 新增 | QuestionBankService.collectQuestion | 4.1.1, 5.1.1 |
| D-BSV-02 | 新增 | QuestionBankService.uncollectQuestion | 4.1.2, 5.1.2 |
| D-BSV-03 | 新增 | QuestionBankService.listQuestions | 4.1.3, 5.1.3 |
| D-BSV-04 | 新增 | QuestionBankService.getQuestionDetail | 4.1.4, 5.1.4 |
| D-BSV-05 | 新增 | QuestionBankService.getQuestionBySession | 4.1.5, 5.1.5 |
| D-BSV-06 | 新增 | QuestionBankService.deleteBySessionId | 4.1.6 |
| D-BSV-07 | 新增 | QuestionBankTagService.listTags | 4.2.1, 5.2.1 |
| D-BSV-08 | 新增 | QuestionBankTagService.createTag | 4.2.2, 5.2.2 |
| D-BSV-09 | 新增 | QuestionBankTagService.renameTag | 4.2.3, 5.2.3 |
| D-BSV-10 | 新增 | QuestionBankTagService.mergeTags | 4.2.4, 5.2.4 |
| D-BSV-11 | 新增 | QuestionBankTagService.deleteTag | 4.2.5, 5.2.5 |
| D-BSV-12 | 新增 | QuestionBankTagService.addTagToQuestion | 4.2.6, 5.1.8 |
| D-BSV-13 | 新增 | QuestionBankTagService.removeTagFromQuestion | 4.2.7, 5.1.9 |
| D-BSV-14 | 新增 | QuestionBankNoteService.updateNote | 4.3.1, 5.1.6 |
| D-BSV-15 | 新增 | QuestionBankNoteService.deleteNote | 4.3.2, 5.1.7 |
| D-BSV-16 | 新增 | InterviewQuestionService.generateQuestionsFromBank | 4.4.1 |
| D-BSV-17 | 新增 | InterviewQuestionService.generateHybridQuestions | 4.4.2 |
| D-BSV-18 | 修改 | InterviewSessionService.createSession 路由逻辑 | 4.5, 5.3 |
| D-BSV-19 | 新增 | 预设标签 @PostConstruct 初始化 | 4.6 |
| D-CSF-01~09 | 新增 | QuestionBankController 题库管理 API (9 个) | 5.1.1~5.1.9 |
| D-CSF-10~14 | 新增 | QuestionBankController 标签管理 API (5 个) | 5.2.1~5.2.5 |
| D-CSF-15 | 修改 | InterviewController.createSession 扩展 | 5.3 |
| D-CONFIG-01 | 配置 | BSV/CSF 服务配置 | 5.4 |
| D-FE-01 | 新增 | 前端 API 层 questionBankApi | F.1 |
| D-FE-02 | 新增 | 前端类型定义 | F.2 |
| D-FE-03 | 新增 | QuestionBankPage 页面 | F.4 |
| D-FE-04 | 新增 | QuestionDetailModal 弹窗 | F.5 |
| D-FE-05 | 新增 | TagManageModal 弹窗 | F.6 |
| D-FE-06 | 修改 | InterviewPage 收藏按钮 | F.7 |
| D-FE-07 | 修改 | InterviewDetailPanel 收藏入口 | F.8 |
| D-FE-08 | 修改 | InterviewHistoryPage 收藏入口 | F.9 |
| D-FE-09 | 修改 | UnifiedInterviewModal 出题模式选择 | F.10 |
| D-FE-10 | 新增 | 前端路由 /question-bank | F.3 |
| D-TEST-01 | 测试 | QuestionBankService 单元测试 | T-A.1 |
| D-TEST-02 | 测试 | QuestionBankTagService 单元测试 | T-A.2 |
| D-TEST-03 | 测试 | QuestionBankNoteService 单元测试 | T-A.3 |
| D-TEST-04 | 测试 | InterviewQuestionService 新增方法单元测试 | T-A.4 |
| D-TEST-05 | 测试 | InterviewSessionService.createSession 路由单元测试 | T-A.5 |
| D-TEST-06 | 测试 | QuestionBankController 单元测试 | T-A.6 |
| D-TEST-07 | 测试 | 测试报告生成 | T-A.7 |