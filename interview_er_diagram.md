```mermaid
erDiagram
    INTERVIEW_SESSIONS {
        bigint id PK "主键ID"
        varchar session_id UK "会话ID(UUID)"
        varchar skill_id "面试主题ID"
        varchar difficulty "难度级别"
        bigint resume_id FK "简历ID"
        int total_questions "问题总数"
        int current_question_index "当前问题索引"
        varchar status "会话状态"
        text questions_json "问题列表(JSON)"
        int overall_score "总分(0-100)"
        text overall_feedback "总体评价"
        text strengths_json "优势(JSON)"
        text improvements_json "改进建议(JSON)"
        text reference_answers_json "参考答案(JSON)"
        datetime created_at "创建时间"
        datetime completed_at "完成时间"
        varchar evaluate_status "评估状态"
        varchar evaluate_error "评估错误信息"
        varchar llm_provider "LLM提供商"
    }

    INTERVIEW_ANSWERS {
        bigint id PK "主键ID"
        bigint session_id FK "会话ID"
        int question_index "问题索引"
        text question "问题内容"
        varchar category "问题类别"
        text user_answer "用户答案"
        int score "得分(0-100)"
        text feedback "反馈"
        text reference_answer "参考答案"
        text key_points_json "关键点(JSON)"
        datetime answered_at "回答时间"
    }

    RESUMES {
        bigint id PK "主键ID"
        varchar file_hash UK "文件哈希(SHA-256)"
        varchar original_filename "原始文件名"
        bigint file_size "文件大小"
        varchar content_type "文件类型"
        varchar storage_key "存储Key"
        varchar storage_url "存储URL"
        text resume_text "简历文本"
        datetime uploaded_at "上传时间"
        datetime last_accessed_at "最后访问时间"
        int access_count "访问次数"
        varchar analyze_status "分析状态"
        varchar analyze_error "分析错误信息"
    }

    RESUME_ANALYSES {
        bigint id PK "主键ID"
        bigint resume_id FK "简历ID"
        int overall_score "总分(0-100)"
        int content_score "内容完整性"
        int structure_score "结构清晰度"
        int skill_match_score "技能匹配度"
        int expression_score "表达专业性"
        int project_score "项目经验"
        text summary "简历摘要"
        text strengths_json "优点(JSON)"
        text suggestions_json "改进建议(JSON)"
        datetime analyzed_at "评测时间"
    }

    RESUMES ||--o{ INTERVIEW_SESSIONS : "关联"
    RESUMES ||--o{ RESUME_ANALYSES : "评测"
    INTERVIEW_SESSIONS ||--o{ INTERVIEW_ANSWERS : "包含"
```