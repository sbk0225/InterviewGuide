```mermaid
graph TD
    SYS["基于Spring Boot的AI面试平台"]
    
    RESUME["简历管理"]
    INTERVIEW["模拟面试"]
    KNOWLEDGE["知识库管理"]
    SCHEDULE["面试日程"]
    VOICE["语音面试"]
    PROVIDER["LLM Provider管理"]
    
    R1["简历上传管理"]
    R2["简历解析服务"]
    R3["AI评分服务"]
    R4["简历历史查询"]
    R5["简历去重删除"]
    
    I1["面试会话管理"]
    I2["AI出题服务"]
    I3["答题评估服务"]
    I4["面试报告导出"]
    I5["面试历史记录"]
    
    K1["文档上传管理"]
    K2["文档解析服务"]
    K3["向量化服务"]
    K4["RAG查询服务"]
    K5["聊天会话管理"]
    
    S1["日程日历管理"]
    S2["AI解析邀请"]
    S3["状态自动更新"]
    
    V1["WebSocket实时通话"]
    V2["ASR语音识别"]
    V3["TTS语音合成"]
    V4["多轮评估服务"]
    
    P1["Provider注册"]
    P2["配置管理"]
    P3["API密钥加密"]
    
    SYS --- RESUME
    SYS --- INTERVIEW
    SYS --- KNOWLEDGE
    SYS --- SCHEDULE
    SYS --- VOICE
    SYS --- PROVIDER
    
    RESUME --- R1
    RESUME --- R2
    RESUME --- R3
    RESUME --- R4
    RESUME --- R5
    
    INTERVIEW --- I1
    INTERVIEW --- I2
    INTERVIEW --- I3
    INTERVIEW --- I4
    INTERVIEW --- I5
    
    KNOWLEDGE --- K1
    KNOWLEDGE --- K2
    KNOWLEDGE --- K3
    KNOWLEDGE --- K4
    KNOWLEDGE --- K5
    
    SCHEDULE --- S1
    SCHEDULE --- S2
    SCHEDULE --- S3
    
    VOICE --- V1
    VOICE --- V2
    VOICE --- V3
    VOICE --- V4
    
    PROVIDER --- P1
    PROVIDER --- P2
    PROVIDER --- P3
```