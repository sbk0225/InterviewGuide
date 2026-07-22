package interview.guide.modules.interview.service;

import interview.guide.modules.interview.model.InterviewSessionKnowledgeBaseEntity;
import interview.guide.modules.interview.repository.InterviewAnswerRepository;
import interview.guide.modules.interview.repository.InterviewSessionKnowledgeBaseRepository;
import interview.guide.modules.interview.repository.InterviewSessionRepository;
import interview.guide.modules.resume.repository.ResumeRepository;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Captor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import tools.jackson.databind.ObjectMapper;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

/**
 * InterviewPersistenceService 知识库关联写入测试
 *
 * <p>测试覆盖：
 * <ul>
 *   <li>knowledgeBaseIds 非空时正确写入关联表</li>
 *   <li>knowledgeBaseIds 为空时不写入关联表</li>
 * </ul>
 */
@ExtendWith(MockitoExtension.class)
@DisplayName("InterviewPersistenceService 知识库关联测试")
class InterviewPersistenceServiceTest {

    @Mock
    private InterviewSessionRepository sessionRepository;

    @Mock
    private InterviewAnswerRepository answerRepository;

    @Mock
    private InterviewSessionKnowledgeBaseRepository knowledgeBaseRepository;

    @Mock
    private ResumeRepository resumeRepository;

    @Mock
    private ObjectMapper objectMapper;

    @InjectMocks
    private InterviewPersistenceService persistenceService;

    @Captor
    private ArgumentCaptor<List<InterviewSessionKnowledgeBaseEntity>> knowledgeBaseEntityCaptor;

    @Nested
    @DisplayName("saveSession — 知识库关联写入")
    class SaveSessionKnowledgeBase {

        @Test
        @DisplayName("knowledgeBaseIds 非空时正确写入关联表")
        void writesKnowledgeBaseAssociations() {
            when(objectMapper.writeValueAsString(any())).thenReturn("[1,2,3]");

            persistenceService.saveSession(
                "session-123", null, 5, List.of(), "dashscope",
                "java", "mid", List.of(1L, 2L, 3L)
            );

            verify(knowledgeBaseRepository).saveAll(knowledgeBaseEntityCaptor.capture());
            List<InterviewSessionKnowledgeBaseEntity> entities = knowledgeBaseEntityCaptor.getValue();

            assertNotNull(entities);
            assertEquals(3, entities.size());
            assertTrue(entities.stream().anyMatch(e -> e.getKnowledgeBaseId().equals(1L)));
            assertTrue(entities.stream().anyMatch(e -> e.getKnowledgeBaseId().equals(2L)));
            assertTrue(entities.stream().anyMatch(e -> e.getKnowledgeBaseId().equals(3L)));
            entities.forEach(e -> assertEquals("session-123", e.getSessionId()));
        }

        @Test
        @DisplayName("knowledgeBaseIds 为空时不写入关联表")
        void doesNotWriteWhenEmpty() {
            persistenceService.saveSession(
                "session-456", null, 5, List.of(), "dashscope",
                "java", "mid", List.of()
            );

            verify(knowledgeBaseRepository, never()).saveAll(any());
        }

        @Test
        @DisplayName("knowledgeBaseIds 为 null 时不写入关联表")
        void doesNotWriteWhenNull() {
            persistenceService.saveSession(
                "session-789", null, 5, List.of(), "dashscope",
                "java", "mid", null
            );

            verify(knowledgeBaseRepository, never()).saveAll(any());
        }
    }
}