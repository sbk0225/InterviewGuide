package interview.guide.modules.interview.service;

import interview.guide.infrastructure.redis.InterviewSessionCache;
import interview.guide.modules.interview.model.CreateInterviewRequest;
import interview.guide.modules.interview.model.InterviewQuestionDTO;
import interview.guide.modules.interview.model.InterviewSessionDTO;
import tools.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.lang.reflect.Field;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("InterviewSessionService.createSession 出题模式路由 单元测试")
class InterviewSessionServiceCreateSessionRoutingTest {

    @Mock
    private InterviewQuestionService questionService;

    @Mock
    private InterviewPersistenceService persistenceService;

    @Mock
    private InterviewSessionCache sessionCache;

    @Mock
    private ObjectMapper objectMapper;

    private InterviewSessionService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(InterviewSessionService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));
        setField("questionService", questionService);
        setField("persistenceService", persistenceService);
        setField("sessionCache", sessionCache);
        setField("objectMapper", objectMapper);
        when(persistenceService.getHistoricalQuestions(any(), any())).thenReturn(List.of());
    }

    private void setField(String name, Object value) throws Exception {
        Field f = InterviewSessionService.class.getDeclaredField(name);
        f.setAccessible(true);
        f.set(service, value);
    }

    private InterviewQuestionDTO sampleQuestion() {
        return InterviewQuestionDTO.create(0, "Q?", "GENERAL", "Java");
    }

    private CreateInterviewRequest request(String questionMode, Integer hybridRatio) {
        return new CreateInterviewRequest(
            null, 3, null, null, "llm", "java-backend", "mid",
            null, null, null, questionMode, hybridRatio);
    }

    @Nested
    @DisplayName("出题模式路由")
    class Routing {

        @Test
        @DisplayName("from_bank：调用 generateQuestionsFromBank")
        void shouldRouteToFromBank() {
            when(questionService.generateQuestionsFromBank(
                anyLong(), eq("java-backend"), eq("mid"), eq(3), isNull(), isNull()))
                .thenReturn(List.of(sampleQuestion()));

            InterviewSessionDTO result = service.createSession(request("from_bank", 50));

            assertNotNull(result);
            assertEquals(1, result.questions().size());
            verify(questionService).generateQuestionsFromBank(
                anyLong(), eq("java-backend"), eq("mid"), eq(3), isNull(), isNull());
        }

        @Test
        @DisplayName("hybrid：调用 generateHybridQuestions")
        void shouldRouteToHybrid() {
            when(questionService.generateHybridQuestions(
                anyLong(), any(), any(), any(), any(), anyInt(), any(), any(), any(), any(), anyInt()))
                .thenReturn(List.of(sampleQuestion()));

            InterviewSessionDTO result = service.createSession(request("hybrid", 50));

            assertNotNull(result);
            assertEquals(1, result.questions().size());
            verify(questionService).generateHybridQuestions(
                anyLong(), any(), any(), any(), any(), anyInt(), any(), any(), any(), any(), anyInt());
        }

        @Test
        @DisplayName("默认/llm_only：调用 generateQuestionsBySkill")
        void shouldRouteToLlmByDefault() {
            when(questionService.generateQuestionsBySkill(
                any(), any(), any(), any(), anyInt(), any(), any(), any(), any()))
                .thenReturn(List.of(sampleQuestion()));

            InterviewSessionDTO result = service.createSession(request(null, null));

            assertNotNull(result);
            assertEquals(1, result.questions().size());
            verify(questionService).generateQuestionsBySkill(
                any(), any(), any(), any(), anyInt(), any(), any(), any(), any());
        }
    }
}
