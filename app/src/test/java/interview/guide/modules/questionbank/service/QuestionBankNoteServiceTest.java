package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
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

import java.lang.reflect.Field;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("QuestionBankNoteService 单元测试")
class QuestionBankNoteServiceTest {

    @Mock
    private QuestionBankRepository questionBankRepository;

    private QuestionBankNoteService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(QuestionBankNoteService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));
        Field f = QuestionBankNoteService.class.getDeclaredField("questionBankRepository");
        f.setAccessible(true);
        f.set(service, questionBankRepository);
    }

    private QuestionBankEntity createEntity(Long id, Long userId) {
        QuestionBankEntity e = new QuestionBankEntity();
        e.setId(id);
        e.setUserId(userId);
        e.setSessionId("s1");
        e.setQuestionIndex(0);
        e.setQuestion("Test question?");
        e.setQuestionMd5("abc123");
        e.setQuestionType("GENERAL");
        e.setCategory("Java");
        e.setTags(List.of("Java"));
        e.setNote("old note");
        e.setCreatedAt(LocalDateTime.now());
        e.setUpdatedAt(LocalDateTime.now());
        return e;
    }

    @Nested
    @DisplayName("updateNote 方法")
    class UpdateNote {

        @Test
        @DisplayName("主流程：更新笔记成功")
        void shouldUpdateNoteSuccessfully() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L)));
            when(questionBankRepository.save(any(QuestionBankEntity.class)))
                .thenReturn(createEntity(1L, 1L));

            QuestionBankDTO dto = service.updateNote(1L, 1L, "new note");

            assertNotNull(dto);
            verify(questionBankRepository, times(1)).save(any(QuestionBankEntity.class));
        }

        @Test
        @DisplayName("参数校验：note 超过长度上限")
        void shouldThrowWhenNoteTooLong() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L)));
            String longNote = "n".repeat(10001);

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.updateNote(1L, 1L, longNote));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("异常：记录不存在")
        void shouldThrowWhenNotFound() {
            when(questionBankRepository.findById(99L)).thenReturn(Optional.empty());

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.updateNote(1L, 99L, "note"));
            assertEquals(ErrorCode.NOT_FOUND.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("异常：无权操作")
        void shouldThrowWhenForbidden() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 2L)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.updateNote(1L, 1L, "note"));
            assertEquals(ErrorCode.FORBIDDEN.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("deleteNote 方法")
    class DeleteNote {

        @Test
        @DisplayName("主流程：删除笔记成功")
        void shouldDeleteNoteSuccessfully() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L)));

            service.deleteNote(1L, 1L);

            verify(questionBankRepository, times(1)).save(any(QuestionBankEntity.class));
        }

        @Test
        @DisplayName("异常：无权操作")
        void shouldThrowWhenForbidden() {
            when(questionBankRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 2L)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.deleteNote(1L, 1L));
            assertEquals(ErrorCode.FORBIDDEN.getCode(), ex.getCode());
        }
    }
}
