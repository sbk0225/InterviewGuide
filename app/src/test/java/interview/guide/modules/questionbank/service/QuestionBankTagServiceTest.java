package interview.guide.modules.questionbank.service;

import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.entity.QuestionBankTagEntity;
import interview.guide.modules.questionbank.model.QuestionBankTagDTO;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import interview.guide.modules.questionbank.repository.QuestionBankTagRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;

import java.lang.reflect.Field;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@DisplayName("QuestionBankTagService 单元测试")
class QuestionBankTagServiceTest {

    @Mock
    private QuestionBankTagRepository tagRepository;

    @Mock
    private QuestionBankRepository questionBankRepository;

    private QuestionBankTagService service;

    @BeforeEach
    void setUp() throws Exception {
        service = mock(QuestionBankTagService.class, withSettings()
            .defaultAnswer(CALLS_REAL_METHODS));
        setField("tagRepository", tagRepository);
        setField("questionBankRepository", questionBankRepository);
    }

    private void setField(String name, Object value) throws Exception {
        Field f = QuestionBankTagService.class.getDeclaredField(name);
        f.setAccessible(true);
        f.set(service, value);
    }

    private QuestionBankTagEntity createEntity(Long id, Long userId, String name, boolean isPreset) {
        QuestionBankTagEntity e = new QuestionBankTagEntity();
        e.setId(id);
        e.setUserId(userId);
        e.setName(name);
        e.setIsPreset(isPreset);
        e.setCreatedAt(LocalDateTime.now());
        return e;
    }

    @Nested
    @DisplayName("listTags 方法")
    class ListTags {

        @Test
        @DisplayName("主流程：返回用户标签和预设标签")
        void shouldListUserAndPresetTags() {
            when(tagRepository.findByUserIdAndIsPresetFalse(1L))
                .thenReturn(List.of(createEntity(1L, 1L, "Java", false)));
            when(tagRepository.findByIsPresetTrue())
                .thenReturn(List.of(createEntity(2L, 0L, "待复习", true)));

            List<QuestionBankTagDTO> result = service.listTags(1L);

            assertEquals(2, result.size());
            verify(tagRepository, times(1)).findByUserIdAndIsPresetFalse(1L);
            verify(tagRepository, times(1)).findByIsPresetTrue();
        }
    }

    @Nested
    @DisplayName("createTag 方法")
    class CreateTag {

        @Test
        @DisplayName("主流程：创建成功")
        void shouldCreateSuccessfully() {
            when(tagRepository.existsByUserIdAndName(1L, "Java")).thenReturn(false);
            when(tagRepository.save(any(QuestionBankTagEntity.class)))
                .thenReturn(createEntity(1L, 1L, "Java", false));

            QuestionBankTagDTO dto = service.createTag(1L, "Java");

            assertEquals("Java", dto.name());
            assertEquals(0, dto.questionCount());
        }

        @Test
        @DisplayName("参数校验：空名称")
        void shouldThrowWhenNameEmpty() {
            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.createTag(1L, "  "));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("参数校验：名称超长")
        void shouldThrowWhenNameTooLong() {
            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.createTag(1L, "x".repeat(65)));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("异常：标签名重复")
        void shouldThrowWhenNameExists() {
            when(tagRepository.existsByUserIdAndName(1L, "Java")).thenReturn(true);

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.createTag(1L, "Java"));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("renameTag 方法")
    class RenameTag {

        @Test
        @DisplayName("主流程：重命名成功，同步更新题目标签")
        void shouldRenameAndSyncQuestions() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "Java", false)));
            Page<QuestionBankEntity> countPage = mock(Page.class);
            when(countPage.getTotalPages()).thenReturn(1);
            when(questionBankRepository.findByUserIdAndTag(anyLong(), anyString(), any(Pageable.class)))
                .thenReturn(countPage);

            QuestionBankTagDTO dto = service.renameTag(1L, 1L, "JVM");

            assertEquals("JVM", dto.name());
            verify(questionBankRepository).updateTagNameInQuestions(1L, "Java", "JVM");
        }

        @Test
        @DisplayName("异常：预设标签不可重命名")
        void shouldThrowWhenPreset() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "待复习", true)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.renameTag(1L, 1L, "新名"));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }

        @Test
        @DisplayName("异常：无权操作")
        void shouldThrowWhenForbidden() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 2L, "Java", false)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.renameTag(1L, 1L, "新名"));
            assertEquals(ErrorCode.FORBIDDEN.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("mergeTags 方法")
    class MergeTags {

        @Test
        @DisplayName("主流程：合并成功，源标签删除")
        void shouldMergeAndDeleteSource() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "Java", false)));
            when(tagRepository.findById(2L)).thenReturn(Optional.of(createEntity(2L, 1L, "Spring", false)));

            service.mergeTags(1L, 1L, 2L);

            verify(questionBankRepository).updateTagNameInQuestions(1L, "Java", "Spring");
            verify(tagRepository).delete(any(QuestionBankTagEntity.class));
        }

        @Test
        @DisplayName("异常：源和目标相同")
        void shouldThrowWhenSameTag() {
            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.mergeTags(1L, 1L, 1L));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }
    }

    @Nested
    @DisplayName("deleteTag 方法")
    class DeleteTag {

        @Test
        @DisplayName("主流程：删除成功，同步清除题目标签")
        void shouldDeleteAndSyncQuestions() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "Java", false)));

            service.deleteTag(1L, 1L);

            verify(questionBankRepository).removeTagFromQuestions(1L, "Java");
            verify(tagRepository).delete(any(QuestionBankTagEntity.class));
        }

        @Test
        @DisplayName("异常：预设标签不可删除")
        void shouldThrowWhenPreset() {
            when(tagRepository.findById(1L)).thenReturn(Optional.of(createEntity(1L, 1L, "待复习", true)));

            BusinessException ex = assertThrows(BusinessException.class,
                () -> service.deleteTag(1L, 1L));
            assertEquals(ErrorCode.BAD_REQUEST.getCode(), ex.getCode());
        }
    }

    private QuestionBankEntity createQuestion(List<String> tags) {
        QuestionBankEntity q = new QuestionBankEntity();
        q.setId(1L);
        q.setUserId(1L);
        q.setTags(tags);
        return q;
    }

    @Nested
    @DisplayName("addTagToQuestion 方法")
    class AddTagToQuestion {

        @Test
        @DisplayName("主流程：添加标签成功")
        void shouldAddTagSuccessfully() {
            when(questionBankRepository.findById(1L))
                .thenReturn(Optional.of(createQuestion(new java.util.ArrayList<>(List.of("Java")))));
            when(tagRepository.existsByUserIdAndName(1L, "Spring")).thenReturn(true);

            service.addTagToQuestion(1L, 1L, "Spring");

            verify(questionBankRepository).save(any(QuestionBankEntity.class));
        }

        @Test
        @DisplayName("幂等：重复添加不报错")
        void shouldBeIdempotent() {
            when(questionBankRepository.findById(1L))
                .thenReturn(Optional.of(createQuestion(new java.util.ArrayList<>(List.of("Java")))));
            when(tagRepository.existsByUserIdAndName(1L, "Java")).thenReturn(true);

            service.addTagToQuestion(1L, 1L, "Java");

            verify(questionBankRepository, never()).save(any(QuestionBankEntity.class));
        }
    }

    @Nested
    @DisplayName("removeTagFromQuestion 方法")
    class RemoveTagFromQuestion {

        @Test
        @DisplayName("主流程：移除标签成功")
        void shouldRemoveTagSuccessfully() {
            when(questionBankRepository.findById(1L))
                .thenReturn(Optional.of(createQuestion(new java.util.ArrayList<>(List.of("Java", "Spring")))));

            service.removeTagFromQuestion(1L, 1L, "Java");

            verify(questionBankRepository).save(any(QuestionBankEntity.class));
        }
    }
}
