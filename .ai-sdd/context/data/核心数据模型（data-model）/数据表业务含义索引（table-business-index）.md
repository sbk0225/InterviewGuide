<!--
【文档说明】
承载内容：全系统数据表业务含义速查索引，按服务中心分组列出数据表及其业务含义。
内容来源：code-table-discover 代码扫描自动生成，经核查补充。
对 Agent 的意义：在 design/tasks/apply 阶段快速查找某张表的业务含义和归属服务中心。
-->

# 数据表业务含义索引（Table Business Index）

> 本文档汇总全系统各服务中心的数据表，按归属中心分组，提供表名→业务含义的速查索引。
> 表名来源：优先从 SQL 实测提取，其次按 CamelCase→SNAKE_CASE 规范推断。

---

## 后端服务（app)

### 面试模块（interview）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `interview_sessions` | 文字面试会话，记录一次完整模拟面试的状态、进度和关联知识库 | 核心业务 |
| `interview_answers` | 面试回答记录，每道题目的用户提交答案 | 核心业务 |
| `interview_session_knowledge_bases` | 面试会话与知识库的多对多关联表 | 关联关系 |

### 语音面试模块（voiceinterview）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `voice_interview_sessions` | 语音面试会话，基于 WebSocket 的实时语音面试 | 核心业务 |
| `voice_interview_messages` | 语音面试消息记录 | 消息记录 |
| `voice_interview_evaluations` | 语音面试评估结果 | 评估结果 |

### 知识库模块（knowledgebase）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `knowledge_bases` | 知识库文档，用户上传的 RAG 检索增强资料 | 核心业务 |
| `rag_chat_sessions` | RAG 对话会话记录 | 对话记录 |
| `rag_chat_messages` | RAG 对话消息记录 | 消息记录 |

### 简历模块（resume）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `resumes` | 用户上传的简历文件 | 核心业务 |
| `resume_analyses` | 简历 AI 分析结果（评分、优缺点、匹配度） | 分析结果 |

### 面试安排模块（interviewschedule）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `interview_schedules` | 用户创建的面试日程安排和提醒 | 日程管理 |

### LLM 提供商模块（llmprovider）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `llm_providers` | LLM 服务提供商配置（如阿里云 DashScope、智谱 GLM） | 配置管理 |
| `llm_global_settings` | LLM 全局设置 | 配置管理 |

### 题库模块（questionbank）

| 表名 | 业务含义 | 功能分组 |
|------|---------|---------|
| `question_bank` | 用户收藏的面试题目；`tags TEXT[]` 数组存标签名（配 GIN 索引），幂等键 `(user_id, session_id, question_md5)`，外键 `session_id → interview_session(session_id) ON DELETE CASCADE` | 核心业务 |
| `question_bank_tags` | 用户标签元信息（名称、`is_preset` 预设标志、用户 ID）；预设标签系统全局共享，`(user_id, name)` 唯一 | 配置管理 |

> 说明：`question_bank.tags` 为 PostgreSQL `TEXT[]` 数组（非 JSONB），通过 `array_append`/`array_remove`/`array_replace` 批量更新。详见 DDL：`openspec/changes/question-bank/design.md §10`。

<!-- 来源：code-table-discover 代码扫描 + 人工核查补充，生成日期：2026-07-23 -->
<!-- 来源：harvest-2026-08-13.md，导入日期：2026-08-13 -->
