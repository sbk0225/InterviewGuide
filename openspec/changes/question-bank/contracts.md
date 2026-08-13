# 契约清单：question-bank

> 本文件是 apply 阶段的正式契约清单。应用内部实现使用接口、数据、状态/枚举、配置和前端契约；OUTBOUND/INBOUND 外部协议字段映射只约束对应出站/入站协议实现，不得替代应用内部接口契约。

---

## 1. 场景与能力边界

| 场景 | 能力 | 设计参考 |
|------|------|---------|
| 面试中收藏题目 | 题目收藏 | design.md §6.1.2, §7.1 |
| 报告页收藏题目 | 题目收藏 | design.md §6.3.2 |
| 历史详情页收藏题目 | 题目收藏 | design.md §6.3.2 |
| 题库列表/搜索/筛选 | 题库管理 | design.md §6.1.2, §7.3 |
| 题目标签添加/移除 | 标签管理 | design.md §6.1.3, §7.4 |
| 标签管理（CRUD/合并） | 标签管理 | design.md §6.1.3, §6.2.2 |
| 题目笔记编辑/删除 | 题目笔记 | design.md §6.1.4, §7.5 |
| 纯 LLM 出题 | 出题模式 | 现有能力，无变更 |
| 从题库出题 | 出题模式 | design.md §6.1.5 |
| 混合出题（LLM + 题库） | 出题模式 | design.md §6.1.5, §8.2 |

---

## 2. 接口契约

### 2.1 题库管理接口

| Trace/决策 | 接口/方法 | 调用方 | 入参 | 出参 | 异常/超时 | Apply 约束 |
|---|---|---|---|---|---|---|
| D1, D4, §7.1 | `POST /api/question-bank/collect` | 前端 | `{ sessionId: string, questionIndex: int, tags?: string[], note?: string }` | `Result<QuestionBankDTO>` | 400: 参数错误；500: 写入失败 | 幂等实现（ON CONFLICT UPDATE） |
| D1, §7.2 | `DELETE /api/question-bank/{id}` | 前端 | path: `id` (long) | `Result<Void>` | 404: 不存在；500: 删除失败 | 幂等删除 |
| D1, §7.3 | `GET /api/question-bank` | 前端 | query: `page, size, category?, tags?, scoreMin?, scoreMax?` | `Result<Page<QuestionBankDTO>>` | 500: 查询失败 | 默认 size=20 |
| D1, §7.4 | `GET /api/question-bank/{id}` | 前端 | path: `id` (long) | `Result<QuestionBankDTO>`（含 note） | 404: 不存在 | 仅返回本人收藏 |
| D1, §7.5 | `GET /api/question-bank/by-session?sessionId=&questionIndex=` | 前端 | query: `sessionId, questionIndex` | `Result<QuestionBankDTO>` 或 `Result.success(null)` | 500: 查询失败 | 用于判断是否已收藏 |
| D3, §7.5 | `PUT /api/question-bank/{id}/note` | 前端 | `{ note: string }` | `Result<QuestionBankDTO>` | 400: 超长；404: 不存在 | 后端校验 ≤10000 字符 |
| D3, §7.5 | `DELETE /api/question-bank/{id}/note` | 前端 | path: `id` (long) | `Result<Void>` | 404: 不存在 | 置 note 为 NULL |
| D3, §6.2.1 | `POST /api/question-bank/{id}/tags` | 前端 | `{ tagName: string }` | `Result<Void>` | 400: 超过 10 个 | 后端校验标签上限 |
| D3, §6.2.1 | `DELETE /api/question-bank/{id}/tags/{tagName}` | 前端 | path: `tagName` | `Result<Void>` | 400: 标签不存在 | 从数组移除 |

### 2.2 标签管理接口

| Trace/决策 | 接口/方法 | 调用方 | 入参 | 出参 | 异常/超时 | Apply 约束 |
|---|---|---|---|---|---|---|
| D3, §6.2.2 | `GET /api/question-bank/tags` | 前端 | — | `Result<List<QuestionBankTagDTO>>` | 500: 查询失败 | 含预设标签 |
| D3, §6.2.2 | `POST /api/question-bank/tags` | 前端 | `{ name: string }` | `Result<QuestionBankTagDTO>` | 400: 重复/超长(>64) | 自定义标签 |
| D3, §6.2.2 | `PUT /api/question-bank/tags/{id}` | 前端 | `{ name: string }` | `Result<QuestionBankTagDTO>` | 400: 重复；404: 不存在 | 同步更新 `question_bank.tags` 数组 |
| D3, §6.2.2 | `POST /api/question-bank/tags/merge` | 前端 | body: `{ sourceTagId: Long, targetTagId: Long }` | `Result<Void>` | 404: 任一标签不存在 | 源标签所有题目迁移到目标标签，删除源标签 |
| D3, §6.2.2 | `DELETE /api/question-bank/tags/{id}` | 前端 | path: `id` (long) | `Result<Void>` | 404: 不存在 | 从 `question_bank.tags` 数组中移除该值 |

### 2.3 面试会话创建接口（扩展）

| Trace/决策 | 接口/方法 | 调用方 | 入参新增字段 | 出参 | 异常/超时 | Apply 约束 |
|---|---|---|---|---|---|---|
| D2, §6.1.6 | `POST /api/interview/sessions` | 前端 | `questionMode?: "llm_only"\|"from_bank"\|"hybrid"`, `hybridRatio?: 25\|50\|75`, `categoryFilter?: string`, `tagFilter?: string[]` | `Result<InterviewSessionDTO>` | 400: 参数错误；500: 出题失败 | 默认 `questionMode="llm_only"` 保持向后兼容 |

---

## 3. 数据契约

### 3.1 `question_bank` 表

| 字段名 | 类型 | 必填 | 默认值 | 约束 | 说明 |
|--------|------|------|--------|------|------|
| id | BIGSERIAL | Y | — | PK | 主键 |
| user_id | BIGINT | Y | — | NOT NULL | 用户 ID，从登录上下文获取 |
| session_id | VARCHAR(16) | Y | — | FK → interview_session(session_id) ON DELETE CASCADE | 面试会话 ID |
| question_index | INT | Y | — | NOT NULL | 题目在会话中的索引 |
| question | TEXT | Y | — | NOT NULL | 题目原文 |
| question_md5 | VARCHAR(32) | Y | — | NOT NULL | 题目 MD5 哈希，用于唯一约束 |
| question_type | VARCHAR(32) | N | 'GENERAL' | — | 题目类型 |
| category | VARCHAR(64) | N | — | — | 题目分类 |
| score | INT | N | — | — | AI 评分 |
| feedback | TEXT | N | — | — | 评估反馈 |
| tags | TEXT[] | N | '{}' | — | 标签名数组，GIN 索引 |
| note | TEXT | N | — | — | 用户笔记，Markdown 格式，≤10000 字符 |
| created_at | TIMESTAMP | Y | CURRENT_TIMESTAMP | — | 收藏时间 |
| updated_at | TIMESTAMP | Y | CURRENT_TIMESTAMP | — | 更新时间 |

**唯一约束：** `(user_id, session_id, question_md5)`
**外键约束：** `(session_id) → interview_session(session_id) ON DELETE CASCADE`

### 3.2 `question_bank_tags` 表

| 字段名 | 类型 | 必填 | 默认值 | 约束 | 说明 |
|--------|------|------|--------|------|------|
| id | BIGSERIAL | Y | — | PK | 主键 |
| user_id | BIGINT | Y | — | NOT NULL | 用户 ID（预设标签为 0） |
| name | VARCHAR(64) | Y | — | NOT NULL | 标签名称 |
| is_preset | BOOLEAN | N | FALSE | — | 是否为预设标签 |
| created_at | TIMESTAMP | Y | CURRENT_TIMESTAMP | — | 创建时间 |

**唯一约束：** `(user_id, name)`

---

## 4. 状态/枚举契约

### 4.1 `QuestionMode` 枚举

| 枚举值 | 说明 | 使用场景 |
|--------|------|---------|
| `llm_only` | 纯 LLM 出题 | 默认模式，现有行为 |
| `from_bank` | 从题库出题 | 仅从题库抽取 |
| `hybrid` | 混合出题 | 题库 + LLM 结合 |

### 4.2 `HybridRatio` 枚举

| 枚举值 | 说明 |
|--------|------|
| `25` | 25% 题库 + 75% LLM |
| `50` | 50% 题库 + 50% LLM |
| `75` | 75% 题库 + 25% LLM |

---

## 5. 配置契约

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `question-bank.default-page-size` | int | 20 | 题库列表默认分页大小 |
| `question-bank.max-note-length` | int | 10000 | 笔记最大字符数 |
| `question-bank.max-tags-per-question` | int | 10 | 单题最大标签数 |
| `question-bank.preset-tags` | String[] | ["待复习", "已掌握", "重点", "易错"] | 预设标签名称列表 |

---

## 6. 前端契约

### 6.1 新增页面路由

| 路由 | 组件 | 说明 |
|------|------|------|
| `/question-bank` | `QuestionBankPage` | 我的题库主页面 |

### 6.2 新增 API 模块

```typescript
// frontend/src/api/questionBank.ts
export const questionBankApi = {
  collectQuestion(params: CollectQuestionRequest): Promise<QuestionBankDTO>,
  uncollectQuestion(id: number): Promise<void>,
  listQuestions(params: QuestionBankQuery): Promise<Page<QuestionBankDTO>>,
  getQuestionDetail(id: number): Promise<QuestionBankDTO>,
  checkCollected(sessionId: string, questionIndex: number): Promise<QuestionBankDTO | null>,
  updateNote(id: number, note: string): Promise<QuestionBankDTO>,
  deleteNote(id: number): Promise<void>,
  addTag(id: number, tagName: string): Promise<void>,
  removeTag(id: number, tagName: string): Promise<void>,
  listTags(): Promise<QuestionBankTagDTO[]>,
  createTag(name: string): Promise<QuestionBankTagDTO>,
  renameTag(id: number, name: string): Promise<QuestionBankTagDTO>,
  mergeTags(sourceId: number, targetId: number): Promise<void>,
  deleteTag(id: number): Promise<void>,
};
```

### 6.3 扩展现有类型

```typescript
// frontend/src/types/interview.ts (扩展)
export interface CreateInterviewRequest {
  // ... 现有字段
  questionMode?: 'llm_only' | 'from_bank' | 'hybrid';
  hybridRatio?: 25 | 50 | 75;
  categoryFilter?: string;
  tagFilter?: string[];
}
```

---

## 7. Apply 阶段不得改变的设计决策

| 决策 | 说明 | 违反后果 |
|------|------|---------|
| D1：独立 `question_bank` 表存储 | 不可改为 JSONB 扩展存储 | 无法支持多维度筛选和级联删除 |
| D2：出题模式独立方法 | 不可在 `generateQuestionsBySkill()` 内部分支实现 | 方法复杂度失控，难以维护 |
| D3：标签 JSONB 数组 | 不可改为多对多关联表 | 增加不必要的 JOIN 查询 |
| D4：ON CONFLICT 幂等 | 不可改为先查后插 | 并发竞态条件导致重复收藏 |

---

## 8. Trace 引用

| Trace ID | 契约章节 | Apply 约束 |
|----------|---------|-----------|
| D1 | §2.1, §3.1 | 独立表 + 唯一约束 + 外键级联 |
| D2 | §2.3, §6.1.5 | 独立方法 + createSession 路由 |
| D3 | §2.1, §2.2, §3.2 | JSONB 数组 + 标签同步更新 |
| D4 | §2.1, §3.1 | ON CONFLICT 幂等 |

---

## 9. TODO / 待确认项

| 问题 | 契约影响 | 建议确认人 |
|------|---------|-----------|
| 预设标签用户查询逻辑 | §3.2 `user_id=0` 的查询方式 | 开发者 |
| 混合出题交替排列策略 | §2.3 出参顺序 | 产品/UX |
| 收藏按钮在面试页中的具体位置 | §6.2 前端组件 | UX |
| 笔记删除策略（NULL vs 软删除） | §3.1 `note` 字段删除行为 | 开发者 |