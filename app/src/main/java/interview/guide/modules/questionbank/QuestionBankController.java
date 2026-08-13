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
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * 题库控制器
 * 提供收藏题目、标签管理、笔记管理等功能
 */
@Slf4j
@RestController
@RequestMapping("/api/question-bank")
@RequiredArgsConstructor
@Tag(name = "题库管理", description = "收藏题目、标签管理、笔记管理")
public class QuestionBankController {

    /**
     * 原型阶段无登录体系，缺失用户标识时的默认用户 ID。
     * 与 {@code RateLimitAspect} 的 X-User-Id 回退机制保持一致。
     */
    private static final long DEFAULT_USER_ID = 0L;

    private final QuestionBankService questionBankService;
    private final QuestionBankTagService questionBankTagService;
    private final QuestionBankNoteService questionBankNoteService;

    // ==================== 收藏管理 ====================

    /**
     * 收藏题目
     */
    @PostMapping("/collect")
    public Result<QuestionBankDTO> collectQuestion(@RequestBody CollectQuestionRequest request) {
        log.info("收藏题目: sessionId={}, questionIndex={}", request.sessionId(), request.questionIndex());
        QuestionBankDTO dto = questionBankService.collectQuestion(
            currentUserId(), request.sessionId(), request.questionIndex(), request.tags(), request.note());
        return Result.success(dto);
    }

    /**
     * 取消收藏
     */
    @DeleteMapping("/{id}")
    public Result<Void> uncollectQuestion(@PathVariable Long id) {
        log.info("取消收藏: id={}", id);
        questionBankService.uncollectQuestion(currentUserId(), id);
        return Result.success();
    }

    /**
     * 分页查询收藏列表
     */
    @GetMapping
    public Result<Page<QuestionBankDTO>> listQuestions(
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) List<String> tags,
            @RequestParam(required = false) Integer scoreMin,
            @RequestParam(required = false) Integer scoreMax) {
        Page<QuestionBankDTO> result = questionBankService.listQuestions(
            currentUserId(), page, size, category, tags, scoreMin, scoreMax);
        return Result.success(result);
    }

    /**
     * 获取题目详情
     */
    @GetMapping("/{id}")
    public Result<QuestionBankDTO> getQuestionDetail(@PathVariable Long id) {
        QuestionBankDTO dto = questionBankService.getQuestionDetail(currentUserId(), id);
        return Result.success(dto);
    }

    /**
     * 按会话和题目索引查询收藏状态
     */
    @GetMapping("/by-session")
    public Result<QuestionBankDTO> getQuestionBySession(
            @RequestParam String sessionId,
            @RequestParam int questionIndex) {
        QuestionBankDTO dto = questionBankService.getQuestionBySession(currentUserId(), sessionId, questionIndex);
        return Result.success(dto);
    }

    /**
     * 按会话 ID 删除收藏（审计/清理）
     */
    @DeleteMapping("/by-session/{sessionId}")
    public Result<Void> deleteBySessionId(@PathVariable String sessionId) {
        log.info("按会话删除收藏: sessionId={}", sessionId);
        questionBankService.deleteBySessionId(sessionId);
        return Result.success();
    }

    // ==================== 笔记管理 ====================

    /**
     * 更新笔记
     */
    @PutMapping("/{id}/note")
    public Result<QuestionBankDTO> updateNote(@PathVariable Long id,
                                               @RequestBody UpdateNoteRequest request) {
        log.info("更新笔记: id={}", id);
        QuestionBankDTO dto = questionBankNoteService.updateNote(currentUserId(), id, request.note());
        return Result.success(dto);
    }

    /**
     * 删除笔记
     */
    @DeleteMapping("/{id}/note")
    public Result<Void> deleteNote(@PathVariable Long id) {
        log.info("删除笔记: id={}", id);
        questionBankNoteService.deleteNote(currentUserId(), id);
        return Result.success();
    }

    // ==================== 标签管理 ====================

    /**
     * 获取标签列表
     */
    @GetMapping("/tags")
    public Result<List<QuestionBankTagDTO>> listTags() {
        List<QuestionBankTagDTO> tags = questionBankTagService.listTags(currentUserId());
        return Result.success(tags);
    }

    /**
     * 创建标签
     */
    @PostMapping("/tags")
    public Result<QuestionBankTagDTO> createTag(@RequestBody TagActionRequest request) {
        log.info("创建标签: name={}", request.name());
        QuestionBankTagDTO dto = questionBankTagService.createTag(currentUserId(), request.name());
        return Result.success(dto);
    }

    /**
     * 重命名标签
     */
    @PutMapping("/tags/{id}")
    public Result<QuestionBankTagDTO> renameTag(@PathVariable Long id,
                                                 @RequestBody TagActionRequest request) {
        log.info("重命名标签: id={}, newName={}", id, request.name());
        QuestionBankTagDTO dto = questionBankTagService.renameTag(currentUserId(), id, request.name());
        return Result.success(dto);
    }

    /**
     * 合并标签
     */
    @PostMapping("/tags/merge")
    public Result<Void> mergeTags(@RequestBody MergeTagsRequest request) {
        log.info("合并标签: sourceId={}, targetId={}", request.sourceTagId(), request.targetTagId());
        questionBankTagService.mergeTags(currentUserId(), request.sourceTagId(), request.targetTagId());
        return Result.success();
    }

    /**
     * 删除标签
     */
    @DeleteMapping("/tags/{id}")
    public Result<Void> deleteTag(@PathVariable Long id) {
        log.info("删除标签: id={}", id);
        questionBankTagService.deleteTag(currentUserId(), id);
        return Result.success();
    }

    /**
     * 为题目标签添加标签
     */
    @PostMapping("/{id}/tags")
    public Result<Void> addTagToQuestion(@PathVariable Long id,
                                          @RequestBody TagActionRequest request) {
        log.info("添加题目标签: questionBankId={}, tagName={}", id, request.tagName());
        questionBankTagService.addTagToQuestion(currentUserId(), id, request.tagName());
        return Result.success();
    }

    /**
     * 移除题目标签
     */
    @DeleteMapping("/{id}/tags/{tagName}")
    public Result<Void> removeTagFromQuestion(@PathVariable Long id,
                                               @PathVariable String tagName) {
        log.info("移除题目标签: questionBankId={}, tagName={}", id, tagName);
        questionBankTagService.removeTagFromQuestion(currentUserId(), id, tagName);
        return Result.success();
    }

    /**
     * 合并标签请求体
     */
    record MergeTagsRequest(Long sourceTagId, Long targetTagId) {}

    /**
     * 获取当前用户 ID。
     * <p>原型阶段未接入登录/鉴权体系，从请求头 {@code X-User-Id} 读取（与
     * {@code RateLimitAspect.getCurrentUserId()} 的读取机制一致），缺失或非法时回退
     * {@link #DEFAULT_USER_ID}。后续接入鉴权后改为从 SecurityContext / 登录上下文获取。
     */
    private long currentUserId() {
        ServletRequestAttributes attributes = (ServletRequestAttributes) RequestContextHolder.getRequestAttributes();
        if (attributes == null) {
            return DEFAULT_USER_ID;
        }
        String header = attributes.getRequest().getHeader("X-User-Id");
        if (header == null || header.isEmpty()) {
            return DEFAULT_USER_ID;
        }
        try {
            return Long.parseLong(header);
        } catch (NumberFormatException e) {
            log.warn("请求头 X-User-Id 非法，回退默认用户: {}", header);
            return DEFAULT_USER_ID;
        }
    }
}