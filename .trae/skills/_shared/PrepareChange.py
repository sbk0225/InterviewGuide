#!/usr/bin/env python3
"""
ai-prepare-change 的确定性辅助脚本。

职责：
1. 调用同目录下 MarkDocsDown.py 转换输入 Word/Excel/PDF。
2. 定位根 Markdown、转换 resources 目录和递归解析出的 Markdown。
3. 创建最终规范化输出骨架：一个主 Markdown + 一个处理说明 Markdown + 一个扁平 resources 目录。
4. 输出 JSON manifest，供 agent 后续阅读、归并、拷贝资源使用。

本脚本不负责理解需求、解释图片或生成最终正文。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _utils import sanitize_filename  # noqa: E402


SUPPORTED_SUFFIXES = {
    ".docx",
    ".docm",
    ".dotx",
    ".dotm",
    ".doc",
    ".xlsx",
    ".xlsm",
    ".xltx",
    ".xltm",
    ".xls",
    ".pdf",
}

SCRIPT_DIR = Path(__file__).resolve().parent
SKILLS_DIR = SCRIPT_DIR.parent
DEFAULT_TEMPLATE = SKILLS_DIR / "ai-prepare-change" / "assets" / "enterprise-telecom-requirement-template.md"
DEFAULT_PROCESSING_REPORT_TEMPLATE = (
    SKILLS_DIR / "ai-prepare-change" / "assets" / "processing-report-template.md"
)


class PrepareChangeError(Exception):
    """准备规范化需求文档失败。"""


def ensure_supported_input(path: Path) -> None:
    if not path.exists():
        raise PrepareChangeError(f"输入文件不存在: {path}")
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise PrepareChangeError(
            f"不支持的输入格式: {path.suffix or '<无扩展名>'}；当前支持 Word/Excel/PDF 文档"
        )


def converted_root_for(input_path: Path) -> Path:
    stem = sanitize_filename(input_path.stem)
    return input_path.parent / stem


def converted_markdown_for(input_path: Path) -> Path:
    root = converted_root_for(input_path)
    return root / f"{sanitize_filename(input_path.stem)}.md"


def default_output_dir_for(input_path: Path) -> Path:
    return input_path.parent / f"{sanitize_filename(input_path.stem)}_prepared"


def default_output_markdown_for(input_path: Path, output_dir: Path) -> Path:
    return output_dir / f"{sanitize_filename(input_path.stem)}.md"


def default_processing_report_for(input_path: Path, output_dir: Path) -> Path:
    return output_dir / f"{sanitize_filename(input_path.stem)}_处理说明.md"


def run_markdocsdown(input_path: Path, max_recursion_depth: int) -> None:
    markdocsdown = SCRIPT_DIR / "MarkDocsDown.py"
    if not markdocsdown.is_file():
        raise PrepareChangeError(f"未找到 MarkDocsDown.py: {markdocsdown}")

    completed = subprocess.run(
        [
            sys.executable,
            str(markdocsdown),
            str(input_path),
            "--max-recursion-depth",
            str(max_recursion_depth),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        detail = "\n".join(part for part in [completed.stdout.strip(), completed.stderr.strip()] if part)
        raise PrepareChangeError(f"MarkDocsDown 转换失败: {input_path}" + (f"\n{detail}" if detail else ""))


def collect_markdown_files(root: Path) -> List[Path]:
    if not root.is_dir():
        return []
    return sorted(path for path in root.rglob("*.md") if path.is_file())


def collect_resource_files(resources_dir: Path) -> List[Path]:
    if not resources_dir.is_dir():
        return []
    return sorted(path for path in resources_dir.rglob("*") if path.is_file())


def relative_paths(paths: List[Path], base: Path) -> List[str]:
    return [path.relative_to(base).as_posix() for path in paths]


def ensure_output_skeleton(
    input_path: Path,
    output_dir: Optional[Path],
    template_path: Path,
    processing_report_template_path: Path,
    clean_output: bool = False,
) -> Dict[str, Path]:
    target_dir = output_dir or default_output_dir_for(input_path)
    target_md = default_output_markdown_for(input_path, target_dir)
    target_processing_report = default_processing_report_for(input_path, target_dir)
    target_resources = target_dir / "resources"

    if clean_output and target_dir.exists():
        shutil.rmtree(target_dir)

    target_dir.mkdir(parents=True, exist_ok=True)
    target_resources.mkdir(parents=True, exist_ok=True)

    if not template_path.is_file():
        raise PrepareChangeError(f"未找到输出模板: {template_path}")
    if not processing_report_template_path.is_file():
        raise PrepareChangeError(f"未找到处理说明模板: {processing_report_template_path}")
    if not target_md.exists():
        shutil.copyfile(template_path, target_md)
    if not target_processing_report.exists():
        shutil.copyfile(processing_report_template_path, target_processing_report)

    return {
        "output_dir": target_dir,
        "output_markdown": target_md,
        "output_processing_report": target_processing_report,
        "output_resources": target_resources,
    }


def build_manifest(
    input_path: Path,
    output_dir: Optional[Path],
    template_path: Path,
    processing_report_template_path: Path,
    max_recursion_depth: int,
    skip_convert: bool,
    clean_output: bool,
) -> Dict[str, Any]:
    source = input_path.expanduser().resolve()
    ensure_supported_input(source)

    if not skip_convert:
        run_markdocsdown(source, max_recursion_depth=max_recursion_depth)

    conversion_root = converted_root_for(source)
    root_markdown = converted_markdown_for(source)
    resources_dir = conversion_root / "resources"
    if not root_markdown.is_file():
        raise PrepareChangeError(f"转换后未找到根 Markdown: {root_markdown}")

    output = ensure_output_skeleton(
        source,
        output_dir,
        template_path,
        processing_report_template_path,
        clean_output=clean_output,
    )
    markdown_files = collect_markdown_files(conversion_root)
    resource_files = collect_resource_files(resources_dir)

    return {
        "input_file": str(source),
        "conversion": {
            "root_dir": str(conversion_root),
            "root_markdown": str(root_markdown),
            "resources_dir": str(resources_dir),
            "markdown_files": relative_paths(markdown_files, conversion_root),
            "resource_files": relative_paths(resource_files, conversion_root),
        },
        "output": {
            "dir": str(output["output_dir"]),
            "markdown": str(output["output_markdown"]),
            "processing_report": str(output["output_processing_report"]),
            "resources_dir": str(output["output_resources"]),
            "template": str(template_path),
            "processing_report_template": str(processing_report_template_path),
        },
        "rules": {
            "final_output_shape": "one main markdown, one processing report markdown, plus one flat resources directory",
            "final_resources_must_be_flat": True,
            "max_recursion_depth": max_recursion_depth,
            "clean_output": clean_output,
        },
    }


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PrepareChange: 调用 MarkDocsDown 并创建 ai-prepare-change 输出骨架"
    )
    parser.add_argument("input_file", help="输入 Word/Excel/PDF 文档路径")
    parser.add_argument("--output-dir", help="规范化需求文档输出目录；默认 <输入文件名>_prepared")
    parser.add_argument("--template", default=str(DEFAULT_TEMPLATE), help="输出模板路径")
    parser.add_argument(
        "--processing-report-template",
        default=str(DEFAULT_PROCESSING_REPORT_TEMPLATE),
        help="处理说明模板路径",
    )
    parser.add_argument("--max-recursion-depth", type=int, default=3, help="传递给 MarkDocsDown 的最大递归深度")
    parser.add_argument("--skip-convert", action="store_true", help="跳过 MarkDocsDown，仅基于已有转换目录生成 manifest")
    parser.add_argument("--clean-output", action="store_true", help="生成骨架前先清空输出目录，避免旧资源和旧 Markdown 残留")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        manifest = build_manifest(
            Path(args.input_file),
            Path(args.output_dir).expanduser().resolve() if args.output_dir else None,
            Path(args.template).expanduser().resolve(),
            Path(args.processing_report_template).expanduser().resolve(),
            max_recursion_depth=args.max_recursion_depth,
            skip_convert=args.skip_convert,
            clean_output=args.clean_output,
        )
    except PrepareChangeError as exc:
        print(f"[PrepareChange] 错误: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
