package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.interview.model.InterviewQuestionDTO;
import interview.guide.modules.interview.model.InterviewSessionDTO;
import interview.guide.modules.interview.service.InterviewPersistenceService;
import interview.guide.modules.interview.service.InterviewSessionService;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.model.QuestionBankDTO;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.jpa.domain.Specification;

import java.lang.reflect.Field;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("QuestionBankService 单元测试")
class QuestionBankServiceTest {

    @Mock
    private QuestionBankRepository questionBankRepository;

    @Mock
    private InterviewSessionService interviewSessionService;

    @Mock
    private InterviewPersistenceService persistenceService;

    private QuestionBankService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(QuestionBankService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));
        setField("questionBankRepository", questionBankRepository);
        setField("interviewSessionService", interviewSessionService);
        setField("persistenceService", persistenceService);
    }

    private void setField(String name, Object value) throws Exception {
        Field f = QuestionBankService.class.getDeclaredField(name);
        f.setAccessible(true);
        f.set(service, value);
    }

    private QuestionBankEntity createEntity(Long id, Long userId, String sessionId, int questionIndex) {
        QuestionBankEntity e = new QuestionBankEntity();
        e.setId(id);
        e.setUserId(userId);
        e.setSessionId(sessionId);
        e.setQuestionIndex(questionIndex);
        e.setQuestion("Test question?");
        e.setQuestionMd5("abc123");
        e.setQuestionType("GENERAL");
        e.setCategory("Java");
        e.setScore(85);
        e.setFeedback("Good answer");
        e.setTags(List.of("Java", "Spring"));
        e.setNote("My note");
        e.setCreatedAt(LocalDateTime.now());
        e.setUpdatedAt(LocalDateTime.now());
        return e;
    }

    private InterviewSessionDTO createSession() {
        List<InterviewQuestionDTO> questions = List.of(new InterviewQuestionDTO(
            0, "Test question?", "GENERAL", "Java", null, null, 85,
            "Good answer", false, null, false));
        return new InterviewSessionDTO(
            "s1", null, 1, 0, questions,
            InterviewSessionDTO.SessionStatus.IN_PROGRESS, null, false);
    }

    @Nested
    @DisplayName("collectQuestion 方法")
    class CollectQuestion {

        @Test
        @DisplayName("主流程：收藏成功")
        void shouldCollectSuccessfully() {
            when(interviewSessionService.getSession("s1")).thenReturn(createSession());
            when(questionBankRepository.findByUserIdAndSessionIdAndQuestionMd5(
                anyLong(), anyString(), anyString())).thenReturn(Optional.empty());
            QuestionBankEntity saved = createEntity(1L, 1L, "s1", 0);
            when(questionBankRepository.save(any(QuestionBankEntity.class))).thenReturn(saved);

            QuestionBankDTO dto = service.collectQuestion(1L, "s1", 0, List.of("Java"), "note");

            assertNotNull(dto);
            assertEquals("s1", dto.sessionId());
            verify(questionBankRepository, times(1)).save(any(QuestionBankEntity.class));
        }

        @Test
        @DisplayName("参数校验：tags 超过上限")
        void shouldThrowWhenTagsExceedLimit() {
            when(interviewSessionService.getSession("s1")).thenReturn(createSession());
            List<String> tooMany = new java.util.ArrayList<>();
            for (int i = 0; i < 11; i++) {
                tooMany.add("tag" + i);
            }

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.collectQuestion(1L, "s1", 0, tooMany, null));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("参数校验：note 超过上限")
        void shouldThrowWhenNoteExceedsLimit() {
            when(interviewSessionService.getSession("s1")).thenReturn(createSession());
            String longNote = "n".repeat(10001);

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.collectQuestion(1L, "s1", 0, null, longNote));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("幂等：重复收藏时更新")
        void shouldUpdateOnDuplicate() {
            when(interviewSessionService.getSession("s1")).thenReturn(createSession());
            QuestionBankEntity existing = createEntity(1L, 1L, "s1", 0);
            when(questionBankRepository.findByUserIdAndSessionIdAndQuestionMd5(
                anyLong(), anyString(), anyString())).thenReturn(Optional.of(existing));
            when(questionBankRepository.save(any(QuestionBankEntity.class))).thenReturn(existing);

            QuestionBankDTO dto = service.collectQuestion(1L, "s1", 0, List.of("Java"), "updated");

            assertEquals("updated", dto.note());
            verify(questionBankRepository, times(1)).save(existing);
        }

        @Test
        @DisplayName("异常：session 不存在")
        void shouldThrowWhenSessionNotFound() {
            when(interviewSessionService.getSession("missing")).thenReturn(null);

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.collectQuestion(1L, "missing", 0, null, null));
            assertEquals(ErrorCode.INTERVIEW_SESSION_NOT_FOUND.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("uncollectQuestion 方法")
    class UncollectQuestion {

        @Test
        @DisplayName("主流程：取消收藏成功")
        void shouldUncollectSuccessfully() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "s1", 0)));

            service.uncollectQuestion(1L, 1L);

            verify(questionBankRepository, times(1)).delete(any(QuestionBankEntity.class));
        }

        @Test
        @DisplayName("异常：记录不存在")
        void shouldThrowWhenNotFound() {
            when(questionBankRepository.findById(99L)).thenReturn(Optional.empty());

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.uncollectQuestion(1L, 99L));
            assertEquals(ErrorCode.NOT_FOUND.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("异常：无权操作")
        void shouldThrowWhenForbidden() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 2L, "s1", 0)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.uncollectQuestion(1L, 1L));
            assertEquals(ErrorCode.FORBIDDEN.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("listQuestions 方法")
    class ListQuestions {

        @Test
        @DisplayName("主流程：分页查询成功")
        void shouldListSuccessfully() {
            Page<QuestionBankEntity> page = new PageImpl<>(
                List.of(createEntity(1L, 1L, "s1", 0)));
            when(questionBankRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(page);

            Page<QuestionBankDTO> result = service.listQuestions(1L, 0, 20, null, null, null, null);

            assertNotNull(result);
            assertEquals(1, result.getTotalElements());
        }

        @Test
        @DisplayName("筛选：按分类、标签、评分范围")
        void shouldFilterByCategoryAndTagsAndScore() {
            Page<QuestionBankEntity> page = new PageImpl<>(
                List.of(createEntity(1L, 1L, "s1", 0)));
            when(questionBankRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(page);

            Page<QuestionBankDTO> result = service.listQuestions(
                1L, 0, 20, "Java", List.of("Spring"), 80, 90);

            assertEquals(1, result.getTotalElements());
            verify(questionBankRepository, times(1))
                .findAll(any(Specification.class), any(PageRequest.class));
        }

        @Test
        @DisplayName("边界：size=0 时使用默认值")
        void shouldUseDefaultSizeWhenZero() {
            Page<QuestionBankEntity> page = new PageImpl<>(List.of());
            when(questionBankRepository.findAll(any(Specification.class), any(PageRequest.class)))
                .thenReturn(page);

            Page<QuestionBankDTO> result = service.listQuestions(1L, 0, 0, null, null, null, null);

            assertNotNull(result);
            assertEquals(0, result.getTotalElements());
        }
    }

    @Nested
    @DisplayName("getQuestionDetail 方法")
    class GetQuestionDetail {

        @Test
        @DisplayName("主流程：获取详情成功")
        void shouldGetDetailSuccessfully() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "s1", 0)));

            QuestionBankDTO dto = service.getQuestionDetail(1L, 1L);

            assertNotNull(dto);
            assertEquals(1L, dto.id());
        }

        @Test
        @DisplayName("异常：无权访问")
        void shouldThrowWhenForbidden() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 2L, "s1", 0)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.getQuestionDetail(1L, 1L));
            assertEquals(ErrorCode.FORBIDDEN.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("getQuestionBySession 方法")
    class GetQuestionBySession {

        @Test
        @DisplayName("主流程：查询成功")
        void shouldGetBySessionSuccessfully() {
            when(questionBankRepository.findByUserIdAndSessionIdAndQuestionIndex(1L, "s1", 0))
                .thenReturn(Optional.of(createEntity(1L, 1L, "s1", 0)));

            QuestionBankDTO dto = service.getQuestionBySession(1L, "s1", 0);

            assertNotNull(dto);
            assertEquals("s1", dto.sessionId());
        }

        @Test
        @DisplayName("边界：不存在时返回 null")
        void shouldReturnNullWhenNotFound() {
            when(questionBankRepository.findByUserIdAndSessionIdAndQuestionIndex(1L, "s1", 0))
                .thenReturn(Optional.empty());

            QuestionBankDTO dto = service.getQuestionBySession(1L, "s1", 0);

            assertNull(dto);
        }
    }

    @Nested
    @DisplayName("deleteBySessionId 方法")
    class DeleteBySessionId {

        @Test
        @DisplayName("主流程：删除成功")
        void shouldDeleteBySessionIdSuccessfully() {
            service.deleteBySessionId("s1");

            verify(questionBankRepository, times(1)).deleteBySessionId("s1");
        }
    }
}
