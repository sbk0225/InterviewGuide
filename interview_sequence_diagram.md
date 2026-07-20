```mermaid
sequenceDiagram
    participant Client as 前端
    participant Controller as InterviewController
    participant SessionService as InterviewSessionService
    participant QuestionService as InterviewQuestionService
    participant EvalService as AnswerEvaluationService
    participant Persistence as InterviewPersistenceService
    participant Cache as InterviewSessionCache
    participant LLM as LlmProviderRegistry
    participant Producer as EvaluateStreamProducer
    participant Stream as Redis Stream
    participant Consumer as EvaluateStreamConsumer

    Note over Client,Stream: 创建面试会话流程
    Client->>Controller: POST /api/interview/sessions
    Controller->>SessionService: createSession(request)
    SessionService->>Persistence: getHistoricalQuestions(skillId, resumeId)
    Persistence-->>SessionService: List<HistoricalQuestion>
    
    SessionService->>QuestionService: generateQuestionsBySkill(...)
    QuestionService->>LLM: getChatClient(provider)
    LLM-->>QuestionService: ChatClient
    
    alt 有简历：并行生成
        QuestionService->>QuestionService: generateResumeQuestions()
        QuestionService->>QuestionService: generateDirectionOnly()
    else 无简历：仅方向题
        QuestionService->>QuestionService: generateDirectionOnly()
    end
    
    QuestionService-->>SessionService: List<InterviewQuestionDTO>
    
    SessionService->>Cache: saveSession(sessionId, questions, ...)
    SessionService->>Persistence: saveSession(sessionId, questions, ...)
    SessionService-->>Controller: InterviewSessionDTO
    Controller-->>Client: Result<InterviewSessionDTO>

    Note over Client,Stream: 获取当前问题流程
    Client->>Controller: GET /api/interview/sessions/{sessionId}/question
    Controller->>SessionService: getCurrentQuestionResponse(sessionId)
    SessionService->>Cache: getSession(sessionId)
    
    alt 缓存命中
        Cache-->>SessionService: CachedSession
    else 缓存未命中
        Cache-->>SessionService: null
        SessionService->>Persistence: findBySessionId(sessionId)
        Persistence-->>SessionService: InterviewSessionEntity
        SessionService->>Cache: saveSession(...)
        Cache-->>SessionService: CachedSession
    end
    
    SessionService->>Cache: updateSessionStatus(IN_PROGRESS)
    SessionService-->>Controller: Map(question, completed)
    Controller-->>Client: Result<Map>

    Note over Client,Stream: 提交答案流程
    Client->>Controller: POST /api/interview/sessions/{sessionId}/answers
    Controller->>SessionService: submitAnswer(request)
    SessionService->>Cache: getSession(sessionId)
    Cache-->>SessionService: CachedSession
    
    SessionService->>Cache: updateQuestions(questions)
    SessionService->>Cache: updateCurrentIndex(newIndex)
    
    SessionService->>Persistence: saveAnswer(sessionId, index, answer)
    SessionService->>Persistence: updateCurrentQuestionIndex(...)
    
    alt 最后一题
        SessionService->>Cache: updateSessionStatus(COMPLETED)
        SessionService->>Persistence: updateEvaluateStatus(PENDING)
        SessionService->>Producer: sendEvaluateTask(sessionId)
        Producer->>Stream: XADD evaluate-stream * sessionId
    end
    
    SessionService-->>Controller: SubmitAnswerResponse
    Controller-->>Client: Result<SubmitAnswerResponse>

    Note over Client,Stream: 提前交卷流程
    Client->>Controller: POST /api/interview/sessions/{sessionId}/complete
    Controller->>SessionService: completeInterview(sessionId)
    SessionService->>Cache: updateSessionStatus(COMPLETED)
    SessionService->>Persistence: updateSessionStatus(COMPLETED)
    SessionService->>Persistence: updateEvaluateStatus(PENDING)
    SessionService->>Producer: sendEvaluateTask(sessionId)
    Producer->>Stream: XADD evaluate-stream * sessionId
    SessionService-->>Controller: void
    Controller-->>Client: Result<Void>

    Note over Stream,Consumer: 异步评估流程（Redis Stream 消费者）
    Consumer->>Stream: XREADGROUP GROUP consumer-eval COUNT 1
    Stream-->>Consumer: StreamMessage
    Consumer->>Consumer: parsePayload(sessionId)
    Consumer->>Persistence: updateEvaluateStatus(PROCESSING)
    Consumer->>Persistence: findBySessionIdWithResume(sessionId)
    Persistence-->>Consumer: InterviewSessionEntity
    Consumer->>Persistence: findAnswersBySessionId(sessionId)
    Persistence-->>Consumer: List<InterviewAnswerEntity>
    Consumer->>LLM: getChatClient(provider)
    LLM-->>Consumer: ChatClient
    Consumer->>EvalService: evaluateInterview(chatClient, sessionId, resumeText, questions)
    EvalService->>LLM: chatClient.prompt().execute()
    LLM-->>EvalService: AI响应
    EvalService-->>Consumer: InterviewReportDTO
    Consumer->>Persistence: saveReport(sessionId, report)
    Consumer->>Persistence: updateEvaluateStatus(COMPLETED)
    Consumer->>Stream: XACK evaluate-stream consumer-eval messageId
    
    alt 评估失败（最大重试3次）
        Consumer->>Persistence: updateEvaluateStatus(FAILED, error)
        Consumer->>Producer: retryMessage(sessionId, retryCount)
        Producer->>Stream: XADD evaluate-stream * sessionId retryCount
    end

    Note over Client,Stream: 生成面试报告流程
    Client->>Controller: GET /api/interview/sessions/{sessionId}/report
    Controller->>SessionService: generateReport(sessionId)
    SessionService->>Cache: getSession(sessionId)
    Cache-->>SessionService: CachedSession
    
    SessionService->>LLM: getChatClient(provider)
    LLM-->>SessionService: ChatClient
    
    SessionService->>EvalService: evaluateInterview(chatClient, sessionId, resume, questions)
    EvalService->>LLM: chatClient.prompt().execute()
    LLM-->>EvalService: AI响应
    EvalService-->>SessionService: InterviewReportDTO
    
    SessionService->>Cache: updateSessionStatus(EVALUATED)
    SessionService->>Persistence: saveReport(sessionId, report)
    SessionService-->>Controller: InterviewReportDTO
    Controller-->>Client: Result<InterviewReportDTO>
```