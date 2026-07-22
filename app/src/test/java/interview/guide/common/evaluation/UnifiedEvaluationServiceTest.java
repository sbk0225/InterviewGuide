package interview.guide.common.evaluation;

import interview.guide.common.config.RagSearchProperties;
import interview.guide.modules.knowledgebase.service.KnowledgeBaseVectorService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.ai.document.Document;

import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * UnifiedEvaluationService 评估阶段 RAG 增强测试
 *
 * <p>测试覆盖：
 * <ul>
 *   <li>buildEvaluationKnowledgeContext — 评估阶段知识库检索构建上下文</li>
 *   <li>检索成功、检索失败、知识库ID为空等场景</li>
 * </ul>
 */
@ExtendWith(MockitoExtension.class)
@DisplayName("UnifiedEvaluationService 评估 RAG 增强测试")
class UnifiedEvaluationServiceTest {

    @Mock
    private KnowledgeBaseVectorService knowledgeBaseVectorService;

    @Mock
    private RagSearchProperties ragSearchProperties;

    private UnifiedEvaluationService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(UnifiedEvaluationService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));

        setField("knowledgeBaseVectorService", knowledgeBaseVectorService);
        setField("ragSearchProperties", ragSearchProperties);

        lenient().when(ragSearchProperties.getTopK()).thenReturn(5);
        lenient().when(ragSearchProperties.getSimilarityThreshold()).thenReturn(0.0);
    }

    private void setField(String fieldName, Object value) throws Exception {
        Field field = UnifiedEvaluationService.class.getDeclaredField(fieldName);
        field.setAccessible(true);
        field.set(service, value);
    }

    /**
     * 通过反射调用私有方法 buildEvaluationKnowledgeContext
     */
    private String invokeBuildEvaluationKnowledgeContext(List<Long> knowledgeBaseIds,
                                                          List<QaRecord> qaRecords) throws Exception {
        Method method = UnifiedEvaluationService.class.getDeclaredMethod(
            "buildEvaluationKnowledgeContext",
            List.class, List.class
        );
        method.setAccessible(true);
        return (String) method.invoke(service, knowledgeBaseIds, qaRecords);
    }

    @Nested
    @DisplayName("评估 RAG 检索成功场景")
    class RetrievalSuccess {

        @Test
        @DisplayName("检索成功且结果非空 → 返回知识库参考上下文")
        void successWithResults() throws Exception {
            List<Document> mockDocs = List.of(
                new Document("Java 垃圾回收机制包括 Young GC 和 Full GC。"),
                new Document("CMS 和 G1 是常用的垃圾回收器。")
            );
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(5), eq(0.0)
            )).thenReturn(mockDocs);

            List<QaRecord> qaRecords = List.of(
                new QaRecord(0, "请解释 Java 垃圾回收机制", "Java", "答案内容")
            );

            String context = invokeBuildEvaluationKnowledgeContext(List.of(1L), qaRecords);

            assertNotNull(context);
            assertTrue(context.contains("知识库参考信息（评估用）"));
            assertTrue(context.contains("Java 垃圾回收机制"));
            assertTrue(context.contains("CMS 和 G1"));
        }

        @Test
        @DisplayName("检索结果为空 → 返回空字符串")
        void emptyResults() throws Exception {
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(5), eq(0.0)
            )).thenReturn(List.of());

            List<QaRecord> qaRecords = List.of(
                new QaRecord(0, "Java 基础", "Java", "答案")
            );

            String context = invokeBuildEvaluationKnowledgeContext(List.of(1L), qaRecords);

            assertNotNull(context);
            assertTrue(context.isEmpty());
        }
    }

    @Nested
    @DisplayName("评估 RAG 降级场景")
    class DegradationScenarios {

        @Test
        @DisplayName("检索失败抛异常 → 静默降级，返回空字符串")
        void retrievalThrowsException() throws Exception {
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            )).thenThrow(new RuntimeException("检索超时"));

            List<QaRecord> qaRecords = List.of(
                new QaRecord(0, "Java 并发", "Java", "答案")
            );

            String context = invokeBuildEvaluationKnowledgeContext(List.of(1L), qaRecords);

            assertNotNull(context);
            assertTrue(context.isEmpty());
        }

        @Test
        @DisplayName("knowledgeBaseIds 为空 → 不检索，返回空字符串")
        void emptyKnowledgeBaseIds() throws Exception {
            List<QaRecord> qaRecords = List.of(
                new QaRecord(0, "Java", "Java", "答案")
            );

            String context = invokeBuildEvaluationKnowledgeContext(List.of(), qaRecords);

            assertNotNull(context);
            assertTrue(context.isEmpty());
            verify(knowledgeBaseVectorService, never()).similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            );
        }

        @Test
        @DisplayName("knowledgeBaseIds 为 null → 不检索，返回空字符串")
        void nullKnowledgeBaseIds() throws Exception {
            List<QaRecord> qaRecords = List.of(
                new QaRecord(0, "Java", "Java", "答案")
            );

            String context = invokeBuildEvaluationKnowledgeContext(null, qaRecords);

            assertNotNull(context);
            assertTrue(context.isEmpty());
            verify(knowledgeBaseVectorService, never()).similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            );
        }
    }
}