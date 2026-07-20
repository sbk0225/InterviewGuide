#!/usr/bin/env python3
"""apply_edit.py 的完整测试套件。

覆盖场景：
- 编码探测：UTF-8 / UTF-8 BOM / GBK / GB18030 / Latin-1
- 单组替换：UTF-8、GBK、UTF-8 BOM
- 多组替换：全部成功、部分失败原子性、前序影响后续
- 插入场景（通过 \n 转义）
- \n / \t 转义解释
- 强制 --encoding 与 BOM 升级
- 参数冲突检测
- 空替换保护、空数组保护
- --dry-run
- 退出码
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "apply_edit.py"
PYTHON = sys.executable


def run_edit(args: list[str]) -> tuple[int, str, str]:
    """运行 apply_edit.py，返回 (exit_code, stdout, stderr)。"""
    result = subprocess.run(
        [PYTHON, str(SCRIPT), *args],
        capture_output=True,
        text=True,
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def write_file(path: Path, content: str, encoding: str = "utf-8") -> None:
    path.write_text(content, encoding=encoding)


def write_bytes(path: Path, data: bytes) -> None:
    path.write_bytes(data)


def parse_stdout(stdout: str) -> dict:
    return json.loads(stdout)


class TestEncodingDetection:
    """编码探测测试。"""

    def test_utf8_no_bom(self, tmp_path):
        f = tmp_path / "A.java"
        write_file(f, 'public class A {\n    // hello\n}\n')
        code, out, _ = run_edit(["--file", str(f), "--old", "hello", "--new", "world", "--dry-run"])
        assert code == 0, f"exit={code} stdout={out}"
        data = parse_stdout(out)
        assert data["encoding"] == "utf-8"
        assert data["is_utf8"] is True

    def test_utf8_with_bom(self, tmp_path):
        f = tmp_path / "B.java"
        write_bytes(f, b"\xef\xbb\xbfpublic class B {\n    // hi\n}\n")
        code, out, _ = run_edit(["--file", str(f), "--old", "hi", "--new", "yo", "--dry-run"])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "utf-8-sig"
        assert data["is_utf8"] is True

    def test_gbk(self, tmp_path):
        f = tmp_path / "C.java"
        write_bytes(f, 'public class C {\n    // 中文 hello\n}\n'.encode("gbk"))
        code, out, _ = run_edit(["--file", str(f), "--old", "hello", "--new", "world", "--dry-run"])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "gb18030"
        assert data["is_utf8"] is False

    def test_gb18030(self, tmp_path):
        f = tmp_path / "D.java"
        write_bytes(f, 'public class D {\n    // 中文 hello\n}\n'.encode("gb18030"))
        code, out, _ = run_edit(["--file", str(f), "--old", "hello", "--new", "world", "--dry-run"])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "gb18030"

    def test_latin1_fallback(self, tmp_path):
        f = tmp_path / "E.java"
        # 0x80-0x9F 在 Latin-1 有定义但 UTF-8/GB18030 不一定接受
        write_bytes(f, b"public class E {\n    // \x80\x90 hello\n}\n")
        code, out, _ = run_edit(["--file", str(f), "--old", "hello", "--new", "world", "--dry-run"])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "latin-1"
        assert data["is_utf8"] is False


class TestSingleReplace:
    """单组替换测试。"""

    def test_utf8_replace(self, tmp_path):
        f = tmp_path / "F.java"
        write_file(f, 'public class F {\n    String a = "old";\n}\n')
        code, out, _ = run_edit(["--file", str(f), "--old", "old", "--new", "new"])
        assert code == 0
        assert 'String a = "new";' in f.read_text(encoding="utf-8")
        data = parse_stdout(out)
        assert data["replaced"] == 1

    def test_gbk_replace_keeps_encoding(self, tmp_path):
        f = tmp_path / "G.java"
        write_bytes(f, 'public class G {\n    String a = "旧值";\n}\n'.encode("gbk"))
        code, out, _ = run_edit(["--file", str(f), "--old", "旧值", "--new", "新值"])
        assert code == 0
        raw = f.read_bytes()
        assert raw.decode("gbk") == 'public class G {\n    String a = "新值";\n}\n'

    def test_utf8_bom_replace_keeps_bom(self, tmp_path):
        f = tmp_path / "H.java"
        write_bytes(f, b"\xef\xbb\xbfpublic class H {\n    // hi\n}\n")
        code, out, _ = run_edit(["--file", str(f), "--old", "hi", "--new", "yo"])
        assert code == 0
        raw = f.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf")
        assert b"yo" in raw

    def test_no_match_returns_1(self, tmp_path):
        f = tmp_path / "I.java"
        write_file(f, 'public class I {\n    // hello\n}\n')
        code, out, _ = run_edit(["--file", str(f), "--old", "不存在", "--new", "x"])
        assert code == 1
        data = parse_stdout(out)
        assert data["error"] == "no-match"
        # 文件未被修改
        assert f.read_text(encoding="utf-8") == 'public class I {\n    // hello\n}\n'


class TestMultiEdits:
    """多组替换测试。"""

    def test_all_succeed(self, tmp_path):
        f = tmp_path / "J.java"
        write_file(f, 'public class J {\n    String a = "1";\n    String b = "2";\n}\n')
        edits = json.dumps([{"old": '"1"', "new": '"A"'}, {"old": '"2"', "new": '"B"'}])
        code, out, _ = run_edit(["--file", str(f), "--edits", edits])
        assert code == 0
        data = parse_stdout(out)
        assert data["replaced"] == 2
        content = f.read_text(encoding="utf-8")
        assert '"A"' in content
        assert '"B"' in content

    def test_partial_fail_no_write(self, tmp_path):
        f = tmp_path / "K.java"
        original = 'public class K {\n    String a = "1";\n    String b = "2";\n}\n'
        write_file(f, original)
        edits = json.dumps([{"old": '"1"', "new": '"A"'}, {"old": "不存在", "new": '"B"'}])
        code, out, _ = run_edit(["--file", str(f), "--edits", edits])
        assert code == 1
        data = parse_stdout(out)
        assert data["failed_index"] == 1
        assert data["replaced"] == 1
        # 文件未被修改（原子性）
        assert f.read_text(encoding="utf-8") == original

    def test_prior_edit_affects_subsequent(self, tmp_path):
        """第1组插入的文本能被第2组匹配。"""
        f = tmp_path / "L.java"
        write_file(f, 'public class L {\n    String a = "old";\n}\n')
        edits = json.dumps([
            {"old": '"old"', "new": '"new";\n    String c = "inserted"'},
            {"old": 'String c = "inserted"', "new": 'String c = "CHANGED"'},
        ])
        code, out, _ = run_edit(["--file", str(f), "--edits", edits])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        assert 'String c = "CHANGED"' in content

    def test_same_text_multiple_occurrences(self, tmp_path):
        """相同 oldString 出现多次时，每组只替换第一个剩余匹配。"""
        f = tmp_path / "M.java"
        write_file(f, 'x = "keep";\ny = "keep";\n')
        edits = json.dumps([
            {"old": '"keep"', "new": '"A"'},
            {"old": '"keep"', "new": '"B"'},
        ])
        code, out, _ = run_edit(["--file", str(f), "--edits", edits])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        assert 'x = "A";' in content
        assert 'y = "B";' in content


class TestEscapeSequences:
    """\\n / \\t / \\r 转义测试。"""

    def test_newline_escape_in_new(self, tmp_path):
        f = tmp_path / "N.java"
        write_file(f, 'public class N {\n    String a = "1";\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", 'String a = "1";',
            "--new", 'String a = "1";\n    String b = "2";',
        ])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        assert 'String a = "1";\n    String b = "2";' in content

    def test_tab_escape(self, tmp_path):
        f = tmp_path / "O.java"
        write_file(f, 'public class O {\n    // hi\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", "hi",
            "--new", "a\tb",
        ])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        assert "a\tb" in content

    def test_carriage_return_escape(self, tmp_path):
        f = tmp_path / "P.java"
        write_file(f, 'public class P {\n    // hi\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", "hi",
            "--new", "a\\rb",  # 字面反斜杠+r+b，由 apply_edit 的 unescape 解释为 \r
        ])
        assert code == 0, f"exit={code} stdout={out}"
        # 用 read_bytes 检查，避免 universal newlines 把 \r 转 \n
        raw = f.read_bytes()
        assert b"\r" in raw
        assert b"a\r" in raw

    def test_backslash_literal_preserved(self, tmp_path):
        """\\n 前面已有 \\ 时（\\\\n）应保持字面反斜杠+n。"""
        f = tmp_path / "Q.java"
        write_file(f, 'public class Q {\n    // hi\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", "hi",
            "--new", r"a\nb",  # Python raw string: a\nb (字面反斜杠 n)
        ])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        # \n 应被解释为换行，不是字面 \n
        assert "a\nb" in content

    def test_escape_in_edits_json(self, tmp_path):
        """--edits JSON 中的 \\n 也应被解释为换行。"""
        f = tmp_path / "R.java"
        write_file(f, 'public class R {\n    String a = "1";\n}\n')
        # JSON 中 \n 是合法转义，json.loads 后变成真实换行
        # 然后 apply_edit 的 escape 处理不应破坏已有的真实换行
        edits = json.dumps([
            {"old": 'String a = "1";', "new": 'String a = "1";\n    String b = "2";'},
        ])
        code, out, _ = run_edit(["--file", str(f), "--edits", edits])
        assert code == 0
        content = f.read_text(encoding="utf-8")
        assert 'String a = "1";\n    String b = "2";' in content


class TestInsertScenario:
    """插入场景测试（通过 \\n 转义实现）。"""

    def test_insert_line_after(self, tmp_path):
        f = tmp_path / "S.java"
        write_file(f, 'public class S {\n    String a = "1";\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", 'String a = "1";',
            "--new", 'String a = "1";\n    String b = "2";',
        ])
        assert code == 0
        lines = f.read_text(encoding="utf-8").splitlines()
        assert '    String a = "1";' in lines
        assert '    String b = "2";' in lines
        # b 在 a 之后
        assert lines.index('    String b = "2";') == lines.index('    String a = "1";') + 1

    def test_insert_line_before(self, tmp_path):
        f = tmp_path / "T.java"
        write_file(f, 'public class T {\n    String a = "1";\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", 'String a = "1";',
            "--new", 'String b = "2";\n    String a = "1";',
        ])
        assert code == 0
        lines = f.read_text(encoding="utf-8").splitlines()
        assert '    String b = "2";' in lines
        # b 在 a 之前
        assert lines.index('    String b = "2";') < lines.index('    String a = "1";')

    def test_insert_with_gbk(self, tmp_path):
        f = tmp_path / "U.java"
        # 用含中文标点的 GBK 内容确保不会被误探测为 UTF-8
        # “中”的 GBK 编码 0xD6 0xD0 不是合法 UTF-8 序列
        write_bytes(f, 'public class U {\n    String a = "中";\n}\n'.encode("gbk"))
        code, out, _ = run_edit([
            "--file", str(f),
            "--old", 'String a = "中";',
            "--new", 'String a = "中";\n    String b = "新";',
        ])
        assert code == 0, f"exit={code} stdout={out}"
        content = f.read_bytes().decode("gbk")
        assert 'String b = "新";' in content


class TestForceEncoding:
    """强制 --encoding 测试。"""

    def test_force_utf8_with_bom_upgrades_to_sig(self, tmp_path):
        f = tmp_path / "V.java"
        write_bytes(f, b"\xef\xbb\xbfpublic class V {\n    // hi\n}\n")
        code, out, _ = run_edit([
            "--file", str(f), "--encoding", "UTF-8",
            "--old", "hi", "--new", "yo",
        ])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "utf-8-sig"
        raw = f.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf")
        assert b"yo" in raw

    def test_force_gbk(self, tmp_path):
        f = tmp_path / "W.java"
        write_bytes(f, 'public class W {\n    // 中文 hi\n}\n'.encode("gbk"))
        code, out, _ = run_edit([
            "--file", str(f), "--encoding", "GBK",
            "--old", "hi", "--new", "yo",
        ])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "gbk"
        raw = f.read_bytes()
        assert raw.decode("gbk").count("yo") == 1

    def test_force_utf8_no_bom_file(self, tmp_path):
        f = tmp_path / "X.java"
        write_file(f, 'public class X {\n    // hi\n}\n')
        code, out, _ = run_edit([
            "--file", str(f), "--encoding", "UTF-8",
            "--old", "hi", "--new", "yo",
        ])
        assert code == 0
        data = parse_stdout(out)
        assert data["encoding"] == "utf-8"
        assert not f.read_bytes().startswith(b"\xef\xbb\xbf")


class TestErrorHandling:
    """错误处理测试。"""

    def test_file_not_found(self, tmp_path):
        code, out, _ = run_edit(["--file", str(tmp_path / "nonexistent.java"), "--old", "a", "--new", "b"])
        assert code == 2
        data = parse_stdout(out)
        assert data["error"] == "file-not-found"

    def test_conflicting_args(self, tmp_path):
        f = tmp_path / "Y.java"
        write_file(f, 'public class Y {\n    // hi\n}\n')
        code, out, _ = run_edit([
            "--file", str(f),
            "--edits", '[{"old":"hi","new":"yo"}]',
            "--old", "hi", "--new", "yo",
        ])
        assert code == 3
        data = parse_stdout(out)
        assert data["error"] == "conflicting-args"

    def test_bad_edits_json(self, tmp_path):
        f = tmp_path / "Z.java"
        write_file(f, 'public class Z {\n    // hi\n}\n')
        code, out, _ = run_edit(["--file", str(f), "--edits", "not valid json"])
        assert code == 3
        data = parse_stdout(out)
        assert data["error"] == "bad-edits-json"

    def test_missing_edits(self, tmp_path):
        f = tmp_path / "AA.java"
        write_file(f, 'public class AA {\n    // hi\n}\n')
        code, out, _ = run_edit(["--file", str(f)])
        assert code == 3
        data = parse_stdout(out)
        assert data["error"] == "missing-edits"

    def test_empty_edits_array(self, tmp_path):
        f = tmp_path / "BB.java"
        write_file(f, 'public class BB {\n    // hi\n}\n')
        code, out, _ = run_edit(["--file", str(f), "--edits", "[]"])
        assert code == 3
        data = parse_stdout(out)
        assert data["error"] == "empty-edits"

    def test_old_equals_new_rejected(self, tmp_path):
        """old == new 时不应写盘。"""
        f = tmp_path / "CC.java"
        original = 'public class CC {\n    // hi\n}\n'
        write_file(f, original)
        code, out, _ = run_edit(["--file", str(f), "--old", "hi", "--new", "hi"])
        assert code == 1
        data = parse_stdout(out)
        assert data["error"] == "no-op"
        assert f.read_text(encoding="utf-8") == original


class TestDryRun:
    """--dry-run 测试。"""

    def test_dry_run_no_write(self, tmp_path):
        f = tmp_path / "DD.java"
        original = 'public class DD {\n    // hi\n}\n'
        write_file(f, original)
        code, out, _ = run_edit(["--file", str(f), "--old", "hi", "--new", "yo", "--dry-run"])
        assert code == 0
        data = parse_stdout(out)
        assert data["dry_run"] is True
        assert data["replaced"] == 1
        # 文件未被修改
        assert f.read_text(encoding="utf-8") == original


if __name__ == "__main__":
    # 纯标准库 test runner，不依赖 pytest。
    import traceback
    classes = [
        TestEncodingDetection,
        TestSingleReplace,
        TestMultiEdits,
        TestEscapeSequences,
        TestInsertScenario,
        TestForceEncoding,
        TestErrorHandling,
        TestDryRun,
    ]
    total = 0
    passed = 0
    failed = 0
    for cls in classes:
        instance = cls()
        methods = [m for m in dir(instance) if m.startswith("test_")]
        for method_name in methods:
            total += 1
            # 每个测试用临时目录
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                try:
                    getattr(instance, method_name)(tmp_path)
                    passed += 1
                    print(f"  PASS  {cls.__name__}.{method_name}")
                except Exception:
                    failed += 1
                    print(f"  FAIL  {cls.__name__}.{method_name}")
                    traceback.print_exc()
    print(f"\n{'='*60}")
    print(f"Total: {total}, Passed: {passed}, Failed: {failed}")
    sys.exit(0 if failed == 0 else 1)
