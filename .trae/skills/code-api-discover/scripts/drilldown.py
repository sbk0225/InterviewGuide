#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Method Drilldown — 对单个方法做深度调用链下钻分析（通用版）

递归追踪方法的调用链，从入口层一直追踪到 DAO/数据层，
提取每层的注释和语义信息，输出结构化的 Markdown 分析文档。

用法：
    python3 drilldown.py --method queryXxx --root src/main/java/
    python3 drilldown.py --method queryXxx --class IXxxService --root src/main/java/
    python3 drilldown.py --method queryXxx --root src/ --output result.md

配置（修改下方 CONFIG 块适配项目）：
    SOURCE_DIRS      — 源码搜索目录列表（相对于 root）
    FILE_ENCODINGS   — 文件编码尝试顺序（Java 项目常见 gbk/utf-8）
    SERVICE_PATTERNS — 服务获取调用的正则模式列表（按框架自定义）
"""

import argparse
import glob
import os
import re
import sys
from collections import OrderedDict, deque
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

# ============================================================
# CONFIG — 按项目实际情况修改
# ============================================================

# 源码根目录下的搜索子目录（支持 glob 递归）。
# 默认覆盖 Maven 风格项目；非 Maven 项目（如多源码目录的 非标准框架 项目，常见目录如
# src / generated-src / extra-src 等）请通过 --src-dirs 显式覆盖。
SOURCE_DIRS: List[str] = ['src/main/java', 'src']

# 文件编码优先顺序（GBK 项目放 gbk 在前）
FILE_ENCODINGS: List[str] = ['utf-8', 'gbk']

# 服务调用模式（用于识别调用链中的跨层调用）
# 每个元素是一个 dict: { 'name': str, 'pattern': re.Pattern, 'type_group': int, 'method_group': int }
# 示例（Spring）：
#   pattern = r'(\w+)\.(\w+)\('  ->  group(1)=对象/类型，group(2)=方法名
SERVICE_PATTERNS: List[Dict] = [
    {
        'name': 'field_call',
        'pattern': re.compile(r'this\.(\w+)\.(\w+)\s*\('),
        'type_group': 1,
        'method_group': 2,
    },
    {
        'name': 'local_call',
        'pattern': re.compile(r'(?<!this\.)(\w+)\.(\w+)\s*\('),
        'type_group': 1,
        'method_group': 2,
    },
]

# ============================================================
# 0. File Reading
# ============================================================

_file_content_cache: Dict[str, str] = {}


def read_source_file(filepath: str) -> str:
    """Read a source file with configurable encoding fallback."""
    for enc in FILE_ENCODINGS:
        try:
            with open(filepath, 'r', encoding=enc) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue
    # Last resort: replace errors
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        return f.read()


def read_cached(filepath: str) -> str:
    if filepath not in _file_content_cache:
        _file_content_cache[filepath] = read_source_file(filepath)
    return _file_content_cache[filepath]


# ============================================================
# 1. File Lookup
# ============================================================

_find_file_cache: Dict[str, Optional[str]] = {}


def find_file_by_name(filename: str, root: str) -> Optional[str]:
    """Find a source file by filename across all SOURCE_DIRS."""
    cache_key = f"{root}::{filename}"
    if cache_key in _find_file_cache:
        return _find_file_cache[cache_key]
    result = None
    for src_dir in SOURCE_DIRS:
        pattern = os.path.join(root, src_dir, '**', filename)
        matches = glob.glob(pattern, recursive=True)
        if matches:
            result = matches[0]
            break
    _find_file_cache[cache_key] = result
    return result


def find_impl_file(iface_name: str, root: str) -> Optional[str]:
    """Find implementation file for a given interface name.
    Tries: {Name}Impl.java, then {Name}.java (for concrete classes)
    """
    # Convention 1: IFooService -> FooServiceImpl
    base = iface_name[1:] if iface_name.startswith('I') else iface_name
    impl_name = base + 'Impl.java'
    result = find_file_by_name(impl_name, root)
    if result:
        return result
    # Convention 2: FooService -> FooServiceImpl
    result = find_file_by_name(iface_name + 'Impl.java', root)
    if result:
        return result
    # Convention 3: Direct class
    result = find_file_by_name(iface_name + '.java', root)
    return result


def find_class_file(class_name: str, root: str) -> Optional[str]:
    """Find a source file by class name."""
    return find_file_by_name(class_name + '.java', root)


# ============================================================
# 2. Method Body Extraction
# ============================================================

_method_bodies_cache: Dict[str, Dict[str, str]] = {}

RE_METHOD_DECL = re.compile(
    r'(?:public|protected|private|package)\s+(?:static\s+)?(?:final\s+)?(?:synchronized\s+)?'
    r'[\w<>,.\[\]?\s]+\s+(\w+)\s*\([^)]*\)\s*'
    r'(?:throws\s+[\w,.\s]+?)?\s*\{',
    re.DOTALL
)


def extract_method_bodies(content: str) -> Dict[str, str]:
    """Extract all top-level method bodies from a source file."""
    if id(content) in _method_bodies_cache:
        return _method_bodies_cache[id(content)]
    result = {}
    skip_until = 0
    for match in RE_METHOD_DECL.finditer(content):
        if match.start() < skip_until:
            continue
        method_name = match.group(1)
        brace_pos = match.end() - 1
        depth = 1
        pos = brace_pos + 1
        while pos < len(content) and depth > 0:
            ch = content[pos]
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
            pos += 1
        body = content[brace_pos:pos]
        if method_name not in result:
            result[method_name] = body
        skip_until = pos
    _method_bodies_cache[id(content)] = result
    return result


def extract_javadoc(content: str, method_name: str) -> Optional[str]:
    """Extract Javadoc/comment immediately before a method declaration."""
    pattern = re.compile(
        r'(/\*\*.*?\*/)\s*(?:@\w+[^\n]*\n)*\s*(?:public|protected|private|package)[^{]*'
        + re.escape(method_name) + r'\s*\(',
        re.DOTALL
    )
    m = pattern.search(content)
    if m:
        doc = re.sub(r'\s*\*\s?', ' ', m.group(1).strip('/*').strip())
        return doc.strip()
    return None


# ============================================================
# 3. Call Chain Traversal (Generic)
# ============================================================

class CallNode:
    def __init__(self, class_name: str, method_name: str, file_path: Optional[str],
                 depth: int, body: Optional[str] = None, javadoc: Optional[str] = None,
                 signature: Optional[str] = None):
        self.class_name = class_name
        self.method_name = method_name
        self.file_path = file_path
        self.depth = depth
        self.body = body
        self.javadoc = javadoc
        self.signature = signature
        self.children: List['CallNode'] = []
        self.calls: List[Tuple[str, str]] = []  # (class/type, method)


def find_calls_in_body(body: str) -> List[Tuple[str, str]]:
    """Extract (type/object, method) pairs from a method body using SERVICE_PATTERNS."""
    calls = []
    seen = set()
    for pat_def in SERVICE_PATTERNS:
        for m in pat_def['pattern'].finditer(body):
            type_or_obj = m.group(pat_def['type_group'])
            method = m.group(pat_def['method_group'])
            key = (type_or_obj, method)
            if key not in seen:
                seen.add(key)
                calls.append(key)
    return calls


def build_call_tree(root_class: str, root_method: str, src_root: str,
                    max_depth: int = 4) -> CallNode:
    """Build a call tree starting from root_class.root_method."""
    root_file = find_impl_file(root_class, src_root) or find_class_file(root_class, src_root)
    root_content = read_cached(root_file) if root_file else None
    root_bodies = extract_method_bodies(root_content) if root_content else {}
    root_body = root_bodies.get(root_method)
    root_javadoc = extract_javadoc(root_content, root_method) if root_content else None
    root_signature = extract_method_signature(root_content, root_method) if root_content else None

    root_node = CallNode(root_class, root_method, root_file, 0, root_body, root_javadoc, root_signature)

    # BFS traversal
    # 循环检测：同时使用两类键，规避仅按局部变量名判重的误判与漏判
    #   1) (parent_class, type_or_obj, method) — 区分"父方法"上下文，避免不同方法里同名
    #      局部变量被误判为循环
    #   2) (resolved_file, method) — 一旦 type_or_obj 解析到了具体源文件，优先用
    #      全限定位置做精确去重，捕获真正的循环（继承/重载场景下同方法名同实现）
    queue = deque([(root_node,
                    {(root_class, root_class, root_method),  # parent_key
                     (root_file, root_method)})])            # resolved_key
    while queue:
        node, visited = queue.popleft()
        if node.depth >= max_depth or not node.body:
            continue
        raw_calls = find_calls_in_body(node.body)
        for type_or_obj, method in raw_calls:
            # Try to resolve type_or_obj to a file
            child_file = find_impl_file(type_or_obj, src_root) or find_class_file(type_or_obj, src_root)
            parent_key = (node.class_name, type_or_obj, method)
            resolved_key = (child_file, method) if child_file else None
            # 双重循环检测：父上下文 key 与已解析 file key 任一命中即跳过
            if parent_key in visited:
                continue
            if resolved_key and resolved_key in visited:
                continue
            child_content = read_cached(child_file) if child_file else None
            child_bodies = extract_method_bodies(child_content) if child_content else {}
            child_body = child_bodies.get(method)
            child_javadoc = extract_javadoc(child_content, method) if child_content else None
            child_signature = extract_method_signature(child_content, method) if child_content else None
            child_node = CallNode(type_or_obj, method, child_file, node.depth + 1,
                                  child_body, child_javadoc, child_signature)
            node.children.append(child_node)
            new_visited = set(visited)
            new_visited.add(parent_key)
            if resolved_key:
                new_visited.add(resolved_key)
            queue.append((child_node, new_visited))

    return root_node


def extract_method_signature(content: str, method_name: str) -> Optional[str]:
    """Extract a Java method signature without the method body."""
    if not content:
        return None
    pattern = re.compile(
        r'((?:public|protected|private|package)\s+(?:static\s+)?(?:final\s+)?'
        r'(?:synchronized\s+)?[\w<>,.\[\]?\s]+\s+'
        + re.escape(method_name) +
        r'\s*\([^)]*\)\s*(?:throws\s+[\w,.\s]+?)?)\s*\{',
        re.DOTALL
    )
    m = pattern.search(content)
    if not m:
        return None
    return re.sub(r'\s+', ' ', m.group(1)).strip()


# ============================================================
# 4. Markdown Output
# ============================================================

def render_call_tree_md(node: CallNode, project_root: str = '') -> str:
    """Render a CallNode tree as Markdown."""
    lines = []
    indent = '  ' * node.depth
    prefix = f"{'#' * min(node.depth + 2, 6)} "

    rel_path = node.file_path
    if rel_path and project_root:
        try:
            rel_path = os.path.relpath(rel_path, project_root)
        except ValueError:
            pass

    lines.append(f"\n{prefix}`{node.class_name}.{node.method_name}()`\n")
    if rel_path:
        lines.append(f"**文件**: `{rel_path}`\n")
    if node.javadoc:
        lines.append(f"\n> {node.javadoc}\n")
    if node.body:
        trimmed = node.body[:800] + ('...' if len(node.body) > 800 else '')
        lines.append(f"\n```java\n{trimmed}\n```\n")
    else:
        lines.append(f"\n_（源文件未找到或方法未提取）_\n")

    for child in node.children:
        lines.append(render_call_tree_md(child, project_root))

    return '\n'.join(lines)


def render_full_report(root_node: CallNode, method: str, class_name: str,
                       source_iface: Optional[str] = None,
                       module: Optional[str] = None,
                       project_root: str = '') -> str:
    """Render a local api-drilldown Markdown document."""
    source_iface = source_iface or class_name
    module = module or "未标注"
    source_file = root_node.file_path or "未找到"
    if root_node.file_path and project_root:
        try:
            source_file = os.path.relpath(root_node.file_path, project_root)
        except ValueError:
            source_file = root_node.file_path

    signature = root_node.signature or f"{class_name}.{method}(...)"
    business_desc = build_business_desc(root_node, class_name, method)

    lines = [
        f"# {method}\n",
        "## 基本信息\n",
        f"**方法名**: `{method}`\n",
        f"**原始接口**: `{source_iface}`\n",
        f"**层次**: `{module}`\n",
        f"**实现类**: `{class_name}`\n",
        f"**源文件**: `{source_file}`\n",
        f"**业务描述**: {business_desc}\n",
        "## 方法签名\n",
        "```java\n" + signature + "\n```\n",
        "## 业务说明\n",
        f"{business_desc}\n\n本文档基于本地源码和调用链下钻生成，用于判断该 API 的复用边界、调用方式和实现依赖。\n",
        "## 调用方式\n",
        "```java\n" + build_call_example(source_iface, method, signature) + "\n```\n",
        "## 参数说明\n",
        render_param_table(signature),
        "\n## 返回值\n",
        render_return_desc(signature),
        "\n## 调用链\n",
        "```text\n" + render_call_tree_text(root_node) + "\n```\n",
        "\n## 数据库操作\n",
        "无数据库操作或脚本未识别到数据库操作。\n",
        "\n## 使用场景\n",
        f"- 需要复用 `{source_iface}.{method}` 提供的业务能力时。\n",
    ]

    return '\n'.join(lines)


def build_business_desc(root_node: CallNode, class_name: str, method: str) -> str:
    if root_node.javadoc:
        desc = re.sub(r'\s+', ' ', root_node.javadoc).strip()
        desc = re.sub(r'[@]\w+.*$', '', desc).strip()
        if desc:
            return desc[:60]
    return f"下钻分析 {class_name}.{method} 方法的业务逻辑和调用链。"


def split_signature_params(signature: str) -> List[Tuple[str, str]]:
    m = re.search(r'\((.*)\)', signature)
    if not m:
        return []
    raw = m.group(1).strip()
    if not raw:
        return []
    params = []
    for part in raw.split(','):
        tokens = part.strip().split()
        if len(tokens) >= 2:
            params.append((' '.join(tokens[:-1]), tokens[-1]))
        else:
            params.append((part.strip(), "未命名"))
    return params


def render_param_table(signature: str) -> str:
    params = split_signature_params(signature)
    if not params:
        return "| 参数 | 类型 | 说明 |\n|------|------|------|\n| 无 | - | 无入参 |"
    lines = ["| 参数 | 类型 | 说明 |", "|------|------|------|"]
    for param_type, name in params:
        lines.append(f"| {name} | `{param_type}` | 待结合源码确认业务含义 |")
    return '\n'.join(lines)


def extract_return_type(signature: str) -> str:
    prefix = signature.split('(', 1)[0]
    tokens = prefix.split()
    if len(tokens) < 2:
        return "未提取到返回类型"
    return tokens[-2]


def render_return_desc(signature: str) -> str:
    return_type = extract_return_type(signature)
    if return_type == "void":
        return "void"
    return f"`{return_type}`，具体返回语义需结合业务说明和源码调用链确认。"


def build_call_example(source_iface: str, method: str, signature: str) -> str:
    iface_name = source_iface.split('.')[-1]
    args = ', '.join(name for _, name in split_signature_params(signature))
    return (
        f"// 按项目实际服务获取方式替换 service 获取逻辑\n"
        f"{iface_name} service = ...;\n"
        f"service.{method}({args});"
    )


def render_call_tree_text(node: CallNode) -> str:
    lines = []

    def walk(current: CallNode, depth: int) -> None:
        prefix = "  " * depth + ("└─ " if depth else "")
        location = f" ({current.file_path})" if current.file_path else ""
        lines.append(f"{prefix}{current.class_name}.{current.method_name}(){location}")
        for child in current.children:
            walk(child, depth + 1)

    walk(node, 0)
    return '\n'.join(lines)


# ============================================================
# 5. Main
# ============================================================

# ============================================================
# 5b. Output Path Resolution (--output-dir 三层布局)
# ============================================================

def derive_source_iface(class_name: str, src_root: str) -> Optional[str]:
    """根据入口类名反推原始接口/类的全限定名（FQCN）。

    优先级：
      1. 若 class_name 已是 FQCN（含 '.'）-> 直接返回
      2. 若是 *Impl -> 去 Impl 后查接口（IXxx 或 Xxx）
      3. 否则查 class_name 自身
    返回找到的 FQCN，失败返回 None（调用方决定回退策略）。
    """
    if not class_name or class_name == 'UnknownClass':
        return None
    if '.' in class_name:
        return class_name

    candidates = []
    if class_name.endswith('Impl'):
        base = class_name[:-4]
        candidates.append('I' + base)  # IFoo
        candidates.append(base)        # Foo
    candidates.append(class_name)

    for cand in candidates:
        f = find_class_file(cand, src_root)
        if not f:
            continue
        # 从源文件读 package 声明
        try:
            content = read_cached(f)
        except Exception:
            continue
        m = re.search(r'^\s*package\s+([\w.]+)\s*;', content, re.MULTILINE)
        if m:
            return f"{m.group(1)}.{cand}"
    return None


def build_output_path(output_dir: str, module: str, source_iface: str, method: str) -> str:
    """按 <output_dir>/<module>/<package>/<method>.md 组织输出路径。

    module = API 层次，例如 service-layer / api-adapter
    package = 完整 FQCN（不含方法名）
    """
    safe_module = re.sub(r'[^\w.-]', '_', module.strip('/'))
    safe_method = re.sub(r'[^\w.-]', '_', method)
    return os.path.join(output_dir, safe_module, source_iface, f"{safe_method}.md")


# ============================================================
# 6. Main
# ============================================================

def main():
    parser = argparse.ArgumentParser(
        description="API 方法深度下钻分析（通用版）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 直接输出到终端
  python3 drilldown.py --method queryOrder --root src/main/java/

  # 输出到指定文件
  python3 drilldown.py --method queryOrder --class IOrderService --root src/ --output report.md

  # 自动按 <output_dir>/<module>/<package>/<method>.md 组织（推荐用于知识库归档）
  python3 drilldown.py --method methodName --class DomainServiceImpl \\
                      --root app/ \\
                      --output-dir .ai-sdd/context/system/api-drilldown/ \\
                      --module service-layer
  # -> .ai-sdd/context/system/api-drilldown/service-layer/com.example.domain.DomainServiceImpl/methodName.md

  # 显式指定原始接口 FQCN
  python3 drilldown.py --method getXxx --class FooServiceImpl --root src/ \\
                      --output-dir out/ --module api-adapter --source-iface com.example.IFooService
        """
    )
    parser.add_argument('--method', required=True, help='要分析的方法名')
    parser.add_argument('--class', dest='class_name', default=None,
                        help='方法所在接口/类名（可选，提高查找精度）')
    parser.add_argument('--root', required=True,
                        help='代码根目录（用于递归查找源文件）')
    parser.add_argument('--output', default=None,
                        help='输出 Markdown 文件路径（默认标准输出）')
    parser.add_argument('--output-dir', default=None,
                        help='输出基目录；启用后自动按 <module>/<package>/<method>.md 组织子目录'
                             '（与 --output 互斥，--output-dir 优先）')
    parser.add_argument('--module', default=None,
                        help='API 层次目录名，从 profile 的层次 alias/name/kind 派生；使用 --output-dir 时必填')
    parser.add_argument('--source-iface', default=None,
                        help='原始接口/类全限定名（FQCN），用于 --output-dir 子目录命名；'
                             '未指定时根据 --class 自动推导，失败则使用 class_name 自身')
    parser.add_argument('--max-depth', type=int, default=4,
                        help='最大追踪深度（默认 4）')
    parser.add_argument('--src-dirs', nargs='+', default=None,
                        help='覆盖 SOURCE_DIRS 配置，如 --src-dirs src generated-src')
    args = parser.parse_args()

    # Apply CLI overrides
    if args.src_dirs:
        global SOURCE_DIRS
        SOURCE_DIRS = args.src_dirs

    src_root = os.path.abspath(args.root)
    if not os.path.isdir(src_root):
        print(f"[drilldown] 错误: 目录不存在: {src_root}", file=sys.stderr)
        sys.exit(1)

    class_name = args.class_name or 'UnknownClass'
    print(f"[drilldown] 开始分析: {class_name}.{args.method}()", file=sys.stderr)
    print(f"[drilldown] 代码根目录: {src_root}", file=sys.stderr)

    root_node = build_call_tree(class_name, args.method, src_root, max_depth=args.max_depth)
    # 解析输出路径：--output-dir 优先于 --output
    output_path = None
    source_iface = None
    if args.output_dir:
        if not args.module:
            print("[drilldown] 错误: 使用 --output-dir 时必须指定 --module（从 profile 层次派生）",
                  file=sys.stderr)
            sys.exit(1)
        source_iface = args.source_iface or derive_source_iface(class_name, src_root)
        if not source_iface:
            # 兜底：用 class_name 本身（标记为 unknown 命名空间）
            source_iface = f"unknown.{class_name}"
            print(f"[drilldown] 警告: 无法推导原始接口 FQCN，使用兜底: {source_iface}",
                  file=sys.stderr)
        output_path = build_output_path(args.output_dir, args.module, source_iface, args.method)
    elif args.output:
        output_path = os.path.abspath(args.output)
        source_iface = args.source_iface or derive_source_iface(class_name, src_root) or class_name

    report = render_full_report(root_node, args.method, class_name,
                                source_iface=source_iface or class_name,
                                module=args.module,
                                project_root=os.getcwd())

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"[drilldown] 输出: {output_path}", file=sys.stderr)
        # 把最终路径打印到 stdout，便于上层脚本/AI 解析并更新本地索引
        print(output_path)
    else:
        print(report)


if __name__ == '__main__':
    main()
