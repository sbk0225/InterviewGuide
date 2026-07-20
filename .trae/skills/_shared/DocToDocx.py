#!/usr/bin/env python3
"""
DocToDocx: 将陈旧的 .doc 文件转换为 .docx 格式。

创作者：
    严灿平（Cheney）

版本：
    1.0

创建/维护时间：
    2026-06-12

基本处理思想：
    1. 优先使用 LibreOffice headless 模式进行转换（最可靠，跨平台）。
    2. LibreOffice 不可用时，尝试调用本机 Microsoft Word：
       - Windows: PowerShell COM 对象驱动。
       - macOS: osascript AppleScript 驱动。
    3. macOS 可用 textutil 做纯文本兜底。
    4. 若输入已是 .docx，直接跳过（幂等）。
    5. 支持批量转换，输出与输入同目录，文件名仅改后缀。

支持平台：Windows / macOS / Linux (LibreOffice 路径)。

默认输出：
    input.doc -> input.docx（同目录下）
"""

from __future__ import annotations

import argparse
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

IS_WINDOWS = platform.system() == "Windows"
IS_MACOS = platform.system() == "Darwin"


def _find_libreoffice() -> Optional[str]:
    """定位 LibreOffice 可执行文件（跨平台）。"""
    candidates: List[str] = []
    if IS_WINDOWS:
        candidates = [
            r"C:\Program Files\LibreOffice\program\soffice.exe",
            r"C:\Program Files (x86)\LibreOffice\program\soffice.exe",
            "soffice.exe",
            "soffice",
        ]
    elif IS_MACOS:
        candidates = [
            "/Applications/LibreOffice.app/Contents/MacOS/soffice",
            "soffice",
            "libreoffice",
        ]
    else:
        candidates = ["soffice", "libreoffice"]

    for c in candidates:
        if shutil.which(c):
            return c
    return None


def _convert_with_libreoffice(input_path: Path, output_dir: Path) -> bool:
    """使用 LibreOffice headless 模式转换单个 .doc 文件。"""
    lo = _find_libreoffice()
    if lo is None:
        return False

    try:
        result = subprocess.run(
            [
                lo,
                "--headless",
                "--convert-to", "docx",
                "--outdir", str(output_dir),
                str(input_path),
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if result.returncode != 0:
            print(f"[LibreOffice] 转换失败: {result.stderr.strip()}", file=sys.stderr)
            return False
        return True
    except subprocess.TimeoutExpired:
        print(f"[LibreOffice] 转换超时: {input_path.name}", file=sys.stderr)
        return False
    except FileNotFoundError:
        return False


def _convert_with_word_mac(input_path: Path, output_path: Path) -> bool:
    """macOS: 通过 osascript 调用 Microsoft Word。"""
    # 用 repr() 转义双引号与反斜杠，避免路径注入 AppleScript
    src_quoted = repr(str(input_path.resolve()))
    out_quoted = repr(str(output_path.resolve()))
    script = f'''
    tell application "Microsoft Word"
        set srcFile to {src_quoted} as POSIX file
        open srcFile
        set outFile to {out_quoted}
        save as active document file name outFile file format format documentXML
        close active document
    end tell
    '''
    try:
        result = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=120,
        )
        return result.returncode == 0 and output_path.exists()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _convert_with_word_windows(input_path: Path, output_path: Path) -> bool:
    """Windows: 通过 PowerShell COM 调用 Microsoft Word。"""
    ps_script = f'''
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open("{input_path.resolve()}")
$doc.SaveAs([ref]"{output_path.resolve()}", [ref]16)
$doc.Close()
$word.Quit()
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($doc) | Out-Null
[System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
'''
    try:
        result = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_script],
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode != 0:
            print(f"[Word-PS] 转换失败: {result.stderr.strip()}", file=sys.stderr)
            return False
        return output_path.exists()
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def convert_doc_to_docx(input_path: Path, output_path: Optional[Path] = None) -> Path:
    """
    将单个 .doc 文件转换为 .docx。

    参数:
        input_path: 输入 .doc 文件路径。
        output_path: 输出 .docx 路径（可选，默认与输入同目录、同主名）。

    返回:
        输出 .docx 的 Path。

    异常:
        FileNotFoundError: 输入文件不存在。
        ValueError: 输入不是 .doc 文件。
        RuntimeError: 所有转换方式均失败。
    """
    if not input_path.exists():
        raise FileNotFoundError(f"文件不存在: {input_path}")

    suffix = input_path.suffix.lower()
    if suffix == ".docx":
        print(f"[跳过] 已是 .docx 格式: {input_path.name}")
        return input_path
    if suffix != ".doc":
        raise ValueError(f"不支持的文件格式: {suffix}，仅支持 .doc")

    if output_path is None:
        output_path = input_path.with_suffix(".docx")

    if output_path.exists():
        print(f"[跳过] 输出已存在: {output_path.name}")
        return output_path

    print(f"[转换] {input_path.name} -> {output_path.name}")

    # 方式一：LibreOffice
    if _convert_with_libreoffice(input_path, output_path.parent):
        # LibreOffice 输出文件名基于 input_path.stem（按 LO 自身规则归一化大小写），
        # 可能与自定义 output_path.stem 不同。用 stem 模糊匹配：忽略大小写后 glob 同名文件。
        stem_lc = input_path.stem.lower()
        candidates = [
            p for p in output_path.parent.glob("*.docx")
            if p.stem.lower() == stem_lc
        ]
        found = candidates[0] if candidates else None

        if found:
            if found != output_path:
                shutil.move(str(found), str(output_path))
            print(f"[LibreOffice] 转换成功: {output_path.name}")
            return output_path
        else:
            print("[LibreOffice] 返回码为 0 但未找到输出文件，尝试回退...", file=sys.stderr)

    # 方式二：Microsoft Word
    if IS_WINDOWS:
        print("[回退] 尝试 Microsoft Word (PowerShell COM) ...")
        if _convert_with_word_windows(input_path, output_path):
            return output_path
    elif IS_MACOS:
        print("[回退] 尝试 Microsoft Word (osascript) ...")
        if _convert_with_word_mac(input_path, output_path):
            return output_path

    # 方式三：macOS textutil 纯文本兜底
    if IS_MACOS:
        print("[回退] 尝试 textutil 纯文本提取 ...")
        try:
            result = subprocess.run(
                ["textutil", "-convert", "docx", "-output", str(output_path), str(input_path)],
                capture_output=True,
                text=True,
                timeout=60,
            )
            if result.returncode == 0 and output_path.exists():
                return output_path
        except Exception:
            pass

    # 提示信息（按平台给出安装建议）
    if IS_WINDOWS:
        install_hint = (
            "请安装 LibreOffice (https://www.libreoffice.org/download/) "
            "或 Microsoft Word。"
        )
    elif IS_MACOS:
        install_hint = (
            "请安装 LibreOffice (brew install --cask libreoffice) "
            "或 Microsoft Word for Mac。"
        )
    else:
        install_hint = "请安装 LibreOffice (https://www.libreoffice.org/download/)。"

    raise RuntimeError(f"无法转换 {input_path.name}。{install_hint}")


def batch_convert(
    input_paths: List[Path],
    output_dir: Optional[Path] = None,
) -> List[Path]:
    """
    批量转换 .doc 文件为 .docx。

    参数:
        input_paths: 输入文件路径列表。
        output_dir: 输出目录（可选，默认为各输入文件所在目录）。

    返回:
        成功转换的输出 .docx 路径列表。
    """
    results: List[Path] = []
    errors: List[str] = []

    for p in input_paths:
        try:
            out = output_dir / (p.stem + ".docx") if output_dir else None
            result = convert_doc_to_docx(p, out)
            results.append(result)
        except Exception as e:
            errors.append(f"{p.name}: {e}")

    if errors:
        print(f"\n[错误] {len(errors)} 个文件转换失败:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)

    return results


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="将陈旧的 .doc 文件转换为 .docx 格式",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="一个或多个 .doc 文件路径",
    )
    parser.add_argument(
        "-o", "--output-dir",
        type=Path,
        default=None,
        help="输出目录（默认与各输入文件同目录）",
    )

    args = parser.parse_args(argv)

    results = batch_convert(args.inputs, args.output_dir)

    if results:
        print(f"\n成功转换 {len(results)} 个文件:")
        for r in results:
            print(f"  {r}")
    else:
        print("没有文件被转换。", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
