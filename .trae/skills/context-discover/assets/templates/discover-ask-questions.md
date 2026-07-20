# context-discover 提问与头脑风暴模板

## Step 3.2 单条缺口提问展示模板

```
### 🧩 问题 #N — {简短标题}（对应缺口 #{缺口编号}）

**缺口类型**：{无法理解 / 理解歧义 / 需要补充需求 / 需要补充设计约束}

**为什么必须澄清这个问题：**
{解释这个信息对 AI Coding 的价值}

**如果不回答，AI Coding 的后果：**
{具体说明：可能产生错误代码/随机选择错误方案/设计返工/遗漏关键分支等}

**具体问题：**
{清晰、具体的问题描述}

**参考选项：**
A) {选项描述}
B) {选项描述}
C) {选项描述}
D) 以上都不对，实际是…

**也可以通过文件回答：**
如果相关信息已记录在文档中，可以提供文件路径（支持 .md / .txt / .docx / .xlsx / HTML / 截图等），我会直接读取。

**如果你不确定：**
{建议用户可以查哪些资料、问哪些人}
```

## Step 3.2 ask-questions 参数

```
header: "问题 #N — {标题}（缺口#{n}）"
question: "{具体问题描述，包含 AI Coding 后果说明}"
options:
  - label: "{选项A}"
    description: "{补充说明}"
  - label: "{选项B}"
    description: "{补充说明}"
  - label: "通过文件提供答案（请在文本框填写文件路径）"
    description: "支持 .md / .txt / .docx / .xlsx / HTML / 截图等"
  - label: "不确定，标记为待确认"
    description: "后续需要向业务方确认"
allowFreeformInput: true
```

> **文件回答处理**：若用户提供了文件路径，立即使用 read_file 读取并向用户确认提取结果是否正确。

## Step 3.4 头脑风暴模式 ask-questions

```
header: "头脑风暴"
question: "关于这个需求，你还有什么想补充的吗？比如：业务背景、用户痛点、已知的坑、对实现方式的偏好、或者任何你觉得 AI 在写代码时应该知道的事情。"
options:
  - label: "我想补充业务背景/规则"
  - label: "我想补充技术约束/偏好"
  - label: "我想说一下已知的坑/经验"
  - label: "暂时没有了，可以整理了"
allowFreeformInput: true
```
