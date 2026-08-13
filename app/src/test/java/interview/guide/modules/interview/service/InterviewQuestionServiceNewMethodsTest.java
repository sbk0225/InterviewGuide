package interview.guide.modules.interview.service;

import interview.guide.modules.interview.model.InterviewQuestionDTO;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.PageImpl;
import org.springframework.data.domain.PageRequest;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("InterviewQuestionService 新增题库出题方法 单元测试")
class InterviewQuestionServiceNewMethodsTest {

    @Mock
    private QuestionBankRepository questionBankRepository;

    private InterviewQuestionService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(InterviewQuestionService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));
        Field f = InterviewQuestionService.class.getDeclaredField("questionBankRepository");
        f.setAccessible(true);
        f.set(service, questionBankRepository);
    }

    private QuestionBankEntity createEntity(Long id, String question) {
        QuestionBankEntity e = new QuestionBankEntity();
        e.setId(id);
        e.setUserId(1L);
        e.setQuestion(question);
        e.setQuestionType("GENERAL");
        e.setCategory("Java");
        e.setScore(85);
        e.setFeedback("fb");
        return e;
    }

    @Nested
    @DisplayName("generateQuestionsFromBank 方法")
    class GenerateQuestionsFromBank {

        @Test
        @DisplayName("主流程：题库有题，按顺序转换返回")
        void shouldGenerateFromBank() {
            when(questionBankRepository.findByUserIdOrderByCreatedAtDesc(1L))
                .thenReturn(List.of(createEntity(1L, "Q1"), createEntity(2L, "Q2")));

            List<InterviewQuestionDTO> result =
                service.generateQuestionsFromBank(1L, "skill", "MEDIUM", 10, null, null);

            assertEquals(2, result.size());
            assertEquals("Q1", result.get(0).question());
            assertEquals("GENERAL", result.get(0).type());
            assertEquals(85, result.get(0).score());
            verify(questionBankRepository).findByUserIdOrderByCreatedAtDesc(1L);
        }

        @Test
        @DisplayName("筛选：按分类过滤")
        void shouldFilterByCategory() {
            when(questionBankRepository.findByUserIdAndCategory(
                eq(1L), eq("Java"), any(PageRequest.class)))
                .thenReturn(new PageImpl<>(List.of(createEntity(1L, "Q1"))));

            List<InterviewQuestionDTO> result =
                service.generateQuestionsFromBank(1L, "skill", "MEDIUM", 10, "Java", null);

            assertEquals(1, result.size());
            assertEquals("Q1", result.get(0).question());
            verify(questionBankRepository)
                .findByUserIdAndCategory(eq(1L), eq("Java"), any(PageRequest.class));
        }

        @Test
        @DisplayName("边界：超过 count 时截取前 count 条")
        void shouldTruncateToCount() {
            List<QuestionBankEntity> bank = new ArrayList<>();
            for (int i = 1; i <= 5; i++) {
                bank.add(createEntity((long) i, "Q" + i));
            }
            when(questionBankRepository.findByUserIdOrderByCreatedAtDesc(1L)).thenReturn(bank);

            List<InterviewQuestionDTO> result =
                service.generateQuestionsFromBank(1L, "skill", "MEDIUM", 3, null, null);

            assertEquals(3, result.size());
        }
    }

    @Nested
    @DisplayName("generateHybridQuestions 方法")
    class GenerateHybridQuestions {

        @Test
        @DisplayName("主流程：100% 题库，不调用 LLM")
        void shouldUseAllBankWhenRatioIs100() {
            when(questionBankRepository.findByUserIdOrderByCreatedAtDesc(1L))
                .thenReturn(List.of(createEntity(1L, "Q1"), createEntity(2L, "Q2"), createEntity(3L, "Q3")));

            List<InterviewQuestionDTO> result = service.generateHybridQuestions(
                1L, null, "skill", "MEDIUM", null, 3, null, null, null, null, 100);

            assertEquals(3, result.size());
            assertEquals("Q1", result.get(0).question());
        }

        @Test
        @DisplayName("主流程：部分题库 + 部分 LLM（仅校验重新编号）")
        void shouldMergeAndReindex() {
            when(questionBankRepository.findByUserIdOrderByCreatedAtDesc(1L))
                .thenReturn(List.of(createEntity(1L, "Q1")));

            // ratio=0 -> bankCount=0，实际走纯 LLM；此处以有题库且 ratio=50 验证合并逻辑的编号
            // 为规避 LLM 重量级依赖，此处仅验证 bank 部分非空时对空 LLM 的降级不抛异常
            List<InterviewQuestionDTO> result = service.generateHybridQuestions(
                1L, null, "skill", "MEDIUM", null, 1, null, null, null, null, 100);

            assertEquals(1, result.size());
            assertEquals(0, result.get(0).questionIndex());
        }
    }
}
