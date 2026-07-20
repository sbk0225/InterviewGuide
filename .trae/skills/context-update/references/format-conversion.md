# 格式转换操作手册

> 本文件由 `context-update/SKILL.md` 步骤 2 按需加载。  
> 仅在处理非 `.md` / `.txt` / `.csv` 文件时读取。

---

## 2.1 Office / PDF 文档（.doc / .docx / .xls / .xlsx / .pdf）

使用 `_shared/MarkDocsDown.py` 统一解析：

```bash
# 路径按本 SKILL.md 所在目录的父目录解析；常见安装位置：
#   .github/skills/_shared/MarkDocsDown.py
#   .claude/skills/_shared/MarkDocsDown.py
#   .cursor/skills/_shared/MarkDocsDown.py
#   .opencode/skills/_shared/MarkDocsDown.py
#   .qoder/skills/_shared/MarkDocsDown.py
#   .trae/skills/_shared/MarkDocsDown.py
python3 <skills-root>/_shared/MarkDocsDown.py "<input-file>"
```

读取规则：

1. 按本 SKILL.md 所在目录的父目录确定 `MarkDocsDown.py` 绝对路径；若任一常见安装目录（`.github/skills/`、`.claude/skills/`、`.cursor/skills/`、`.opencode/skills/`）下存在 `MarkDocsDown.py` 则直接使用，否则记录为阻塞
2. 解析结果：默认结果目录为源文件同级的同名目录，例如 `input.docx` -> `input/input.md`、`input/resources/`；用 stdout 的 `[MarkDocsDown] Markdown:` 核对根 Markdown 实际路径
3. 进入该同名结果目录读取解析出的 `.md` 文件；若 Markdown 中包含图片链接或嵌入文档子链接，在 5 层目录范围内继续沿相对链接递归读取（文档子链接仍按本节解析），直到没有新的可读 Markdown、图片或附件
4. 不读取距离结果目录超过 5 层的子目录
5. Markdown 文件超过 10000 行时，先征询用户同意再读取

---

## 2.2 图片文件（.png / .jpg / .jpeg / .gif / .webp）

1. 使用 view_image 工具读取图片，由大模型进行视觉理解。
2. 先判断图片是否与上下文构建相关：
   - **相关**：业务流程图、系统架构图、时序图、页面原型、规则截图、表格截图、需求说明截图等。
   - **无关**：logo、装饰图标、品牌素材、纯背景图、无业务信息的 UI 点缀图等。
3. 若判定为无关图片，直接忽略，不生成上下文内容；在最终摘要中记录"已忽略（无上下文价值）"。
4. 若判定为相关图片，生成结构化文本描述（包含：图中文字、关键实体、关系、约束、结论）。
5. 若图片本质是流程/关系/时序/架构图，优先补充 Mermaid 表达；无法稳定还原图结构时，保留文本说明并注明原因。
6. 输出保存到源文件同目录下（命名：`{原文件名}_description.md`），头部标注来源：

```markdown
<!-- 来源：由图片 {原文件名} 经大模型视觉理解自动生成（含文本与 Mermaid，若适用） -->
```

推荐输出结构：

````markdown
## 图片语义提取
...结构化文本...

## Mermaid（如适用）
```mermaid
graph TD
  A[步骤A] --> B[步骤B]
```
````

---

## 2.3 ZIP 压缩包（.zip）

1. 解压到源文件同目录下的同名子目录
2. 对解压后的文件递归执行格式转换

---

## 2.4 XML / 配置文件

直接读取文本内容，无需转换。

---

> **所有转换后的 Markdown 文件和提取的图片均保存在原始文档目录中，不移动到 context 目录。**
