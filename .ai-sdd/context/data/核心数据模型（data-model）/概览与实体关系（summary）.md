<!--
【文档说明】
承载内容：数据模型概览，承载实体关系、核心表、字段含义和数据约定。
适用范围：需求理解、数据设计、后端编码、DAO/BO 实现和验证阶段使用。
填充指引：由数据库字典、DDL、BO/.bo、DAO、枚举常量、配置表、GitNexus 和 context-update 补充；字段事实必须带来源，避免臆造。
加载建议：命中表、字段、枚举、数据归属、主数据源、状态流转或落库方案时加载。
-->
# 核心数据模型概览与实体关系

> 本文提供数据模型上下文的概览结构。具体实体、表名、字段、主键和关系必须由数据库字典、`.bo`、DAO、接口字段或人工确认补充。

---

## 一、数据域划分

| 数据域 | 英文标识 | 核心实体 | 主责系统 | 说明 |
|--------|---------|---------|----------|------|
| 题库 | Question Bank | question_bank, question_bank_tags | 面试服务后端 | 用户收藏的面试题目集合，支持标签分类、笔记和复用出题 |

---

## 二、核心实体清单模板

| 实体 | 业务含义 | 常见关系 | 证据来源 |
|------|----------|----------|----------|
| question_bank | 收藏的面试题目 | interview_session 一对多 | PRD-面试问题收藏与题库管理.md |
| question_bank_tags | 用户自定义标签 | question_bank 多对多（通过标签名关联） | PRD-面试问题收藏与题库管理.md |

---

## 三、实体关系图

```mermaid
erDiagram
    interview_session ||--o{ question_bank : "收藏"
    question_bank {
        bigint id PK
        string user_id
        string session_id FK
        text question
        string category
        text user_answer
        int ai_score
        text ai_feedback
        text reference_answer
        text notes
        jsonb tags
        timestamp created_at
        timestamp updated_at
    }
    question_bank_tags {
        bigint id PK
        string user_id
        string name
        string color
        boolean is_preset
        int sort_order
        timestamp created_at
    }
```

> 上图及以下表结构来源于 PRD-面试问题收藏与题库管理.md，导入日期：2026-08-07

---

## 四、表级补充

| 表/实体 | 数据域 | 主键 | 关键字段 | 业务含义 | 证据 |
|---------|--------|------|----------|----------|------|
| question_bank | 题库 | id | user_id, session_id, question, category, tags(JSONB) | 收藏的面试题目，含题目原文、用户答案、AI评分、反馈、参考答案、标签和笔记 | PRD-面试问题收藏与题库管理.md §6.1 |
| question_bank_tags | 题库 | id | user_id, name, color, is_preset | 用户自定义标签，支持预设标签（待复习/已掌握/重点/易错）和自定义标签 | PRD-面试问题收藏与题库管理.md §6.2 |

---

## 五、数据约定

| 约定项 | 规范 |
|--------|------|
| 字段事实 | 字段名、类型、枚举和含义必须可追溯 |
| 关系事实 | 一对一、一对多、多对多关系需有表或代码证据 |
| 状态字段 | 状态枚举在枚举字典维护 |
| 分库字段 | 路由键和 datasource 在数据归属/数据库规范中维护 |
