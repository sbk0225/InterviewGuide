package interview.guide.modules.interview.service;

import interview.guide.common.config.RagSearchProperties;
import interview.guide.modules.interview.skill.InterviewSkillService.SkillDTO;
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
 * InterviewQuestionService RAG 检索逻辑单元测试
 *
 * <p>测试覆盖：
 * <ul>
 *   <li>buildKnowledgeBaseContext — 知识库 RAG 检索构建上下文</li>
 *   <li>检索成功、检索为空、检索超时、知识库ID为空等场景</li>
 * </ul>
 */
@ExtendWith(MockitoExtension.class)
@DisplayName("InterviewQuestionService RAG 检索测试")
class InterviewQuestionServiceTest {

    @Mock
    private KnowledgeBaseVectorService knowledgeBaseVectorService;

    @Mock
    private RagSearchProperties ragSearchProperties;

    private InterviewQuestionService service;

    @BeforeEach
    void setUp() throws Exception {
        // 使用 mock + CALLS_REAL_METHODS 创建部分 mock，避免复杂构造函数
        service = mock(InterviewQuestionService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));

        // 反射注入依赖字段
        setField("knowledgeBaseVectorService", knowledgeBaseVectorService);
        setField("ragSearchProperties", ragSearchProperties);

        // 配置 mock 默认返回（使用 lenient 避免某些测试用例中未使用 stubbing 导致报错）
        lenient().when(ragSearchProperties.getTopK()).thenReturn(5);
        lenient().when(ragSearchProperties.getSimilarityThreshold()).thenReturn(0.0);
    }

    private void setField(String fieldName, Object value) throws Exception {
        Field field = InterviewQuestionService.class.getDeclaredField(fieldName);
        field.setAccessible(true);
        field.set(service, value);
    }

    /**
     * 通过反射调用私有方法 buildKnowledgeBaseContext
     */
    private String invokeBuildKnowledgeBaseContext(List<Long> knowledgeBaseIds,
                                                    String skillName,
                                                    String difficultyDesc,
                                                    int questionCount,
                                                    String resumeText) throws Exception {
        Method method = InterviewQuestionService.class.getDeclaredMethod(
            "buildKnowledgeBaseContext",
            List.class, SkillDTO.class, String.class, int.class, String.class
        );
        method.setAccessible(true);

        // 构造 SkillDTO 参数
        SkillDTO skillDto = skillName != null
            ? new SkillDTO("id", skillName, "", List.of(), false, null, null, null)
            : null;

        return (String) method.invoke(service, knowledgeBaseIds, skillDto, difficultyDesc, questionCount, resumeText);
    }

    @Nested
    @DisplayName("RAG 检索成功场景")
    class RetrievalSuccess {

        @Test
        @DisplayName("检索成功且结果非空 → 返回知识库上下文")
        void successWithResults() throws Exception {
            List<Document> mockDocs = List.of(
                new Document("Spring Boot 自动配置原理是基于条件注解 @ConditionalOnClass。"),
                new Document("Spring Boot 的核心注解是 @SpringBootApplication。")
            );
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(5), eq(0.0)
            )).thenReturn(mockDocs);

            String context = invokeBuildKnowledgeBaseContext(
                List.of(1L), "Spring Boot", "mid", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.contains("Spring Boot 自动配置"));
            assertTrue(context.contains("知识库参考信息"));
        }

        @Test
        @DisplayName("检索结果为空列表 → 返回空字符串")
        void emptyResults() throws Exception {
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(5), eq(0.0)
            )).thenReturn(List.of());

            String context = invokeBuildKnowledgeBaseContext(
                List.of(1L), "Java", "senior", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.isEmpty());
        }

        @Test
        @DisplayName("检索结果返回 null → 返回空字符串")
        void nullResults() throws Exception {
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(5), eq(0.0)
            )).thenReturn(null);

            String context = invokeBuildKnowledgeBaseContext(
                List.of(1L), "Java", "senior", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.isEmpty());
        }
    }

    @Nested
    @DisplayName("RAG 检索降级场景")
    class DegradationScenarios {

        @Test
        @DisplayName("检索抛出异常 → 降级返回空字符串")
        void retrievalThrowsException() throws Exception {
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            )).thenThrow(new RuntimeException("连接超时"));

            String context = invokeBuildKnowledgeBaseContext(
                List.of(1L), "Java", "mid", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.isEmpty());
        }

        @Test
        @DisplayName("knowledgeBaseIds 为空 → 不检索，直接返回空字符串")
        void emptyKnowledgeBaseIds() throws Exception {
            String context = invokeBuildKnowledgeBaseContext(
                List.of(), "Java", "mid", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.isEmpty());
            verify(knowledgeBaseVectorService, never()).similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            );
        }

        @Test
        @DisplayName("knowledgeBaseIds 为 null → 不检索，直接返回空字符串")
        void nullKnowledgeBaseIds() throws Exception {
            String context = invokeBuildKnowledgeBaseContext(
                null, "Java", "mid", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.isEmpty());
            verify(knowledgeBaseVectorService, never()).similaritySearch(
                anyString(), anyList(), anyInt(), anyDouble()
            );
        }
    }

    @Nested
    @DisplayName("RAG 配置参数")
    class ConfigurationParameters {

        @Test
        @DisplayName("使用配置的 topK 和 similarityThreshold 参数")
        void usesConfiguredParameters() throws Exception {
            when(ragSearchProperties.getTopK()).thenReturn(3);
            when(ragSearchProperties.getSimilarityThreshold()).thenReturn(0.5);

            List<Document> mockDocs = List.of(
                new Document("测试内容")
            );
            when(knowledgeBaseVectorService.similaritySearch(
                anyString(), eq(List.of(1L)), eq(3), eq(0.5)
            )).thenReturn(mockDocs);

            String context = invokeBuildKnowledgeBaseContext(
                List.of(1L), "Java", "mid", 5, ""
            );

            assertNotNull(context);
            assertTrue(context.contains("测试内容"));
        }
    }
}