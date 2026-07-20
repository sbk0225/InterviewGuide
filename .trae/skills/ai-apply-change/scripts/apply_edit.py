#!/usr/bin/env python3
"""编码感知的源文件编辑工具。

在 ai-apply-change 编码循环中，修改已有源代码文件前用于替代"生成一次性 Python 脚本"
的退化路径。本脚本自动探测文件编码（UTF-8 BOM / UTF-8 / GB18030 兼容 GBK / Latin-1
兜底），按原编码 + 原 BOM 策略写回磁盘，字节级保持源文件编码不变，避免回归测试因
编码变更产生全文 diff 噪声。

AI 只需构造命令行参数调用本脚本，无需生成任何脚本代码：
    python3 <skills-root>/ai-apply-change/scripts/apply_edit.py \
        --file "crmbjnew/.../Foo.java" \
        --old "旧代码片段" \
        --new "新代码片段"

插入新行（\\n 会被解释为真实换行，\\t 为制表符，\\r 为回车）：
    python3 <skills-root>/ai-apply-change/scripts/apply_edit.py \
        --file "crmbjnew/.../Foo.java" \
        --old 'String a = "1";' \
        --new 'String a = "1";\n    String b = "2";'

多组替换（一次调用完成多处编辑，任一组未匹配即中止且不写盘）：
    python3 <skills-root>/ai-apply-change/scripts/apply_edit.py \
        --file "crmbjnew/.../Foo.java" \
        --edits '[{"old":"片段1","new":"新1"},{"old":"片段2","new":"新2"}]'

退出码：0=成功；1=oldString 未匹配 / old==new 无意义替换（均不写盘）；
2=文件不存在；3=编码探测失败 / --edits JSON 解析失败 / --edits 与 --old/--new 冲突 / --edits 空数组。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple


class DetectedEncoding(NamedTuple):
    """探测到的编码信息。

    - name: 用于读写的 codec 名称（如 utf-8-sig、gb18030）。
    - has_bom: 文件是否以 BOM 开头（影响写回时的 BOM 策略）。
    - is_utf8: 是否为 UTF-8 系列（含 BOM），用于决定是否可走内置 edit 工具。
    """

    name: str
    has_bom: bool
    is_utf8: bool


def unescape(s: str) -> str:
    """解释命令行参数中的常见转义序列。

    AI 生成命令行参数时，\n / \t / \r 会被 shell 作为字面反斜杠+n 传入。
    本函数把它们解释为真实的换行 / 制表 / 回车，让 AI 可以直接写
    `--new 'old;\n    new'` 来插入新行。
    """
    result = []
    i = 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt == "n":
                result.append("\n")
                i += 2
                continue
            if nxt == "t":
                result.append("\t")
                i += 2
                continue
            if nxt == "r":
                result.append("\r")
                i += 2
                continue
            if nxt == "\\":
                result.append("\\")
                i += 2
                continue
        result.append(s[i])
        i += 1
    return "".join(result)


def detect_encoding(raw: bytes) -> DetectedEncoding:
    """探测字节流的编码。

    优先识别 UTF-8 BOM（写回时保留 BOM），再尝试纯 UTF-8，再降级到 GB18030
    （GB18030 是 GBK 的超集，能正确解码绝大多数中文遗留源文件），最后用
    Latin-1 兜底以防异常中断。
    """
    if raw.startswith(b"\xef\xbb\xbf"):
        return DetectedEncoding("utf-8-sig", has_bom=True, is_utf8=True)
    try:
        raw.decode("utf-8")
        return DetectedEncoding("utf-8", has_bom=False, is_utf8=True)
    except UnicodeDecodeError:
        pass
    try:
        raw.decode("gb18030")
        return DetectedEncoding("gb18030", has_bom=False, is_utf8=False)
    except UnicodeDecodeError:
        pass
    return DetectedEncoding("latin-1", has_bom=False, is_utf8=False)


def apply_edits(text: str, edits: list[tuple[str, str]]) -> tuple[str, int, int]:
    """对文本顺序应用多组替换。

    返回 (新文本, 成功替换次数, 首个失败组序号)。
    任一 oldString 未匹配立即中断、不继续后续组；调用方据 failed_index 判断
    是否全部成功（failed_index == -1 表示全部成功）。
    """
    count = 0
    for idx, (old, new) in enumerate(edits):
        if old not in text:
            return text, count, idx
        text = text.replace(old, new, 1)
        count += 1
    return text, count, -1


def main() -> int:
    parser = argparse.ArgumentParser(
        description="编码感知的源文件编辑工具，保持原编码写回。",
    )
    parser.add_argument(
        "--file",
        required=True,
        help="目标源文件路径（workspace 相对或绝对路径）。",
    )
    parser.add_argument(
        "--old",
        help="待替换的旧代码片段（与 --new 配合，单组替换时使用）。",
    )
    parser.add_argument(
        "--new",
        help="替换后的新代码片段（与 --old 配合，单组替换时使用）。",
    )
    parser.add_argument(
        "--edits",
        help='多组替换的 JSON 数组，如 [{"old":"a","new":"b"}]；与 --old/--new 互斥。',
    )
    parser.add_argument(
        "--encoding",
        help="强制指定编码（跳过自动探测），如 GBK、GB18030、UTF-8。",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只输出会替换几处，不写盘。",
    )
    args = parser.parse_args()

    path = Path(args.file)
    if not path.exists() or not path.is_file():
        print(json.dumps({"ok": False, "error": "file-not-found", "path": str(path)}, ensure_ascii=False))
        return 2

    raw = path.read_bytes()
    if args.encoding:
        enc_name = args.encoding.lower()
        enc_lower = enc_name
        # 强制指定 utf-8 且文件实际有 BOM 时，升级为 utf-8-sig，避免 decode 残留
        # \ufeff 字符干扰 oldString 匹配，同时保证 encode 时写回 BOM。
        if enc_lower == "utf-8" and raw.startswith(b"\xef\xbb\xbf"):
            enc_name = "utf-8-sig"
            enc_lower = "utf-8-sig"
        has_bom = enc_lower == "utf-8-sig"
        is_utf8 = enc_lower.replace("-", "").startswith("utf8")
        detected = DetectedEncoding(enc_name, has_bom=has_bom, is_utf8=is_utf8)
    else:
        detected = detect_encoding(raw)

    try:
        text = raw.decode(detected.name)
    except UnicodeDecodeError as exc:
        print(json.dumps({
            "ok": False,
            "error": "decode-failed",
            "encoding": detected.name,
            "detail": str(exc),
        }, ensure_ascii=False))
        return 3

    if args.edits and (args.old is not None or args.new is not None):
        print(json.dumps({"ok": False, "error": "conflicting-args", "hint": "--edits 与 --old/--new 不可同时使用"}, ensure_ascii=False))
        return 3
    if args.edits:
        try:
            edits_raw = json.loads(args.edits)
        except json.JSONDecodeError as exc:
            print(json.dumps({"ok": False, "error": "bad-edits-json", "detail": str(exc)}, ensure_ascii=False))
            return 3
        if not isinstance(edits_raw, list) or len(edits_raw) == 0:
            print(json.dumps({"ok": False, "error": "empty-edits", "hint": "--edits 不能为空数组"}, ensure_ascii=False))
            return 3
        edits: list[tuple[str, str]] = []
        for item in edits_raw:
            if not isinstance(item, dict) or "old" not in item or "new" not in item:
                print(json.dumps({"ok": False, "error": "bad-edits-item", "item": item}, ensure_ascii=False))
                return 3
            edits.append((unescape(item["old"]), unescape(item["new"])))
    elif args.old is not None and args.new is not None:
        edits = [(unescape(args.old), unescape(args.new))]
    else:
        print(json.dumps({"ok": False, "error": "missing-edits", "hint": "use --old/--new or --edits"}, ensure_ascii=False))
        return 3

    # old == new 的无意义替换保护：不写盘，返回 no-op。
    no_op_count = sum(1 for old, new in edits if old == new)
    if no_op_count == len(edits):
        print(json.dumps({
            "ok": False,
            "error": "no-op",
            "encoding": detected.name,
            "is_utf8": detected.is_utf8,
            "hint": "所有 oldString 与 newString 完全相同，无需写盘",
        }, ensure_ascii=False))
        return 1

    new_text, replaced, failed_index = apply_edits(text, edits)
    if failed_index != -1:
        print(json.dumps({
            "ok": False,
            "error": "no-match",
            "encoding": detected.name,
            "is_utf8": detected.is_utf8,
            "replaced": replaced,
            "failed_index": failed_index,
            "hint": f"第 {failed_index} 组 oldString 未匹配，已中止且未写盘",
        }, ensure_ascii=False))
        return 1

    if args.dry_run:
        print(json.dumps({
            "ok": True,
            "dry_run": True,
            "encoding": detected.name,
            "is_utf8": detected.is_utf8,
            "replaced": replaced,
        }, ensure_ascii=False))
        return 0

    out_bytes = new_text.encode(detected.name)
    path.write_bytes(out_bytes)
    print(json.dumps({
        "ok": True,
        "encoding": detected.name,
        "is_utf8": detected.is_utf8,
        "has_bom": detected.has_bom,
        "replaced": replaced,
        "path": str(path),
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
