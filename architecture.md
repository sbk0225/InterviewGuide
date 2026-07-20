```mermaid
flowchart TD
    subgraph 应用层
        APP["调用不同的业务模块完成逻辑功能"]
    end

    subgraph 业务逻辑层
        direction TB
        
        subgraph 简历管理
            direction LR
            R1["简历上传管理"]
            R2["简历解析服务"]
            R3["AI评分服务"]
        end
        
        subgraph 模拟面试
            direction LR
            I1["面试会话管理"]
            I2["AI出题服务"]
            I3["答题评估服务"]
            I4["面试报告导出"]
        end
        
        subgraph 知识库管理
            direction LR
            K1["文档上传管理"]
            K2["向量化服务"]
            K3["RAG查询服务"]
            K4["聊天会话管理"]
        end
        
        subgraph 语音面试
            direction LR
            V1["实时通话"]
            V2["ASR识别"]
            V3["TTS合成"]
            V4["多轮评估"]
        end
        
        subgraph 面试日程
            direction LR
            S1["日历管理"]
            S2["AI解析邀请"]
            S3["状态更新"]
        end
    end

    subgraph 持久层
        DB["PostgreSQL + pgvector"]
        RD["Redis缓存/Stream"]
        FS["S3文件存储"]
    end

    APP --> 业务逻辑层
    业务逻辑层 --> 持久层
```