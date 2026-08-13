<!--
【文档说明】
承载内容：question-bank change 专属上下文（面试问题收藏与题库管理）。
适用范围：本 change 的 design/tasks/apply/verify 阶段。
加载建议：处理 question-bank 时读取。
-->
# question-bank — Change 专属上下文

> 来源：PRD-面试问题收藏与题库管理.md，导入日期：2026-08-07

---

## 一、数据模型变更

| 变更 | 说明 |
|------|------|
| `question_bank` | 新增表，存储用户收藏的面试题目 |
| `question_bank_tags` | 新增表，存储用户自定义标签 |
| 预设标签种子数据 | 系统初始化时自动创建：待复习、已掌握、重点、易错 |

---

## 二、接口变更

| 接口 | 用途 | 复用/新增 |
|------|------|-----------|
| 收藏题目 | 面试中/面试后将题目收藏到个人题库 | 新增 |
| 取消收藏 | 从个人题库中移除题目 | 新增 |
| 题库列表 | 获取用户收藏的所有题目，支持搜索/筛选/排序 | 新增 |
| 编辑标签/笔记 | 为收藏题目添加/编辑标签和笔记 | 新增 |
| 获取标签列表 | 获取用户的所有自定义标签 | 新增 |
| 创建/删除标签 | 管理自定义标签 | 新增 |
| 面试配置弹窗增加出题模式选择 | 支持纯LLM/从题库出题/混合出题三种模式 | 修改 |

---

## 三、前端交互变更

| 变更 | 位置 |
|------|------|
| 面试中题目展示区增加"收藏"按钮 | 文字面试题目展示区 |
| 面试报告页增加"收藏"入口 | 面试报告页 |
| 面试历史详情页"收藏"按钮 | 面试历史详情页 |
| "我的题库"页面（列表/搜索/筛选/排序） | 新增页面 |
| 题目详情弹窗（查看/编辑标签笔记/取消收藏） | 新增弹窗 |
| 面试配置弹窗增加出题模式选择 | 现有弹窗修改 |
| 标签管理弹窗（创建/删除/修改颜色） | 新增弹窗 |

---

## 四、设计约束

| 约束 | 说明 |
|------|------|
| 收藏题目来源可追溯 | 保留 session_id，可从题库跳转到原始面试记录（点击跳转面试详情页并定位到该题） |
| 题库出题降级 | 题库中没有足够题目时自动降级为纯 LLM 出题 |
| 题库题目可重复出题 | 被抽出后仍保留在题库中 |
| 笔记内容面试不可见 | 仅用户自己可在题库页查看 |
| 收藏保留 AI 评分 | 评分随收藏内容持久化，支持按评分区间筛选 |
| 标签数量上限 | 单题标签不超过 10 个，前后端双校验 |
| 预设标签创建 | 系统级全局预设（待复习/已掌握/重点/易错），所有用户共享，`is_preset=true` 区分 |
| 出题模式接入方式 | 在 `InterviewQuestionService` 新增独立 `generateQuestionsFromBank()` / `generateHybridQuestions()` 方法，不从 `generateQuestionsBySkill()` 内部分支 |
| 混合出题比例换算 | 题库题数=总数×占比向下取整；题库匹配不足由 LLM 新题补齐；两者均 0 则整体降级纯 LLM |
| 收藏去重 | 同一 `session_id+question` 重复收藏时更新原条目（保留答案/评分，更新标签/笔记），接口幂等 |
| 标签管理同步 | 标签重命名/合并时批量更新带该标签的题目 JSONB；删除标签时从题目 JSONB 移除该值 |
| 语音面试收藏 | 与文字面试同源，从统一题目结构取数 |
| 出题抽取排序 | 从题库出题按收藏时间倒序（近期优先）抽取 |
| 列表分页 | 题库列表接口分页，默认每页 20 条 |
| user_id 来源 | 从登录用户上下文获取，接口不显式传参 |
| 笔记存储 | 前端 Markdown 渲染，后端存原文 TEXT，后端校验 ≤10000 字符 |
| 级联删除 | 源面试会话删除时级联删除对应收藏（`question_bank.session_id` 外键 `ON DELETE CASCADE`） |
| 出题模式参数 | 扩展现有面试配置请求字段，新增 mode/标签筛选/分类筛选/混合比例等可选字段 |

<!-- 来源：discover-2026-08-07.md 补充设计约束，导入日期：2026-08-07 -->

---

## 五、关键代码参考

| 代码 | 位置 | 说明 |
|------|------|------|
| `QuestionBankService` | `app/.../questionbank/service/` | 题库核心业务逻辑（新增，待实现） |
| `QuestionBankController` | `app/.../questionbank/controller/` | 题库 REST API（新增，待实现） |
| `QuestionBankMapper` | `app/.../questionbank/mapper/` | 题库 DAO（新增，待实现） |
| `QuestionBankTagService` | `app/.../questionbank/service/` | 标签管理业务逻辑（新增，待实现） |
| `QuestionBankPage` | `frontend/src/pages/QuestionBank/` | 题库页面（新增，待实现） |
| `UnifiedInterviewModal` | `frontend/src/components/UnifiedInterviewModal.tsx` | 面试配置弹窗，需增加出题模式选择 |
| `InterviewQuestionService.generateQuestionsBySkill()` | `app/.../interview/service/InterviewQuestionService.java` | 出题主入口，需支持题库出题模式 |