# 测试报告：question-bank

## 测试套件汇总

| 套件 | 方法数 | 测试用例数 | 状态 |
|------|-------:|----------:|:----:|
| QuestionBankServiceTest | 6 | 15 | skeleton |
| QuestionBankTagServiceTest | 7 | 14 | skeleton |
| QuestionBankNoteServiceTest | 2 | 7 | skeleton |
| InterviewQuestionServiceNewMethodsTest | 2 | 6 | skeleton |
| InterviewSessionServiceCreateSessionRoutingTest | 1 | 4 | skeleton |
| QuestionBankControllerTest | 14 | 14 | skeleton |
| **总计** | **32** | **60** | **skeleton** |

## 覆盖率估算

基于骨架代码结构，预期覆盖率目标：

| 类 | 分支覆盖率 | 行覆盖率 |
|----|----------:|--------:|
| QuestionBankService | - | - |
| QuestionBankTagService | - | - |
| QuestionBankNoteService | - | - |
| InterviewQuestionService (新增方法) | - | - |
| InterviewSessionService (路由逻辑) | - | - |

> 注：测试为骨架代码（TODO 占位），需在实际执行环境（Gradle + JUnit 5 + Mockito）中填充实现并运行后更新覆盖率数据。

## 测试环境

- 框架：JUnit 5 + Mockito
- 运行命令：`gradle test --tests "interview.guide.modules.questionbank.*" --tests "interview.guide.modules.interview.service.InterviewQuestionServiceNewMethodsTest" --tests "interview.guide.modules.interview.service.InterviewSessionServiceCreateSessionRoutingTest"`