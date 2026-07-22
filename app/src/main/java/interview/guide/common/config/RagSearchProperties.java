package interview.guide.common.config;

import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

/**
 * RAG 知识库检索参数配置
 * 可在 application.yml 中以 app.rag.search 前缀覆盖
 */
@Component
@ConfigurationProperties(prefix = "app.rag.search")
public class RagSearchProperties {

    /**
     * 检索返回的最大文档数
     */
    private int topK = 5;

    /**
     * 相似度阈值（0.0 ~ 1.0），低于此值的文档将被过滤
     */
    private double similarityThreshold = 0.5;

    /**
     * 检索超时时间（毫秒）
     */
    private long timeoutMs = 5000;

    public int getTopK() {
        return topK;
    }

    public void setTopK(int topK) {
        this.topK = topK;
    }

    public double getSimilarityThreshold() {
        return similarityThreshold;
    }

    public void setSimilarityThreshold(double similarityThreshold) {
        this.similarityThreshold = similarityThreshold;
    }

    public long getTimeoutMs() {
        return timeoutMs;
    }

    public void setTimeoutMs(long timeoutMs) {
        this.timeoutMs = timeoutMs;
    }
}