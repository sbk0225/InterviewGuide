package interview.guide.modules.interview.service;

import interview.guide.common.ai.LlmProviderRegistry;
import interview.guide.common.ai.PromptSanitizer;
import interview.guide.common.ai.PromptSecurityConstants;
import interview.guide.common.ai.StructuredOutputInvoker;
import interview.guide.common.config.RagSearchProperties;
import interview.guide.common.constant.CommonConstants.InterviewDefaults;
import interview.guide.common.exception.BusinessException;
import interview.guide.common.exception.ErrorCode;
import interview.guide.modules.interview.model.HistoricalQuestion;
import interview.guide.modules.interview.model.InterviewQuestionDTO;
import interview.guide.modules.interview.skill.InterviewSkillService;
import interview.guide.modules.questionbank.entity.QuestionBankEntity;
import interview.guide.modules.questionbank.repository.QuestionBankRepository;
import interview.guide.modules.interview.skill.InterviewSkillService.CategoryDTO;
import interview.guide.modules.interview.skill.InterviewSkillService.SkillDTO;
import interview.guide.modules.interview.skill.InterviewSkillService.SkillCategoryDTO;
import interview.guide.modules.knowledgebase.service.KnowledgeBaseVectorService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.ai.chat.client.ChatClient;
import org.springframework.ai.chat.prompt.PromptTemplate;
import org.springframework.ai.converter.BeanOutputConverter;
import org.springframework.ai.document.Document;
import org.springframework.core.io.ResourceLoader;
import org.springframework.stereotype.Service;

import jakarta.annotation.PreDestroy;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.stream.Collectors;

/**
 * 面试问题生成服务
 * 无简历：单次 Skill 驱动出题
 * 有简历：并行调用（简历题 60% + 方向题 40%）
 */
@Service
public class InterviewQuestionService {

    private static final Logger log = LoggerFactory.getLogger(InterviewQuestionService.class);

    private static final String DEFAULT_QUESTION_TYPE = "GENERAL";
    private static final int MAX_FOLLOW_UP_COUNT = 2;
    private static final double RESUME_QUESTION_RATIO = 0.6;

    private static final String GENERIC_MODE_SYSTEM_APPEND = """
        \n\n# 通用面试模式
        本次面试无候选人简历，请出该方向的标准面试题。
        - 禁止出现"你在简历中提到..."、"你在项目中..."等暗示存在简历的表述
        - 问题表述应与简历无关，直接考察该方向的技术能力
        """;

    private static final Map<String, String> DIFFICULTY_DESCRIPTIONS = Map.of(
        "junior", "校招/0-1年经验。考察基础概念和简单应用。",
        "mid", "1-3年经验。考察原理理解和实战经验。",
        "senior", "3年+经验。考察架构设计和深度调优。"
    );

    private static final String[][] GENERIC_FALLBACK_QUESTIONS = {
        {"请描述一个你主导解决的技术难题，你的分析思路是什么？", "GENERAL", "综合能力"},
        {"你在做技术方案选型时，通常考虑哪些因素？请举例说明。", "GENERAL", "综合能力"},
        {"请分享一次你处理线上故障的经历，从发现到修复的完整过程。", "GENERAL", "综合能力"},
        {"你如何保证代码质量？介绍你实践过的有效手段。", "GENERAL", "综合能力"},
        {"描述一个你做过的技术优化案例，优化的动机、方案和效果。", "GENERAL", "综合能力"},
        {"你在团队协作中遇到过最大的分歧是什么？如何解决的？", "GENERAL", "综合能力"},
    };

    private final PromptTemplate skillSystemPromptTemplate;
    private final PromptTemplate skillUserPromptTemplate;
    private final PromptTemplate resumeSystemPromptTemplate;
    private final PromptTemplate resumeUserPromptTemplate;
    private final BeanOutputConverter<QuestionListDTO> outputConverter;
    private final StructuredOutputInvoker structuredOutputInvoker;
    private final InterviewSkillService skillService;
    private final LlmProviderRegistry llmProviderRegistry;
    private final PromptSanitizer promptSanitizer;
    private final KnowledgeBaseVectorService knowledgeBaseVectorService;
    private final RagSearchProperties ragSearchProperties;
    private final QuestionBankRepository questionBankRepository;
    private final ExecutorService questionExecutor;
    private final int followUpCount;

    private record QuestionListDTO(List<QuestionDTO> questions) {}

    private record QuestionDTO(String question, String type, String category,
                               String topicSummary, List<String> followUps) {}

    public InterviewQuestionService(
            StructuredOutputInvoker structuredOutputInvoker,
            InterviewSkillService skillService,
            InterviewQuestionProperties properties,
            ResourceLoader resourceLoader,
            LlmProviderRegistry llmProviderRegistry,
            PromptSanitizer promptSanitizer,
            KnowledgeBaseVectorService knowledgeBaseVectorService,
            RagSearchProperties ragSearchProperties,
            QuestionBankRepository questionBankRepository) throws IOException {
        this.structuredOutputInvoker = structuredOutputInvoker;
        this.skillService = skillService;
        this.llmProviderRegistry = llmProviderRegistry;
        this.promptSanitizer = promptSanitizer;
        this.knowledgeBaseVectorService = knowledgeBaseVectorService;
        this.ragSearchProperties = ragSearchProperties;
        this.questionBankRepository = questionBankRepository;
        this.questionExecutor = Executors.newVirtualThreadPerTaskExecutor();
        this.skillSystemPromptTemplate = loadTemplate(resourceLoader, properties.getQuestionSystemPromptPath());
        this.skillUserPromptTemplate = loadTemplate(resourceLoader, properties.getQuestionUserPromptPath());
        this.resumeSystemPromptTemplate = loadTemplate(resourceLoader, properties.getResumeQuestionSystemPromptPath());
        this.resumeUserPromptTemplate = loadTemplate(resourceLoader, properties.getResumeQuestionUserPromptPath());
        this.outputConverter = new BeanOutputConverter<>(QuestionListDTO.class);
        this.followUpCount = Math.max(0, Math.min(properties.getFollowUpCount(), MAX_FOLLOW_UP_COUNT));
    }

    private static PromptTemplate loadTemplate(ResourceLoader loader, String location) throws IOException {
        return new PromptTemplate(loader.getResource(location).getContentAsString(StandardCharsets.UTF_8));
    }

    @PreDestroy
    void destroy() {
        questionExecutor.shutdownNow();
    }

    public List<InterviewQuestionDTO> generateQuestionsBySkill(
            String llmProvider,
            String skillId,
            String difficulty,
            String resumeText,
            int questionCount,
            List<HistoricalQuestion> historicalQuestions,
            List<CategoryDTO> customCategories,
            String jdText,
            List<Long> knowledgeBaseIds) {

        SkillDTO skill = resolveSkill(skillId, customCategories, jdText);
        String difficultyDesc = resolveDifficulty(difficulty);
        ChatClient questionChatClient =
            llmProviderRegistry.getPlainChatClient(llmProvider);

        // 知识库 RAG 检索
        String knowledgeBaseContext = buildKnowledgeBaseContext(knowledgeBaseIds, skill,
            difficultyDesc, questionCount, resumeText);

        boolean hasResume = resumeText != null && !resumeText.isBlank();
        String historicalSection = buildHistoricalSection(historicalQuestions);
        if (!hasResume) {
            return generateDirectionOnly(questionChatClient, skill, difficultyDesc, questionCount,
                historicalSection, knowledgeBaseContext);
        }

        int resumeCount = Math.max(1, (int) Math.round(questionCount * RESUME_QUESTION_RATIO));
        int directionCount = questionCount - resumeCount;

        log.info("并行出题: skill={}, total={}, resumeCount={}, directionCount={}, knowledgeBaseIds={}",
            skillId, questionCount, resumeCount, directionCount, knowledgeBaseIds);

        CompletableFuture<List<InterviewQuestionDTO>> resumeFuture = CompletableFuture.supplyAsync(
            () -> generateResumeQuestions(questionChatClient, resumeText, resumeCount, skill,
                difficultyDesc, historicalSection, knowledgeBaseContext),
            questionExecutor);

        CompletableFuture<List<InterviewQuestionDTO>> directionFuture = CompletableFuture.supplyAsync(
            () -> generateDirectionOnly(questionChatClient, skill, difficultyDesc, directionCount,
                historicalSection, knowledgeBaseContext),
            questionExecutor);

        List<InterviewQuestionDTO> resumeQuestions;
        List<InterviewQuestionDTO> directionQuestions;
        try {
            resumeQuestions = resumeFuture.join();
        } catch (CompletionException e) {
            log.error("简历题生成失败，降级为全方向题", e.getCause());
            directionFuture.cancel(true);
            return generateDirectionOnly(questionChatClient, skill, difficultyDesc, questionCount,
                historicalSection, knowledgeBaseContext);
        }

        try {
            directionQuestions = directionFuture.join();
        } catch (CompletionException e) {
            log.error("方向题生成失败，降级为全简历题", e.getCause());
            if (resumeQuestions.isEmpty()) {
                return generateFallbackQuestions(skill, questionCount);
            }
            return resumeQuestions;
        }

        if (resumeQuestions.isEmpty() && directionQuestions.isEmpty()) {
            log.warn("简历题和方向题均为空，回退到默认问题");
            return generateFallbackQuestions(skill, questionCount);
        }

        List<InterviewQuestionDTO> merged = mergeQuestionBatches(resumeQuestions, directionQuestions);
        log.info("并行出题成功: 简历题={}, 方向题={}, 合计={}",
            resumeQuestions.size(), directionQuestions.size(), merged.size());
        return merged;
    }

    private List<InterviewQuestionDTO> generateResumeQuestions(
            ChatClient questionClient, String resumeText, int questionCount,
            SkillDTO skill, String difficultyDesc, String historicalSection,
            String knowledgeBaseContext) {
        try {
            Map<String, Object> variables = new HashMap<>();
            variables.put("questionCount", questionCount);
            variables.put("followUpCount", followUpCount);
            variables.put("skillName", skill.name());
            variables.put("skillDescription", skill.description() != null ? skill.description() : "");
            variables.put("difficultyDescription", difficultyDesc);
            variables.put("resumeText", resumeText);
            variables.put("historicalSection", historicalSection);
            variables.put("knowledgeBaseSection", knowledgeBaseContext);

            String systemPrompt = resumeSystemPromptTemplate.render()
                + buildSkillPersonaSection(skill)
                + "\n\n" + outputConverter.getFormat();
            String userPrompt = resumeUserPromptTemplate.render(variables);

            QuestionListDTO dto = structuredOutputInvoker.invoke(
                questionClient, systemPrompt, userPrompt, outputConverter,
                ErrorCode.INTERVIEW_QUESTION_GENERATION_FAILED,
                "简历题生成失败：", "简历题", log);

            List<InterviewQuestionDTO> questions = convertToQuestions(dto);
            questions = capToMainCount(questions, questionCount);
            // 标记知识库增强
            if (!knowledgeBaseContext.isBlank()) {
                questions = markKnowledgeBaseEnhanced(questions);
            }
            log.info("简历题生成完成: 请求={}, 实际主问题={}",
                questionCount, questions.stream().filter(q -> !q.isFollowUp()).count());
            return questions;
        } catch (BusinessException e) {
            throw e;
        } catch (Exception e) {
            log.error("简历题生成异常: {}", e.getMessage(), e);
            throw e;
        }
    }

    private List<InterviewQuestionDTO> generateDirectionOnly(
            ChatClient questionClient, SkillDTO skill, String difficultyDesc,
            int questionCount, String historicalSection, String knowledgeBaseContext) {
        Map<String, Integer> allocation = skillService.calculateAllocation(skill.categories(), questionCount);
        String allocationTable = skillService.buildAllocationDescription(allocation, skill.categories());

        log.info("方向题生成: skill={}, total={}, allocation={}",
            skill.id(), questionCount, allocation);

        try {
            Map<String, Object> variables = new HashMap<>();
            variables.put("questionCount", questionCount);
            variables.put("followUpCount", followUpCount);
            variables.put("difficultyDescription", difficultyDesc);
            variables.put("skillName", skill.name());
            variables.put("skillDescription", skill.description() != null ? skill.description() : "");
            variables.put("allocationTable", allocationTable);
            variables.put("historicalSection", historicalSection);
            variables.put("referenceSection", skillService.buildReferenceSection(skill, allocation));
            variables.put("jdSection", buildJdSection(skill.sourceJd()));
            variables.put("knowledgeBaseSection", knowledgeBaseContext);

            String systemPrompt = skillSystemPromptTemplate.render()
                + buildSkillPersonaSection(skill)
                + GENERIC_MODE_SYSTEM_APPEND
                + outputConverter.getFormat();
            String userPrompt = skillUserPromptTemplate.render(variables);

            QuestionListDTO dto = structuredOutputInvoker.invoke(
                questionClient, systemPrompt, userPrompt, outputConverter,
                ErrorCode.INTERVIEW_QUESTION_GENERATION_FAILED,
                "方向题生成失败：", "方向题", log);

            List<InterviewQuestionDTO> questions = convertToQuestions(dto);
            if (questions.stream().filter(q -> !q.isFollowUp()).count() == 0) {
                log.warn("方向题返回空题单，回退到默认问题");
                return generateFallbackQuestions(skill, questionCount);
            }
            questions = capToMainCount(questions, questionCount);
            // 标记知识库增强
            if (!knowledgeBaseContext.isBlank()) {
                questions = markKnowledgeBaseEnhanced(questions);
            }
            log.info("方向题生成完成: 请求={}, 实际主问题={}",
                questionCount, questions.stream().filter(q -> !q.isFollowUp()).count());
            return questions;
        } catch (BusinessException e) {
            throw e;
        } catch (Exception e) {
            log.error("方向题生成失败，回退到默认问题: {}", e.getMessage(), e);
            return generateFallbackQuestions(skill, questionCount);
        }
    }

    private List<InterviewQuestionDTO> mergeQuestionBatches(
            List<InterviewQuestionDTO> first, List<InterviewQuestionDTO> second) {
        if (second.isEmpty()) {
            return first;
        }
        if (first.isEmpty()) {
            return second;
        }
        int offset = first.size();
        List<InterviewQuestionDTO> merged = new ArrayList<>(first);
        for (InterviewQuestionDTO q : second) {
            int newIndex = q.questionIndex() + offset;
            Integer newParent = q.parentQuestionIndex() != null
                ? q.parentQuestionIndex() + offset : null;
            merged.add(InterviewQuestionDTO.create(
                newIndex, q.question(), q.type(), q.category(),
                q.topicSummary(), q.isFollowUp(), newParent));
        }
        return merged;
    }

    private SkillDTO resolveSkill(String skillId, List<CategoryDTO> customCategories, String jdText) {
        if (InterviewSkillService.CUSTOM_SKILL_ID.equals(skillId)
                && customCategories != null && !customCategories.isEmpty()) {
            return skillService.buildCustomSkill(customCategories, jdText != null ? jdText : "");
        }
        return skillService.getSkill(skillId);
    }

    private String resolveDifficulty(String difficulty) {
        return DIFFICULTY_DESCRIPTIONS.getOrDefault(
            difficulty != null ? difficulty : InterviewDefaults.DIFFICULTY,
            DIFFICULTY_DESCRIPTIONS.get(InterviewDefaults.DIFFICULTY));
    }

    private List<InterviewQuestionDTO> convertToQuestions(QuestionListDTO dto) {
        List<InterviewQuestionDTO> questions = new ArrayList<>();
        int index = 0;

        if (dto == null || dto.questions() == null) {
            return questions;
        }

        for (QuestionDTO q : dto.questions()) {
            if (q == null || q.question() == null || q.question().isBlank()) {
                continue;
            }
            String type = (q.type() != null && !q.type().isBlank()) ? q.type().toUpperCase() : DEFAULT_QUESTION_TYPE;
            int mainQuestionIndex = index;
            questions.add(InterviewQuestionDTO.create(index++, q.question(), type, q.category(), q.topicSummary(), false, null));

            List<String> followUps = sanitizeFollowUps(q.followUps());
            for (int i = 0; i < followUps.size(); i++) {
                questions.add(InterviewQuestionDTO.create(
                    index++, followUps.get(i), type,
                    buildFollowUpCategory(q.category(), i + 1), null, true, mainQuestionIndex
                ));
            }
        }

        return questions;
    }

    /**
     * 将问题列表截断到指定的主问题数量（AI 多生时截断，少生时保留原样并记录警告）。
     */
    private List<InterviewQuestionDTO> capToMainCount(
            List<InterviewQuestionDTO> questions, int maxMainCount) {
        long currentMainCount = questions.stream().filter(q -> !q.isFollowUp()).count();

        if (currentMainCount <= maxMainCount) {
            if (currentMainCount < maxMainCount) {
                log.warn("AI 生成主问题不足: 请求={}, 实际={}", maxMainCount, currentMainCount);
            }
            return questions;
        }

        List<InterviewQuestionDTO> capped = new ArrayList<>();
        int mainSeen = 0;
        for (InterviewQuestionDTO q : questions) {
            if (!q.isFollowUp()) {
                mainSeen++;
            }
            if (mainSeen > maxMainCount) {
                break;
            }
            capped.add(q);
        }
        log.info("题目截断: 主问题 {} → {}", currentMainCount, maxMainCount);
        return capped;
    }

    private List<InterviewQuestionDTO> generateFallbackQuestions(SkillDTO skill, int count) {
        List<SkillCategoryDTO> categories = skill != null ? skill.categories() : List.of();
        List<InterviewQuestionDTO> questions = new ArrayList<>();
        int index = 0;

        if (!categories.isEmpty()) {
            int generated = 0;
            while (generated < count) {
                SkillCategoryDTO cat = categories.get(generated % categories.size());
                String question = "请谈谈你在\"" + cat.label() + "\"方向的技术理解和实践经验。";
                questions.add(InterviewQuestionDTO.create(index++, question, cat.key(), cat.label(), null, false, null));
                int mainIndex = index - 1;
                for (int j = 0; j < followUpCount; j++) {
                    questions.add(InterviewQuestionDTO.create(
                        index++, buildDefaultFollowUp(question, j + 1),
                        cat.key(), buildFollowUpCategory(cat.label(), j + 1), null, true, mainIndex
                    ));
                }
                generated++;
            }
            return questions;
        }

        for (int i = 0; i < Math.min(count, GENERIC_FALLBACK_QUESTIONS.length); i++) {
            String[] q = GENERIC_FALLBACK_QUESTIONS[i];
            questions.add(InterviewQuestionDTO.create(index++, q[0], q[1], q[2], null, false, null));
            int mainIndex = index - 1;
            for (int j = 0; j < followUpCount; j++) {
                questions.add(InterviewQuestionDTO.create(
                    index++, buildDefaultFollowUp(q[0], j + 1),
                    q[1], buildFollowUpCategory(q[2], j + 1), null, true, mainIndex
                ));
            }
        }
        return questions;
    }

    /**
     * 构建知识库 RAG 上下文
     */
    private String buildKnowledgeBaseContext(List<Long> knowledgeBaseIds, SkillDTO skill,
                                              String difficultyDesc, int questionCount, String resumeText) {
        if (knowledgeBaseIds == null || knowledgeBaseIds.isEmpty()) {
            return "";
        }
        try {
            // 构建检索 query：从技能名称和难度描述中提取关键词
            String query = (skill != null ? skill.name() + " " : "")
                + (difficultyDesc != null && !difficultyDesc.isBlank()
                    ? difficultyDesc
                    : "");
            if (query.isBlank()) {
                query = skill != null ? skill.name() : "面试题";
            }

            List<Document> docs = knowledgeBaseVectorService.similaritySearch(
                query, knowledgeBaseIds, ragSearchProperties.getTopK(), ragSearchProperties.getSimilarityThreshold());

            if (docs == null || docs.isEmpty()) {
                log.info("知识库 RAG 检索结果为空: knowledgeBaseIds={}", knowledgeBaseIds);
                return "";
            }

            StringBuilder sb = new StringBuilder("\n\n# 知识库参考信息\n");
            sb.append("以下是知识库中与本次面试相关的参考资料，请参考这些内容设计面试题目：\n\n");
            for (int i = 0; i < docs.size(); i++) {
                Document doc = docs.get(i);
                String content = doc.getText();
                if (content != null && !content.isBlank()) {
                    sb.append("### 参考 ").append(i + 1).append("\n");
                    sb.append(content).append("\n\n");
                }
            }
            sb.append("请基于以上知识库参考信息，结合面试方向设计能够考察候选人对相关知识理解和掌握程度的题目。\n");
            sb.append("注意：题目应自然融入面试流程，不要直接问「你是否了解上述参考内容」类问题。\n");

            log.info("知识库 RAG 检索完成: knowledgeBaseIds={}, 检索到 {} 个文档", knowledgeBaseIds, docs.size());
            return sb.toString();
        } catch (Exception e) {
            log.warn("知识库 RAG 检索失败，降级为无知识库模式: {}", e.getMessage());
            return "";
        }
    }

    /**
     * 标记问题列表为知识库增强
     */
    private List<InterviewQuestionDTO> markKnowledgeBaseEnhanced(List<InterviewQuestionDTO> questions) {
        return questions.stream()
            .map(q -> new InterviewQuestionDTO(
                q.questionIndex(), q.question(), q.type(), q.category(),
                q.topicSummary(), q.userAnswer(), q.score(), q.feedback(),
                q.isFollowUp(), q.parentQuestionIndex(), true))
            .toList();
    }

    private String buildHistoricalSection(List<HistoricalQuestion> historicalQuestions) {
        if (historicalQuestions == null || historicalQuestions.isEmpty()) {
            return "暂无历史提问";
        }

        Map<String, List<String>> grouped = new HashMap<>();
        for (HistoricalQuestion hq : historicalQuestions) {
            String type = hq.type() != null && !hq.type().isBlank() ? hq.type() : DEFAULT_QUESTION_TYPE;
            String summary = hq.topicSummary();
            if (summary == null || summary.isBlank()) {
                String q = hq.question();
                summary = q.length() > 30 ? q.substring(0, 30) + "…" : q;
            }
            grouped.computeIfAbsent(type, k -> new ArrayList<>()).add(summary);
        }

        StringBuilder sb = new StringBuilder("已考过的知识点（避免重复出题）：\n");
        for (Map.Entry<String, List<String>> entry : grouped.entrySet()) {
            sb.append("- ").append(entry.getKey()).append(": ");
            sb.append(String.join(", ", entry.getValue()));
            sb.append('\n');
        }
        return sb.toString();
    }

    private String buildJdSection(String sourceJd) {
        if (sourceJd == null || sourceJd.isBlank()) {
            return "";
        }
        return PromptSecurityConstants.DATA_BOUNDARY_INSTRUCTION + "\n" +
            "## 职位描述（JD）\n根据以下 JD 关键要求出题，确保题目与岗位实际需求相关：\n" +
            promptSanitizer.wrapWithDelimiters("jd", promptSanitizer.sanitize(sourceJd));
    }

    private String buildSkillPersonaSection(SkillDTO skill) {
        if (skill == null || skill.persona() == null || skill.persona().isBlank()) {
            return "";
        }
        return "\n\n# Skill Persona\n"
            + "以下内容来自当前面试方向的 SKILL.md，请作为面试官角色、风格与出题约束：\n"
            + promptSanitizer.wrapWithDelimiters("skill_persona", skill.persona());
    }

    private List<String> sanitizeFollowUps(List<String> followUps) {
        if (followUpCount == 0 || followUps == null || followUps.isEmpty()) {
            return List.of();
        }
        return followUps.stream()
            .filter(item -> item != null && !item.isBlank())
            .map(String::trim)
            .limit(followUpCount)
            .collect(Collectors.toList());
    }

    private String buildFollowUpCategory(String category, int order) {
        String base = (category == null || category.isBlank()) ? "追问" : category;
        return base + "（追问" + order + "）";
    }

    private String buildDefaultFollowUp(String mainQuestion, int order) {
        if (order == 1) {
            return "基于\"" + mainQuestion + "\"，请结合你亲自做过的一个真实场景展开说明。";
        }
        return "基于\"" + mainQuestion + "\"，如果线上出现异常，你会如何定位并给出修复方案？";
    }

    // ========================================================================
    // 题库出题方法（新增，用于 question-bank change）
    // ========================================================================

    /**
     * 从题库出题
     * 按收藏时间倒序（近期优先）抽取题目，不足时降级为纯 LLM 出题
     */
    public List<InterviewQuestionDTO> generateQuestionsFromBank(
            Long userId, String skillId, String difficulty, int count,
            String categoryFilter, List<String> tagFilter) {

        List<QuestionBankEntity> bankQuestions;
        try {
            if (categoryFilter != null && !categoryFilter.isBlank()) {
                bankQuestions = questionBankRepository.findByUserIdAndCategory(
                    userId, categoryFilter, org.springframework.data.domain.PageRequest.of(0, count)).getContent();
            } else {
                bankQuestions = questionBankRepository.findByUserIdOrderByCreatedAtDesc(userId);
            }

            // 截取前 count 条
            if (bankQuestions.size() > count) {
                bankQuestions = bankQuestions.subList(0, count);
            }
        } catch (Exception e) {
            log.warn("从题库查询失败，降级为纯 LLM 出题: {}", e.getMessage());
            return generateQuestionsBySkill(null, skillId, difficulty, null, count, List.of(), null, null, null);
        }

        if (bankQuestions.isEmpty()) {
            log.info("题库无题目，降级为纯 LLM 出题: userId={}, skillId={}", userId, skillId);
            return generateQuestionsBySkill(null, skillId, difficulty, null, count, List.of(), null, null, null);
        }

        List<InterviewQuestionDTO> result = new ArrayList<>();
        for (int i = 0; i < bankQuestions.size(); i++) {
            QuestionBankEntity q = bankQuestions.get(i);
            result.add(new InterviewQuestionDTO(
                i,
                q.getQuestion(),
                q.getQuestionType() != null ? q.getQuestionType() : DEFAULT_QUESTION_TYPE,
                q.getCategory() != null ? q.getCategory() : "",
                null,  // topicSummary
                null,  // userAnswer
                q.getScore(),
                q.getFeedback(),
                false, // isFollowUp
                null,  // parentQuestionIndex
                false  // knowledgeBaseEnhanced
            ));
        }

        log.info("从题库出题成功: userId={}, count={}, actual={}", userId, count, result.size());
        return result;
    }

    /**
     * 混合出题（题库 + LLM 混合）
     * 题库题数 = questionCount * hybridRatio / 100 向下取整
     * 不足由 LLM 补齐，两者均 0 则降级纯 LLM
     */
    public List<InterviewQuestionDTO> generateHybridQuestions(
            Long userId, String llmProvider, String skillId, String difficulty,
            String resumeText, int questionCount, List<HistoricalQuestion> historicalQuestions,
            List<CategoryDTO> customCategories, String jdText, List<Long> knowledgeBaseIds,
            int hybridRatio) {

        // 计算题库题数
        int bankCount = (int) Math.floor((double) questionCount * hybridRatio / 100);
        bankCount = Math.max(0, Math.min(bankCount, questionCount));

        // 从题库抽取
        List<InterviewQuestionDTO> bankQuestions = generateQuestionsFromBank(
            userId, skillId, difficulty, bankCount, null, null);

        int actualBankCount = bankQuestions.size();
        int llmCount = questionCount - actualBankCount;

        // 两者均 0 则降级纯 LLM
        if (actualBankCount == 0 && llmCount == 0) {
            log.info("混合出题：题库和 LLM 均为 0，降级为纯 LLM 出题");
            return generateQuestionsBySkill(llmProvider, skillId, difficulty, resumeText,
                questionCount, historicalQuestions, customCategories, jdText, knowledgeBaseIds);
        }

        // 生成 LLM 题目
        List<InterviewQuestionDTO> llmQuestions = new ArrayList<>();
        if (llmCount > 0) {
            try {
                llmQuestions = generateQuestionsBySkill(llmProvider, skillId, difficulty, resumeText,
                    llmCount, historicalQuestions, customCategories, jdText, knowledgeBaseIds);
            } catch (Exception e) {
                log.warn("混合出题：LLM 出题失败，仅使用题库题目: {}", e.getMessage());
            }
        }

        // 合并：先题库题，再 LLM 题，整体按 score 降序
        List<InterviewQuestionDTO> merged = new ArrayList<>();
        merged.addAll(bankQuestions);
        merged.addAll(llmQuestions);

        // 重新编号
        List<InterviewQuestionDTO> reindexed = new ArrayList<>();
        for (int i = 0; i < merged.size(); i++) {
            InterviewQuestionDTO q = merged.get(i);
            reindexed.add(new InterviewQuestionDTO(
                i,
                q.question(),
                q.type(),
                q.category(),
                q.topicSummary(),
                q.userAnswer(),
                q.score(),
                q.feedback(),
                q.isFollowUp(),
                q.parentQuestionIndex(),
                q.knowledgeBaseEnhanced()
            ));
        }

        log.info("混合出题完成: bankCount={}, llmCount={}, total={}, hybridRatio={}%",
            actualBankCount, llmQuestions.size(), reindexed.size(), hybridRatio);
        return reindexed;
    }
}
