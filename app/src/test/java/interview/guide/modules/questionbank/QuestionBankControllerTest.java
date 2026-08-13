package interview.guide.modules.questionbank;

import interview.guide.common.result.Result;
import interview.guide.modules.questionbank.model.CollectQuestionRequest;
import interview.guide.modules.questionbank.model.QuestionBankDTO;
import interview.guide.modules.questionbank.model.QuestionBankTagDTO;
import interview.guide.modules.questionbank.model.TagActionRequest;
import interview.guide.modules.questionbank.model.UpdateNoteRequest;
import interview.guide.modules.questionbank.service.QuestionBankNoteService;
import interview.guide.modules.questionbank.service.QuestionBankService;
import interview.guide.modules.questionbank.service.QuestionBankTagService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageImpl;

import java.time.LocalDateTime;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("QuestionBankController 单元测试")
class QuestionBankControllerTest {

    @Mock
    private QuestionBankService questionBankService;

    @Mock
    private QuestionBankTagService questionBankTagService;

    @Mock
    private QuestionBankNoteService questionBankNoteService;

    @InjectMocks
    private QuestionBankController controller;

    private QuestionBankDTO sampleDto() {
        return new QuestionBankDTO(1L, 0L, "s1", 0, "Q?", "GENERAL", "Java",
            85, "fb", List.of("Java"), "note", LocalDateTime.now(), LocalDateTime.now());
    }

    private QuestionBankTagDTO sampleTagDto() {
        return new QuestionBankTagDTO(1L, 0L, "Java", false, 2, LocalDateTime.now());
    }

    @Nested
    @DisplayName("收藏管理接口")
    class CollectEndpoints {

        @Test
        @DisplayName("POST /collect — 收藏题目")
        void shouldCollectQuestion() {
            CollectQuestionRequest request = new CollectQuestionRequest("s1", 0, List.of("Java"), "note");
            when(questionBankService.collectQuestion(0L, "s1", 0, List.of("Java"), "note"))
                .thenReturn(sampleDto());

            Result<QuestionBankDTO> result = controller.collectQuestion(request);

            assertNotNull(result.getData());
            assertEquals(1L, result.getData().id());
            verify(questionBankService).collectQuestion(0L, "s1", 0, List.of("Java"), "note");
        }

        @Test
        @DisplayName("DELETE /{id} — 取消收藏")
        void shouldUncollectQuestion() {
            Result<Void> result = controller.uncollectQuestion(1L);

            assertNotNull(result);
            verify(questionBankService).uncollectQuestion(0L, 1L);
        }

        @Test
        @DisplayName("GET / — 分页查询")
        void shouldListQuestions() {
            Page<QuestionBankDTO> page = new PageImpl<>(List.of(sampleDto()));
            when(questionBankService.listQuestions(0L, 0, 20, null, null, null, null))
                .thenReturn(page);

            Result<Page<QuestionBankDTO>> result =
                controller.listQuestions(0, 20, null, null, null, null);

            assertEquals(1, result.getData().getTotalElements());
        }

        @Test
        @DisplayName("GET /{id} — 获取详情")
        void shouldGetDetail() {
            when(questionBankService.getQuestionDetail(0L, 1L)).thenReturn(sampleDto());

            Result<QuestionBankDTO> result = controller.getQuestionDetail(1L);

            assertEquals(1L, result.getData().id());
        }

        @Test
        @DisplayName("GET /by-session — 按会话查询")
        void shouldGetBySession() {
            when(questionBankService.getQuestionBySession(0L, "s1", 0)).thenReturn(sampleDto());

            Result<QuestionBankDTO> result = controller.getQuestionBySession("s1", 0);

            assertEquals("s1", result.getData().sessionId());
        }

        @Test
        @DisplayName("DELETE /by-session/{sessionId} — 按会话删除")
        void shouldDeleteBySession() {
            Result<Void> result = controller.deleteBySessionId("s1");

            assertNotNull(result);
            verify(questionBankService).deleteBySessionId("s1");
        }
    }

    @Nested
    @DisplayName("笔记管理接口")
    class NoteEndpoints {

        @Test
        @DisplayName("PUT /{id}/note — 更新笔记")
        void shouldUpdateNote() {
            when(questionBankNoteService.updateNote(0L, 1L, "new")).thenReturn(sampleDto());

            Result<QuestionBankDTO> result =
                controller.updateNote(1L, new UpdateNoteRequest("new"));

            assertEquals(1L, result.getData().id());
            verify(questionBankNoteService).updateNote(0L, 1L, "new");
        }

        @Test
        @DisplayName("DELETE /{id}/note — 删除笔记")
        void shouldDeleteNote() {
            Result<Void> result = controller.deleteNote(1L);

            assertNotNull(result);
            verify(questionBankNoteService).deleteNote(0L, 1L);
        }
    }

    @Nested
    @DisplayName("标签管理接口")
    class TagEndpoints {

        @Test
        @DisplayName("GET /tags — 获取标签列表")
        void shouldListTags() {
            when(questionBankTagService.listTags(0L)).thenReturn(List.of(sampleTagDto()));

            Result<List<QuestionBankTagDTO>> result = controller.listTags();

            assertEquals(1, result.getData().size());
        }

        @Test
        @DisplayName("POST /tags — 创建标签")
        void shouldCreateTag() {
            when(questionBankTagService.createTag(0L, "Java")).thenReturn(sampleTagDto());

            Result<QuestionBankTagDTO> result = controller.createTag(new TagActionRequest("Java", null));

            assertEquals("Java", result.getData().name());
        }

        @Test
        @DisplayName("PUT /tags/{id} — 重命名标签")
        void shouldRenameTag() {
            when(questionBankTagService.renameTag(0L, 1L, "JVM")).thenReturn(sampleTagDto());

            Result<QuestionBankTagDTO> result = controller.renameTag(1L, new TagActionRequest("JVM", null));

            assertEquals("Java", result.getData().name());
            verify(questionBankTagService).renameTag(0L, 1L, "JVM");
        }

        @Test
        @DisplayName("POST /tags/merge — 合并标签")
        void shouldMergeTags() {
            Result<Void> result = controller.mergeTags(
                new QuestionBankController.MergeTagsRequest(1L, 2L));

            assertNotNull(result);
            verify(questionBankTagService).mergeTags(0L, 1L, 2L);
        }

        @Test
        @DisplayName("DELETE /tags/{id} — 删除标签")
        void shouldDeleteTag() {
            Result<Void> result = controller.deleteTag(1L);

            assertNotNull(result);
            verify(questionBankTagService).deleteTag(0L, 1L);
        }

        @Test
        @DisplayName("POST /{id}/tags — 添加题目标签")
        void shouldAddTagToQuestion() {
            Result<Void> result = controller.addTagToQuestion(1L, new TagActionRequest(null, "Java"));

            assertNotNull(result);
            verify(questionBankTagService).addTagToQuestion(0L, 1L, "Java");
        }

        @Test
        @DisplayName("DELETE /{id}/tags/{tagName} — 移除题目标签")
        void shouldRemoveTagFromQuestion() {
            Result<Void> result = controller.removeTagFromQuestion(1L, "Java");

            assertNotNull(result);
            verify(questionBankTagService).removeTagFromQuestion(0L, 1L, "Java");
        }
    }
}
