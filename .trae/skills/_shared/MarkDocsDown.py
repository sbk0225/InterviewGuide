#!/usr/bin/env python3
"""
MarkDocsDown: Word/Excel/PDF 文档转 Markdown，并抽取图片与嵌入文档。

创作者：
    严灿平（Cheney）

版本：
    1.4

创建/维护时间：
    2026-06-11 / 2026-06-22

基本处理思想：
    1. 保持原始文档的可追溯结构：正文、表格、图片、嵌入附件分别转换或抽取。
    2. Markdown 只承载可文本化的信息；图片和未解析附件落入同级 resources 目录。
    3. Word/OpenXML 直接解析 package XML；旧版 .doc 优先通过 DocToDocx.py 桥接到 .docx（跨平台），失败时纯文本兜底。
    4. Excel 按工作表读取有效单元格区域，并转换为 Markdown 表格。
    5. 递归处理 resources 直属 Word/Excel/PDF/Visio/ZIP 附件，避免深层目录无限扩散。
    6. 对超大图片只沿贯穿空白走廊拆分，降低后续视觉识别难度，同时避免切断内容。

默认输出：
    input.docx -> input/input.md
    input.xlsx -> input/input.md
    资源目录    -> input/resources/

支持 Word(.docx/.docm/.dotx/.dotm/.doc)、Excel(.xlsx/.xlsm/.xltx/.xltm/.xls)、PDF(.pdf)、Visio(.vsdx/.vsdm) 和 ZIP(.zip)。
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import venv
import zipfile
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional, Set
from urllib.parse import unquote
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _utils import sanitize_filename  # noqa: E402


NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "o": "urn:schemas-microsoft-com:office:office",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "v": "urn:schemas-microsoft-com:vml",
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
}

__author__ = "严灿平（Cheney）"
__created_at__ = "2026-06-11"
__updated_at__ = "2026-06-22"
VERSION = "1.4"
VERSION_NOTE = "新增 OLE2 魔数识别：.bin 内嵌旧版 Office 文档自动推断为 .doc/.xls/.ppt。"

RUNTIME_PYTHON_DEPENDENCIES = (
    ("openpyxl", "openpyxl"),
    ("xlrd", "xlrd"),
    ("olefile", "olefile"),
    ("PIL", "Pillow"),
    ("numpy", "numpy"),
    ("aspose.imaging", "aspose-imaging-python-net"),
    ("fitz", "PyMuPDF"),
)

REQUIRED_PYTHON_MINOR_MIN = 12
REQUIRED_PYTHON_MINOR_MAX_EXCLUSIVE = 15
PIP_FALLBACK_VENV_DIR = Path.home() / ".cache" / "markdocsdown-venv"
PIP_INSTALL_TIMEOUT_SECONDS = 600
PIP_PROBE_TIMEOUT_SECONDS = 30


def _load_doctodocx():
    """加载同目录下的 DocToDocx 模块；不可用时返回 None。"""
    try:
        spec = importlib.util.spec_from_file_location(
            "DocToDocx",
            Path(__file__).resolve().parent / "DocToDocx.py",
        )
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    except Exception:
        return None

REL_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
REL_PACKAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/package"
REL_OLE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/oleObject"
OPENXML_WORD_SUFFIXES = {".docx", ".docm", ".dotx", ".dotm"}
LEGACY_WORD_SUFFIXES = {".doc"}
SUPPORTED_SUFFIXES = OPENXML_WORD_SUFFIXES | LEGACY_WORD_SUFFIXES
OPENXML_EXCEL_SUFFIXES = {".xlsx", ".xlsm", ".xltx", ".xltm"}
LEGACY_EXCEL_SUFFIXES = {".xls"}
EXCEL_SUFFIXES = OPENXML_EXCEL_SUFFIXES | LEGACY_EXCEL_SUFFIXES
PDF_SUFFIXES = {".pdf"}
VISIO_SUFFIXES = {".vsdx", ".vsdm"}
ZIP_SUFFIXES = {".zip"}
OLE_MAGIC = bytes.fromhex("d0cf11e0a1b11ae1")
VECTOR_IMAGE_SUFFIXES = {".emf", ".wmf"}
SPLIT_IMAGE_SUFFIXES = {".bmp", ".gif", ".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}
IMAGE_SPLIT_MIN_BYTES = 20 * 1024
IMAGE_SPLIT_MIN_PIXELS = 8_000_000
IMAGE_SPLIT_MAX_PART_PIXELS = 3_000_000
IMAGE_SPLIT_MAX_PARTS = 4
IMAGE_SPLIT_MIN_CORRIDOR_WIDTH = 40

INLINE_MARKDOWN_LINK_RE = re.compile(
    r"(?<!!)(?P<prefix>\[[^\]\r\n]*\]\(\s*)"
    r"(?P<destination><[^>\r\n]+>|[^\s)\r\n]+)"
    r"""(?P<suffix>(?:\s+(?:"[^"\r\n]*"|'[^'\r\n]*'|\([^)\r\n]*\)))?\s*\))"""
)

CONTENT_TYPE_EXTENSIONS = {
    "image/bmp": ".bmp",
    "image/gif": ".gif",
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/tiff": ".tiff",
    "image/x-emf": ".emf",
    "image/x-wmf": ".wmf",
    "application/msword": ".doc",
    "application/vnd.ms-excel": ".xls",
    "application/vnd.ms-powerpoint": ".ppt",
    "application/vnd.openxmlformats-officedocument.oleObject": ".bin",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.template": ".dotx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.template": ".xltx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
    "application/vnd.openxmlformats-officedocument.presentationml.slideshow": ".ppsx",
    "application/vnd.openxmlformats-officedocument.presentationml.template": ".potx",
    "application/pdf": ".pdf",
    "application/zip": ".zip",
    "application/x-zip-compressed": ".zip",
    "application/vnd.ms-visio.drawing": ".vsdx",
    "application/vnd.ms-visio.drawing.macroEnabled.12": ".vsdm",
}


class ConversionError(Exception):
    """文档转换失败。kind 用于 main() 区分环境错误与运行错误。"""

    def __init__(self, message: str, kind: str = "runtime") -> None:
        super().__init__(message)
        self.kind = kind


class Relationship(NamedTuple):
    """OpenXML relationships 文件中的一条引用关系。"""

    rel_id: str
    rel_type: str
    target: str
    target_mode: str


class Resource(NamedTuple):
    """抽取到 resources 目录或外部链接中的一个可引用资源。"""

    filename: str
    path: Path
    markdown_link: str
    part_name: str


class OleNativePayload(NamedTuple):
    """从 Ole10Native 流中解析出的原始文件名和二进制内容。"""

    filename: str
    payload: bytes


class EmbeddedPayload(NamedTuple):
    """统一描述嵌入对象解包后的文件名、内容和扩展名线索。"""

    filename_hint: Optional[str]
    payload: bytes
    extension_hint: Optional[str]


class ConversionResult(NamedTuple):
    """单个文档转换后的 Markdown、资源目录和抽取资源清单。"""

    markdown_path: Path
    resources_dir: Path
    images: List[Path]
    embedded_documents: List[Path]


def q(name: str) -> str:
    """把带前缀的 XML 名称转换为 ElementTree 可查询的 QName。"""

    prefix, tag = name.split(":", 1)
    return f"{{{NS[prefix]}}}{tag}"


def attr(element: ET.Element, name: str) -> Optional[str]:
    """读取带命名空间的 XML 属性。"""

    return element.attrib.get(q(name))


def local_name(tag: str) -> str:
    """从 QName 或普通标签中取本地标签名。"""

    if "}" in tag:
        return tag.rsplit("}", 1)[1]
    return tag


# sanitize_filename is imported from _shared/_utils.py at module top.


def markdown_relpath(target: Path, base_dir: Path) -> str:
    """生成 Markdown 链接使用的 POSIX 风格相对路径。"""

    return os.path.relpath(target, base_dir).replace(os.sep, "/")


def escape_table_cell(text: str) -> str:
    """转义 Markdown 表格单元格中的管道符和换行。"""

    return text.replace("|", "\\|").replace("\n", "<br>").strip()


def is_supported_word(path: Path) -> bool:
    """判断路径后缀是否属于支持的 Word 格式。"""

    return path.suffix.lower() in SUPPORTED_SUFFIXES


def is_openxml_word(path: Path) -> bool:
    """判断路径后缀是否属于 Word/OpenXML 格式。"""

    return path.suffix.lower() in OPENXML_WORD_SUFFIXES


def is_legacy_word(path: Path) -> bool:
    """判断路径后缀是否属于旧版二进制 Word 格式。"""

    return path.suffix.lower() in LEGACY_WORD_SUFFIXES


def is_supported_excel(path: Path) -> bool:
    """判断路径后缀是否属于支持的 Excel 格式。"""

    return path.suffix.lower() in EXCEL_SUFFIXES


def is_openxml_excel(path: Path) -> bool:
    """判断路径后缀是否属于 Excel/OpenXML 格式。"""

    return path.suffix.lower() in OPENXML_EXCEL_SUFFIXES


def is_legacy_excel(path: Path) -> bool:
    """判断路径后缀是否属于旧版二进制 Excel 格式。"""

    return path.suffix.lower() in LEGACY_EXCEL_SUFFIXES


def is_supported_pdf(path: Path) -> bool:
    """判断路径后缀是否为 PDF 格式。"""

    return path.suffix.lower() in PDF_SUFFIXES


def is_supported_visio(path: Path) -> bool:
    """判断路径后缀是否为支持的 Visio 格式。"""

    return path.suffix.lower() in VISIO_SUFFIXES


def is_supported_archive(path: Path) -> bool:
    """判断路径后缀是否为需要展开处理的归档格式。"""

    return path.suffix.lower() in ZIP_SUFFIXES


def is_supported_document(path: Path) -> bool:
    """判断路径是否为可递归转换的 Word/Excel/PDF/Visio 文档。"""

    return is_supported_word(path) or is_supported_excel(path) or is_supported_pdf(path) or is_supported_visio(path)


def is_processable_tree_file(path: Path) -> bool:
    """判断路径是否可在递归树中处理：文档或 zip 容器。"""

    return is_supported_document(path) or is_supported_archive(path)


def should_process_tree_file(path: Path) -> bool:
    """判断递归扫描是否应处理该文件。"""

    if is_supported_visio(path) and path.with_suffix(".png").is_file():
        return False
    return is_processable_tree_file(path)


def default_directory_output_path(input_path: Path) -> Path:
    """按默认规则生成 Markdown 输出路径：input/input.md。"""

    stem = sanitize_filename(input_path.stem)
    return input_path.parent / stem / f"{stem}.md"


def default_resources_dir(output_path: Path) -> Path:
    """按默认规则生成 Markdown 同级 resources 目录。"""

    return output_path.parent / "resources"


def module_available(module_name: str) -> bool:
    """检测可选运行时依赖是否可 import。"""

    try:
        return importlib.util.find_spec(module_name) is not None
    except (ImportError, ValueError):
        return False


def missing_runtime_packages() -> List[str]:
    """返回当前环境缺失的 Python 包名列表。"""

    return [
        package_name
        for module_name, package_name in RUNTIME_PYTHON_DEPENDENCIES
        if not module_available(module_name)
    ]


PIP_INSTALL_TIMEOUT_SECONDS = 600
PIP_PROBE_TIMEOUT_SECONDS = 30


def install_python_packages(packages: List[str]) -> None:
    """用当前 Python 解释器安装缺失依赖；PEP 668 受限时回退到本地 venv。"""

    if not packages:
        return

    print(f"[MarkDocsDown] Installing missing Python dependencies: {', '.join(packages)}", file=sys.stderr)
    try:
        completed = subprocess.run(
            [sys.executable, "-m", "pip", "install", *packages],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=PIP_INSTALL_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise ConversionError(
            f"pip 安装超时（>{PIP_INSTALL_TIMEOUT_SECONDS}s）: {', '.join(packages)}",
            kind="environment",
        ) from exc
    except OSError as exc:
        raise ConversionError("无法调用 pip 自动安装依赖", kind="environment") from exc

    if completed.returncode == 0:
        return

    detail = (completed.stderr or completed.stdout).strip()
    if _is_externally_managed_environment_error(detail):
        print(
            "[MarkDocsDown] 检测到系统 Python 受 PEP 668 保护，改用本地 venv 安装依赖。",
            file=sys.stderr,
        )
        try:
            install_python_packages_into_venv(packages)
        except ConversionError as venv_error:
            if sys.platform == "win32":
                venv_hint = (
                    "py -3.13 -m venv .venv && .venv\\Scripts\\activate && "
                    "python -m pip install openpyxl xlrd olefile Pillow numpy "
                    "aspose-imaging-python-net PyMuPDF"
                )
            else:
                venv_hint = (
                    "python3 -m venv .venv && source .venv/bin/activate && "
                    "python -m pip install openpyxl xlrd olefile Pillow numpy "
                    "aspose-imaging-python-net PyMuPDF"
                )
            raise ConversionError(
                "自动安装 Python 依赖失败：系统 Python 受 PEP 668 保护，且 venv 兜底也未成功。"
                f" venv 错误: {venv_error}"
                f" 可执行: {venv_hint} 后再运行本脚本。",
                kind="environment",
            ) from venv_error
        return

    raise ConversionError(
        "自动安装 Python 依赖失败" + (f": {detail}" if detail else ""),
        kind="environment",
    )


def _is_externally_managed_environment_error(detail: str) -> bool:
    """判断 pip 失败是否由 PEP 668 externally-managed-environment 触发。"""

    if not detail:
        return False
    lowered = detail.lower()
    if "externally-managed-environment" in lowered:
        return True
    if "this environment is externally managed" in lowered:
        return True
    return False


def _venv_python_executable(venv_dir: Path) -> Path:
    """按操作系统返回 venv 内 Python 解释器路径（macOS/Linux 用 bin/python）。"""

    if sys.platform == "win32":
        return venv_dir / "Scripts" / "python.exe"
    return venv_dir / "bin" / "python"


def _run_pip_in_venv(venv_python: Path, packages: List[str]) -> subprocess.CompletedProcess:
    """在指定 venv 解释器中调用 pip install。"""

    return subprocess.run(
        [str(venv_python), "-m", "pip", "install", *packages],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
        timeout=PIP_INSTALL_TIMEOUT_SECONDS,
    )


def _venv_has_pip(venv_python: Path) -> bool:
    """验证 venv 内的 python -m pip 可用；不可用时返回 False。"""

    try:
        completed = subprocess.run(
            [str(venv_python), "-m", "pip", "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=PIP_PROBE_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return completed.returncode == 0


def install_python_packages_into_venv(packages: List[str], venv_dir: Path = PIP_FALLBACK_VENV_DIR) -> Path:
    """在本地 venv 中安装依赖，并把 venv site-packages 加入当前进程 sys.path。"""

    if not packages:
        return Path(venv_dir).expanduser().resolve()

    venv_dir = Path(venv_dir).expanduser().resolve()
    venv_python = _venv_python_executable(venv_dir)

    if not venv_dir.is_dir():
        print(f"[MarkDocsDown] 创建本地 venv: {venv_dir}", file=sys.stderr)
        try:
            venv.EnvBuilder(with_pip=True, upgrade_deps=False).create(str(venv_dir))
        except Exception as exc:
            raise ConversionError(f"创建 venv 失败: {venv_dir}", kind="environment") from exc

    if not venv_python.is_file():
        raise ConversionError(f"venv Python 解释器不存在: {venv_python}", kind="environment")

    if not _venv_has_pip(venv_python):
        raise ConversionError(
            f"venv 内未找到 pip: {venv_python}。"
            " 请先确保 python3-venv / python3.x-venv 已安装，或手动创建 venv 后重试。",
            kind="environment",
        )

    completed = _run_pip_in_venv(venv_python, packages)
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout).strip()
        raise ConversionError(
            "venv 内安装依赖失败" + (f": {detail}" if detail else ""),
            kind="environment",
        )

    site_packages = _venv_site_packages(venv_python)
    if site_packages and site_packages.is_dir():
        site_packages_str = str(site_packages)
        if site_packages_str not in sys.path:
            sys.path.insert(0, site_packages_str)
        print(
            f"[MarkDocsDown] venv site-packages 已加入 sys.path: {site_packages}",
            file=sys.stderr,
        )
    else:
        raise ConversionError(f"未能定位 venv site-packages: {venv_dir}", kind="environment")

    _verify_packages_importable(packages)
    return venv_dir


def _venv_site_packages(venv_python: Path) -> Optional[Path]:
    """让 venv 内的 python 告知它真正的 site-packages 路径。"""

    try:
        completed = subprocess.run(
            [str(venv_python), "-c", "import site; print(site.getsitepackages()[0])"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            timeout=PIP_PROBE_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None

    if completed.returncode != 0 or not completed.stdout.strip():
        return None

    return Path(completed.stdout.strip().splitlines()[-1])


def _verify_packages_importable(packages: List[str]) -> None:
    """重新检测依赖是否可 import；任一缺失即报错。"""

    still_missing = [
        dist_name
        for module_name, dist_name in RUNTIME_PYTHON_DEPENDENCIES
        if dist_name in packages and not module_available(module_name)
    ]
    if still_missing:
        raise ConversionError(
            "venv 安装完成但仍无法 import 以下依赖: " + ", ".join(still_missing),
            kind="environment",
        )


def check_python_version(
    minor_min: int = REQUIRED_PYTHON_MINOR_MIN,
    minor_max_exclusive: int = REQUIRED_PYTHON_MINOR_MAX_EXCLUSIVE,
) -> None:
    """校验当前 Python 是否满足 3.13.x；不满足直接报错并提示修复命令。"""

    version_info = sys.version_info
    actual = f"{version_info.major}.{version_info.minor}.{version_info.micro}"
    required = f"3.{minor_min}.x（小于 3.{minor_max_exclusive}）"
    if version_info.major == 3 and minor_min <= version_info.minor < minor_max_exclusive:
        return

    if sys.platform == "win32":
        py_cmd = "py -3.13"
        install_steps = [
            "  1) 官方安装包: https://www.python.org/downloads/ （选择 Python 3.13.x，安装时勾选 Add to PATH）",
            "  2) pyenv (Windows): pyenv install 3.13 && pyenv global 3.13",
            f"  3) 使用 venv: {py_cmd} -m venv .venv && .venv\\Scripts\\activate && "
            "python -m pip install openpyxl xlrd olefile Pillow numpy aspose-imaging-python-net PyMuPDF",
        ]
    elif sys.platform == "darwin":
        py_cmd = "python3"
        install_steps = [
            "  1) Homebrew: brew install python@3.13 && brew link --overwrite python@3.13",
            "  2) 官方安装包: https://www.python.org/downloads/ （选择 Python 3.13.x）",
            "  3) pyenv: pyenv install 3.13 && pyenv global 3.13",
            f"  4) 使用 venv: {py_cmd} -m venv .venv && source .venv/bin/activate && "
            "python -m pip install openpyxl xlrd olefile Pillow numpy aspose-imaging-python-net PyMuPDF",
        ]
    else:
        py_cmd = "python3"
        install_steps = [
            "  1) 发行版包管理器: 大多数 Linux 发行版提供 python3.13 包（apt/dnf/pacman 等）",
            "  2) 官方安装包: https://www.python.org/downloads/ （选择 Python 3.13.x）",
            "  3) pyenv: pyenv install 3.13 && pyenv global 3.13",
            f"  4) 使用 venv: {py_cmd} -m venv .venv && source .venv/bin/activate && "
            "python -m pip install openpyxl xlrd olefile Pillow numpy aspose-imaging-python-net PyMuPDF",
        ]

    hint_lines = [
        f"[MarkDocsDown] 当前 Python {actual}，需要 {required}。",
        "[MarkDocsDown] 修复方法（任选其一）：",
        *install_steps,
    ]
    raise ConversionError("\n".join(hint_lines), kind="environment")


def ensure_runtime_dependencies() -> None:
    """CLI 启动转换前自动安装缺失的 Python 依赖。"""

    missing = missing_runtime_packages()
    install_python_packages(missing)


@contextlib.contextmanager
def suppress_native_output():
    """静音部分原生库直接写到 stdout/stderr 的诊断信息。"""

    stdout_fd = os.dup(1)
    stderr_fd = os.dup(2)
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull_fd, 1)
        os.dup2(devnull_fd, 2)
        yield
    finally:
        os.dup2(stdout_fd, 1)
        os.dup2(stderr_fd, 2)
        os.close(stdout_fd)
        os.close(stderr_fd)
        os.close(devnull_fd)


def convert_vector_image_to_png(source_path: Path) -> Optional[Path]:
    """用 Python 图像库将 EMF/WMF 转为 PNG；不可用或失败时返回 None。"""

    if source_path.suffix.lower() not in VECTOR_IMAGE_SUFFIXES:
        return None

    try:
        import aspose.imaging as imaging
        from aspose.imaging.imageoptions import (
            EmfRasterizationOptions,
            PngOptions,
            WmfRasterizationOptions,
        )
    except ImportError:
        return None

    output_path = source_path.with_suffix(".png")
    try:
        with suppress_native_output():
            with imaging.Image.load(str(source_path)) as image:
                options = PngOptions()
                if source_path.suffix.lower() == ".emf":
                    raster_options = EmfRasterizationOptions()
                else:
                    raster_options = WmfRasterizationOptions()
                raster_options.page_width = max(1, int(image.width) * 4)
                raster_options.page_height = max(1, int(image.height) * 4)
                options.vector_rasterization_options = raster_options
                image.save(str(output_path), options)
    except Exception:
        return None

    if output_path.is_file() and output_path.stat().st_size > 0:
        return output_path
    return None


def is_supported_split_image(path: Path) -> bool:
    """判断图片格式是否支持安全拆分为局部图。"""

    return path.suffix.lower() in SPLIT_IMAGE_SUFFIXES


def load_rgb_image(path: Path):
    """读取图片并转为白底 RGB，统一后续像素分析。"""

    from PIL import Image

    with Image.open(path) as image:
        image.load()
        if image.mode in {"RGBA", "LA"} or "transparency" in image.info:
            background = Image.new("RGB", image.size, "white")
            alpha = image.convert("RGBA").getchannel("A")
            background.paste(image.convert("RGB"), mask=alpha)
            return background
        return image.convert("RGB")


def image_content_mask(image):
    """生成前景内容掩码，用于寻找可切割的空白走廊。"""

    try:
        import numpy as np
    except ImportError:
        return None

    rgb = np.asarray(image)
    # 忽略非常浅的水印/阴影，保留文字、线条、流程框等主体内容。
    return np.max(255 - rgb, axis=2) > 45


def box_area(box: tuple[int, int, int, int]) -> int:
    """计算图片区域面积。"""

    x1, y1, x2, y2 = box
    return max(0, x2 - x1) * max(0, y2 - y1)


def box_has_content(mask, box: tuple[int, int, int, int]) -> bool:
    """判断给定区域是否包含前景内容。"""

    if mask is None:
        return False

    x1, y1, x2, y2 = box
    if x2 <= x1 or y2 <= y1:
        return False
    return bool(mask[y1:y2, x1:x2].any())


def find_blank_corridors(
    mask,
    box: tuple[int, int, int, int],
    axis: str,
    min_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> List[tuple[int, int]]:
    """查找贯穿区域、完全不包含前景像素的水平或垂直空白带。"""

    if mask is None:
        return []
    if axis not in {"x", "y"}:
        raise ValueError(f"不支持的切分轴: {axis}")

    x1, y1, x2, y2 = box
    if x2 <= x1 or y2 <= y1:
        return []

    region = mask[y1:y2, x1:x2]
    occupied = region.any(axis=0 if axis == "x" else 1)
    length = len(occupied)
    min_width = max(1, min_width)

    corridors: List[tuple[int, int]] = []
    start: Optional[int] = None
    for index in range(length + 1):
        is_blank = index < length and not bool(occupied[index])
        if is_blank and start is None:
            start = index
            continue
        if is_blank or start is None:
            continue

        end = index
        if end - start >= min_width:
            before_has_content = bool(occupied[:start].any())
            after_has_content = bool(occupied[end:].any())
            if before_has_content and after_has_content:
                offset = x1 if axis == "x" else y1
                corridors.append((offset + start, offset + end))
        start = None
    return corridors


def split_box_at_corridor(
    mask,
    box: tuple[int, int, int, int],
    axis: str,
    corridor: tuple[int, int],
) -> Optional[tuple[tuple[int, int, int, int], tuple[int, int, int, int]]]:
    """在空白带两侧切分，并让两张图片都保留完整空白带作为边距。"""

    x1, y1, x2, y2 = box
    start, end = corridor
    if axis == "x":
        first = (x1, y1, end, y2)
        second = (start, y1, x2, y2)
    else:
        first = (x1, y1, x2, end)
        second = (x1, start, x2, y2)

    if not box_has_content(mask, first) or not box_has_content(mask, second):
        return None
    return first, second


def best_corridor_split(
    mask,
    box: tuple[int, int, int, int],
    min_corridor_width: int,
) -> Optional[tuple[tuple[int, int, int, int], tuple[int, int, int, int]]]:
    """从候选空白走廊中选择面积最均衡的切分方案。"""

    candidates = []
    for axis in ("y", "x"):
        for corridor in find_blank_corridors(mask, box, axis, min_corridor_width):
            split = split_box_at_corridor(mask, box, axis, corridor)
            if not split:
                continue
            first, second = split
            balance = abs(box_area(first) - box_area(second))
            corridor_width = corridor[1] - corridor[0]
            candidates.append((balance, -corridor_width, first, second))

    if not candidates:
        return None
    _, _, first, second = min(candidates, key=lambda item: (item[0], item[1]))
    return first, second


def split_boxes_by_blank_corridors(
    mask,
    initial_box: tuple[int, int, int, int],
    max_part_pixels: int,
    max_parts: int,
    min_corridor_width: int,
) -> List[tuple[int, int, int, int]]:
    """迭代拆分图片区域，直到满足单块像素上限或达到最大块数。"""

    regions = [initial_box]
    max_parts = max(1, max_parts)
    max_part_pixels = max(1, max_part_pixels)

    while len(regions) < max_parts:
        selected = None
        for index in sorted(range(len(regions)), key=lambda item: box_area(regions[item]), reverse=True):
            region = regions[index]
            if box_area(region) <= max_part_pixels:
                continue
            split = best_corridor_split(mask, region, min_corridor_width)
            if split:
                selected = index, split
                break

        if selected is None:
            break

        index, (first, second) = selected
        regions[index : index + 1] = [first, second]

    return sorted(regions, key=lambda item: (item[1], item[0], item[3], item[2]))


def split_large_image_file(
    image_path: Path | str,
    min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
    min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
    max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
    max_parts: int = IMAGE_SPLIT_MAX_PARTS,
    min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> List[Path]:
    """仅沿贯穿空白走廊拆分大图；找不到安全走廊时不拆分。"""

    source = Path(image_path)
    if not source.is_file() or not is_supported_split_image(source):
        return []
    if source.stat().st_size < min_bytes:
        return []

    try:
        image = load_rgb_image(source)
    except Exception:
        return []

    width, height = image.size
    if width * height < min_pixels:
        return []

    mask = image_content_mask(image)
    split_boxes = split_boxes_by_blank_corridors(
        mask,
        (0, 0, width, height),
        max_part_pixels=max_part_pixels,
        max_parts=max_parts,
        min_corridor_width=min_corridor_width,
    )

    if len(split_boxes) <= 1:
        stale_dir = source.with_name(f"{source.stem}_parts")
        if stale_dir.is_dir():
            shutil.rmtree(stale_dir)
        return []

    output_dir = source.with_name(f"{source.stem}_parts")
    output_dir.mkdir(parents=True, exist_ok=True)
    for old_part in output_dir.glob("part_*.png"):
        old_part.unlink()

    result: List[Path] = []
    for index, box in enumerate(split_boxes, start=1):
        part_path = output_dir / f"part_{index:03d}.png"
        image.crop(box).save(part_path)
        if part_path.is_file() and part_path.stat().st_size > 0:
            result.append(part_path)
    return result


def decode_ole_string(raw: bytes) -> str:
    """按常见编码解码 OLE 字符串字段。"""

    for encoding in ("utf-8", "gbk", "cp936", "latin1"):
        try:
            return raw.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    return raw.decode("latin1", errors="ignore").strip()


def read_c_string(data: bytes, offset: int) -> tuple[str, int]:
    """从 Ole10Native 字节流读取以 NUL 结尾的字符串。"""

    if offset >= len(data):
        return "", offset
    end = data.find(b"\x00", offset)
    if end < 0:
        end = len(data)
    return decode_ole_string(data[offset:end]), min(end + 1, len(data))


def basename_from_ole_path(value: str) -> str:
    """从 OLE 中保存的 Windows/Unix 路径取文件名。"""

    return value.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1]


def has_useful_extension(value: str) -> bool:
    """判断文件名是否带有比 .bin 更有用的扩展名。"""

    suffix = Path(value).suffix.lower()
    return bool(suffix and suffix != ".bin")


def choose_ole_filename(label: str, original_path: str) -> str:
    """从 OLE 标签和原路径中选择最可信的附件文件名。"""

    candidates = [basename_from_ole_path(label), basename_from_ole_path(original_path)]
    for candidate in candidates:
        if has_useful_extension(candidate):
            return sanitize_filename(candidate)
    for candidate in candidates:
        if candidate and len(candidate) > 1:
            return sanitize_filename(candidate)
    return "embedded.bin"


def looks_like_file_payload(data: bytes) -> bool:
    """用文件头签名粗略判断一段字节是否像真实文件内容。"""

    signatures = (
        b"PK\x03\x04",
        OLE_MAGIC,
        b"\x89PNG\r\n\x1a\n",
        b"\xff\xd8\xff",
        b"GIF87a",
        b"GIF89a",
        b"%PDF-",
        b"\xd7\xcd\xc6\x9a",  # WMF
    )
    return any(data.startswith(signature) for signature in signatures)


def find_native_payload_offset(data: bytes, start: int) -> Optional[int]:
    """在 Ole10Native 流中定位带长度前缀的原始文件负载。"""

    limit = min(len(data) - 4, start + 8192)
    exact_fallback: Optional[int] = None
    for offset in range(max(start, 0), max(limit, 0)):
        size = int.from_bytes(data[offset : offset + 4], "little")
        payload_start = offset + 4
        payload_end = payload_start + size
        if size <= 0 or payload_end > len(data):
            continue
        if looks_like_file_payload(data[payload_start:payload_start + min(size, 16)]):
            return offset
        if payload_end == len(data):
            if exact_fallback is None:
                exact_fallback = offset
    return exact_fallback


def parse_ole10native_stream(data: bytes) -> Optional[OleNativePayload]:
    """解析 OLE Package/Ole10Native 流，提取原始文件名和文件内容。"""

    if len(data) < 12:
        return None

    starts = [6, 4] if data[4:6] in {b"\x01\x00", b"\x02\x00", b"\x03\x00"} else [4, 6]
    for start in starts:
        label, offset = read_c_string(data, start)
        original_path, offset = read_c_string(data, offset)
        size_offset = find_native_payload_offset(data, offset)
        if size_offset is None:
            continue
        size = int.from_bytes(data[size_offset : size_offset + 4], "little")
        payload_start = size_offset + 4
        payload = data[payload_start : payload_start + size]
        if not payload:
            continue
        return OleNativePayload(choose_ole_filename(label, original_path), payload)
    return None


def excel_cell_text(value) -> str:
    """把 openpyxl 单元格值转换为 Markdown 可写入文本。"""

    if value is None:
        return ""
    return str(value)


def trim_excel_rows(raw_rows: List[List[str]]) -> List[List[str]]:
    """裁剪 Excel 表格外围全空行列，保留有效数据矩形。"""

    non_empty_rows = [index for index, row in enumerate(raw_rows) if any(cell.strip() for cell in row)]
    if not non_empty_rows:
        return []

    first_row = non_empty_rows[0]
    last_row = non_empty_rows[-1]
    candidate_rows = raw_rows[first_row : last_row + 1]

    width = max((len(row) for row in candidate_rows), default=0)
    non_empty_cols = [
        col
        for col in range(width)
        if any(col < len(row) and row[col].strip() for row in candidate_rows)
    ]
    if not non_empty_cols:
        return []

    first_col = non_empty_cols[0]
    last_col = non_empty_cols[-1]
    return [
        (row + [""] * (last_col + 1 - len(row)))[first_col : last_col + 1]
        for row in candidate_rows
    ]


def excel_rows_to_markdown_table(rows: List[List[str]]) -> str:
    """把二维单元格文本转换为 Markdown 表格。"""

    if not rows:
        return ""

    width = max(len(row) for row in rows)
    normalized = [row + [""] * (width - len(row)) for row in rows]
    header = [escape_table_cell(cell) for cell in normalized[0]]
    lines = [
        "| " + " | ".join(header) + " |",
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    for row in normalized[1:]:
        lines.append("| " + " | ".join(escape_table_cell(cell) for cell in row) + " |")
    return "\n".join(lines)


def worksheet_to_markdown_table(worksheet) -> str:
    """把 openpyxl 工作表转换为 Markdown 表格。"""

    raw_rows = [
        [excel_cell_text(value) for value in row]
        for row in worksheet.iter_rows(values_only=True)
    ]
    return excel_rows_to_markdown_table(trim_excel_rows(raw_rows))


def clean_sheet_title(title: str) -> str:
    """规范化工作表标题，避免空标题或多余空白。"""

    return re.sub(r"\s+", " ", title).strip() or "Sheet"


def read_openxml_workbook_tables(source: Path) -> List[tuple[str, List[List[str]]]]:
    """读取 .xlsx/.xlsm/.xltx/.xltm 工作簿中的非空工作表。"""

    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise ConversionError("缺少 openpyxl，无法解析 Excel/OpenXML 工作簿") from exc

    try:
        workbook = load_workbook(source, read_only=True, data_only=True)
    except Exception as exc:
        raise ConversionError(f"不是有效的 Excel/OpenXML 工作簿: {source}") from exc

    try:
        tables: List[tuple[str, List[List[str]]]] = []
        for worksheet in workbook.worksheets:
            raw_rows = [
                [excel_cell_text(value) for value in row]
                for row in worksheet.iter_rows(values_only=True)
            ]
            rows = trim_excel_rows(raw_rows)
            if rows:
                tables.append((clean_sheet_title(worksheet.title), rows))
        return tables
    finally:
        workbook.close()


def xls_cell_text(cell, datemode: int) -> str:
    """把 xlrd 单元格值按类型转换为 Markdown 可写入文本。"""

    try:
        import xlrd
    except ImportError as exc:
        raise ConversionError("缺少 xlrd，无法解析旧版 .xls 工作簿") from exc

    if cell.ctype in {xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK}:
        return ""
    if cell.ctype == xlrd.XL_CELL_DATE:
        try:
            return xlrd.xldate_as_datetime(cell.value, datemode).isoformat(sep=" ")
        except Exception:
            return str(cell.value)
    if cell.ctype == xlrd.XL_CELL_BOOLEAN:
        return "TRUE" if cell.value else "FALSE"
    if cell.ctype == xlrd.XL_CELL_NUMBER and isinstance(cell.value, float) and cell.value.is_integer():
        return str(int(cell.value))
    return str(cell.value)


def read_xls_workbook_tables(source: Path) -> List[tuple[str, List[List[str]]]]:
    """读取旧版 .xls 工作簿中的非空工作表。"""

    try:
        import xlrd
    except ImportError as exc:
        raise ConversionError("缺少 xlrd，无法解析旧版 .xls 工作簿") from exc

    try:
        workbook = xlrd.open_workbook(str(source), on_demand=True)
    except Exception as exc:
        raise ConversionError(f"不是有效的旧版 Excel/.xls 工作簿: {source}") from exc

    try:
        tables: List[tuple[str, List[List[str]]]] = []
        for sheet in workbook.sheets():
            raw_rows = [
                [xls_cell_text(sheet.cell(row_index, col_index), workbook.datemode) for col_index in range(sheet.ncols)]
                for row_index in range(sheet.nrows)
            ]
            rows = trim_excel_rows(raw_rows)
            if rows:
                tables.append((clean_sheet_title(sheet.name), rows))
        return tables
    finally:
        workbook.release_resources()


def convert_excel_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
) -> ConversionResult:
    """转换 Excel 工作簿，按 sheet 输出 Markdown 表格。"""

    source = Path(input_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_supported_excel(source):
        raise ConversionError(
            f"不支持的 Excel 输入格式: {source.suffix or '<无扩展名>'}；当前支持 .xlsx/.xlsm/.xltx/.xltm/.xls"
        )

    markdown_path = (
        Path(output_path).expanduser().resolve()
        if output_path
        else default_directory_output_path(source)
    )
    resource_root = (
        Path(resources_dir).expanduser().resolve() if resources_dir else default_resources_dir(markdown_path)
    )

    tables = read_xls_workbook_tables(source) if is_legacy_excel(source) else read_openxml_workbook_tables(source)
    blocks = [f"# {source.stem}"]
    for title, rows in tables:
        table = excel_rows_to_markdown_table(rows)
        if table:
            blocks.append(f"## {title}\n\n{table}")

    if len(blocks) == 1:
        blocks.append("（未发现可转换的工作表内容）")

    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text("\n\n".join(blocks).rstrip() + "\n", encoding="utf-8")
    return ConversionResult(
        markdown_path=markdown_path,
        resources_dir=resource_root,
        images=[],
        embedded_documents=[],
    )


def convert_pdf_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
) -> ConversionResult:
    """转换 PDF，抽取文本和嵌入图片。"""

    source = Path(input_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_supported_pdf(source):
        raise ConversionError(f"不支持的 PDF 输入格式: {source.suffix or '<无扩展名>'}")

    try:
        import fitz
    except ImportError as exc:
        raise ConversionError("缺少 PyMuPDF (fitz)，无法解析 PDF") from exc

    markdown_path = (
        Path(output_path).expanduser().resolve()
        if output_path
        else default_directory_output_path(source)
    )
    resource_root = (
        Path(resources_dir).expanduser().resolve() if resources_dir else default_resources_dir(markdown_path)
    )
    resource_root.mkdir(parents=True, exist_ok=True)

    images: List[Resource] = []
    blocks: List[str] = [f"# {source.stem}"]

    try:
        doc = fitz.open(str(source))
    except Exception as exc:
        raise ConversionError(f"无法打开 PDF 文件: {source}") from exc

    try:
        for page_index in range(len(doc)):
            page = doc[page_index]
            page_text = page.get_text("text").strip()
            if page_text:
                blocks.append(f"## 第 {page_index + 1} 页\n\n{page_text}")

            image_infos = page.get_images(full=True)
            for img_index, img_info in enumerate(image_infos):
                xref = img_info[0]
                base_image = doc.extract_image(xref)
                if not base_image:
                    continue
                image_bytes = base_image.get("image")
                ext = base_image.get("ext", "png")
                if not image_bytes:
                    continue
                ext = f".{ext}" if not ext.startswith(".") else ext
                filename = f"image_{len(images) + 1:03d}{ext}"
                resource = Resource(
                    filename=filename,
                    path=resource_root,
                    markdown_link="",
                    part_name="",
                )
                path = resource_root / filename
                path.write_bytes(image_bytes)
                resource = Resource(
                    filename=filename,
                    path=path,
                    markdown_link=markdown_relpath(path, markdown_path.parent),
                    part_name=f"pdf-image/{xref}",
                )
                images.append(resource)
                blocks.append(f"![{filename}]({resource.markdown_link})")
    finally:
        doc.close()

    if len(blocks) == 1:
        blocks.append("（未发现可转换的文本内容）")

    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text("\n\n".join(blocks).rstrip() + "\n", encoding="utf-8")
    return ConversionResult(
        markdown_path=markdown_path,
        resources_dir=resource_root,
        images=[r.path for r in images],
        embedded_documents=[],
    )


def find_libreoffice_executable() -> Optional[str]:
    """定位 LibreOffice/soffice 可执行文件。"""

    dtod = _load_doctodocx()
    if dtod is not None and hasattr(dtod, "_find_libreoffice"):
        with contextlib.suppress(Exception):
            found = dtod._find_libreoffice()
            if found:
                return found

    candidates = [
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "soffice",
        "libreoffice",
    ]
    for candidate in candidates:
        found = shutil.which(candidate)
        if found:
            return found
    return None


def render_pdf_to_single_png(pdf_path: Path, output_path: Path) -> Path:
    """把 PDF 所有页面纵向合成为一张 PNG。"""

    try:
        import fitz
        from PIL import Image
    except ImportError as exc:
        raise ConversionError("缺少 PyMuPDF 或 Pillow，无法将 VSDX 渲染为图片") from exc

    pages = []
    try:
        doc = fitz.open(str(pdf_path))
    except Exception as exc:
        raise ConversionError(f"无法打开 VSDX 中间 PDF: {pdf_path}") from exc

    try:
        for page in doc:
            pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image = Image.open(io.BytesIO(pixmap.tobytes("png"))).convert("RGB")
            pages.append(image)
    finally:
        doc.close()

    if not pages:
        raise ConversionError("VSDX 转换后的 PDF 没有可渲染页面")

    width = max(page.width for page in pages)
    height = sum(page.height for page in pages)
    canvas = Image.new("RGB", (width, height), "white")
    offset_y = 0
    for page in pages:
        canvas.paste(page, ((width - page.width) // 2, offset_y))
        offset_y += page.height

    output_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output_path)
    return output_path


def load_vsdx_render_font(size: int):
    """加载适合中英文摘要图的字体，失败时回退到 Pillow 默认字体。"""

    from PIL import ImageFont

    candidates = [
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for candidate in candidates:
        with contextlib.suppress(Exception):
            path = Path(candidate)
            if path.is_file():
                return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def normalize_vsdx_text(text: str) -> str:
    """压缩 VSDX XML 中抽取出的文本。"""

    return re.sub(r"\s+", " ", text).strip()


def collect_vsdx_summary_lines(source: Path, max_lines: int = 120) -> List[str]:
    """从 VSDX 页面 XML 中抽取可读文本，用于无法真实渲染时生成摘要图。"""

    try:
        with zipfile.ZipFile(source) as package:
            page_names = sorted(
                name
                for name in package.namelist()
                if re.match(r"visio/pages/page\d+\.xml$", name)
            )
            lines: List[str] = []
            seen: Set[str] = set()
            for page_index, page_name in enumerate(page_names, start=1):
                if len(lines) >= max_lines:
                    break
                try:
                    root = ET.fromstring(package.read(page_name))
                except ET.ParseError:
                    continue

                page_lines: List[str] = []
                for element in root.iter():
                    if local_name(element.tag) != "Text":
                        continue
                    text = normalize_vsdx_text("".join(element.itertext()))
                    if not text or text in seen:
                        continue
                    seen.add(text)
                    page_lines.append(text)
                    if len(page_lines) >= 20:
                        break

                if page_lines:
                    lines.append(f"Page {page_index}")
                    lines.extend(f"- {line}" for line in page_lines)

            if lines:
                return lines[:max_lines]

            package_names = [
                name
                for name in package.namelist()
                if name.startswith("visio/") and not name.endswith("/")
            ]
            return ["未从 VSDX 页面中抽取到文本，以下为包内 Visio 部件：", *package_names[: max_lines - 1]]
    except zipfile.BadZipFile as exc:
        raise ConversionError(f"不是有效的 VSDX/OpenXML 压缩包: {source}") from exc


def wrap_text_for_image(draw, text: str, font, max_width: int) -> List[str]:
    """按像素宽度折行，兼容没有空格的中文文本。"""

    lines: List[str] = []
    current = ""
    for char in text:
        candidate = current + char
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if current and bbox[2] - bbox[0] > max_width:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [""]


def render_vsdx_summary_to_png(source: Path, output_path: Path) -> Path:
    """无法用 LibreOffice 真实渲染时，将 VSDX 文本摘要写成单张 PNG。"""

    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise ConversionError("缺少 Pillow，无法生成 VSDX 摘要图片") from exc

    lines = collect_vsdx_summary_lines(source)
    width = 1600
    margin = 64
    title_font = load_vsdx_render_font(38)
    body_font = load_vsdx_render_font(26)
    scratch = Image.new("RGB", (width, 200), "white")
    draw = ImageDraw.Draw(scratch)

    wrapped_lines: List[str] = []
    for line in lines:
        wrapped_lines.extend(wrap_text_for_image(draw, line, body_font, width - margin * 2))
        if len(wrapped_lines) >= 180:
            wrapped_lines.append("...")
            break

    title = f"Visio: {source.name}"
    title_height = draw.textbbox((0, 0), title, font=title_font)[3] + 24
    line_height = max(34, draw.textbbox((0, 0), "Ag", font=body_font)[3] + 14)
    height = max(420, margin * 2 + title_height + line_height * len(wrapped_lines))

    image = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(image)
    draw.text((margin, margin), title, fill=(20, 34, 45), font=title_font)
    y = margin + title_height
    for line in wrapped_lines:
        draw.text((margin, y), line, fill=(35, 46, 55), font=body_font)
        y += line_height

    output_path.parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path)
    return output_path


def rasterize_vsdx_to_png(source: Path, output_path: Path) -> Path:
    """借助 LibreOffice 将 VSDX 转为单张 PNG。"""

    tool = find_libreoffice_executable()
    if not tool:
        return render_vsdx_summary_to_png(source, output_path)

    conversion_error: Optional[ConversionError] = None
    with tempfile.TemporaryDirectory(prefix="markdocsdown-vsdx-") as temp_name:
        temp_dir = Path(temp_name)
        try:
            completed = subprocess.run(
                [
                    tool,
                    "--headless",
                    "--convert-to",
                    "pdf",
                    "--outdir",
                    str(temp_dir),
                    str(source),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=120,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            conversion_error = ConversionError(f"VSDX 转 PDF 失败: {source}")
            conversion_error.__cause__ = exc
            completed = None

        if completed is not None and completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            conversion_error = ConversionError("VSDX 转 PDF 失败" + (f": {detail}" if detail else ""))

        if conversion_error is None:
            candidates = sorted(temp_dir.glob("*.pdf"))
            if candidates:
                return render_pdf_to_single_png(candidates[0], output_path)
            conversion_error = ConversionError("VSDX 转 PDF 成功但未找到输出文件")

    try:
        return render_vsdx_summary_to_png(source, output_path)
    except ConversionError:
        raise conversion_error


def convert_vsdx_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
) -> ConversionResult:
    """转换 Visio/VSDX 为单张图片并写入 Markdown。"""

    source = Path(input_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_supported_visio(source):
        raise ConversionError(f"不支持的 Visio 输入格式: {source.suffix or '<无扩展名>'}")

    markdown_path = (
        Path(output_path).expanduser().resolve()
        if output_path
        else default_directory_output_path(source)
    )
    resource_root = (
        Path(resources_dir).expanduser().resolve() if resources_dir else default_resources_dir(markdown_path)
    )
    resource_root.mkdir(parents=True, exist_ok=True)

    image_name = f"{sanitize_filename(source.stem)}.png"
    image_path = rasterize_vsdx_to_png(source, resource_root / image_name)
    link = markdown_relpath(image_path, markdown_path.parent)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(f"# {source.stem}\n\n![{image_path.name}]({link})\n", encoding="utf-8")

    return ConversionResult(
        markdown_path=markdown_path,
        resources_dir=resource_root,
        images=[image_path],
        embedded_documents=[],
    )


def convert_document_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
    split_large_images: bool = True,
    split_min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
    split_min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
    split_max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
    split_max_parts: int = IMAGE_SPLIT_MAX_PARTS,
    split_min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> ConversionResult:
    """按文件类型分发到 Word、旧版 Word、Excel 或 PDF 转换实现。"""

    source = Path(input_path).expanduser().resolve()
    if is_openxml_word(source):
        return convert_word_to_markdown(
            source,
            output_path,
            resources_dir,
            split_large_images=split_large_images,
            split_min_bytes=split_min_bytes,
            split_min_pixels=split_min_pixels,
            split_max_part_pixels=split_max_part_pixels,
            split_max_parts=split_max_parts,
            split_min_corridor_width=split_min_corridor_width,
        )
    if is_legacy_word(source):
        return convert_legacy_word_to_markdown(
            source,
            output_path,
            resources_dir,
            split_large_images=split_large_images,
            split_min_bytes=split_min_bytes,
            split_min_pixels=split_min_pixels,
            split_max_part_pixels=split_max_part_pixels,
            split_max_parts=split_max_parts,
            split_min_corridor_width=split_min_corridor_width,
        )
    if is_supported_excel(source):
        return convert_excel_to_markdown(source, output_path, resources_dir)
    if is_supported_pdf(source):
        return convert_pdf_to_markdown(source, output_path, resources_dir)
    if is_supported_visio(source):
        return convert_vsdx_to_markdown(source, output_path, resources_dir)
    raise ConversionError(
        f"不支持的输入格式: {source.suffix or '<无扩展名>'}；当前支持 Word(.docx/.docm/.dotx/.dotm/.doc)、Excel(.xlsx/.xlsm/.xltx/.xltm/.xls)、PDF(.pdf) 和 Visio(.vsdx/.vsdm)"
    )


def zip_member_basename(member_name: str) -> str:
    """取 zip 成员的文件名部分，忽略内部目录。"""

    normalized = member_name.replace("\\", "/").rstrip("/")
    if not normalized:
        return ""
    return sanitize_filename(posixpath.basename(normalized))


def unique_extracted_path(directory: Path, filename: str, payload: bytes) -> Path:
    """为 zip 成员选择不破坏现有文件的落盘路径。"""

    target = directory / filename
    if not target.exists():
        return target
    if target.is_file():
        with contextlib.suppress(OSError):
            if target.read_bytes() == payload:
                return target

    stem = sanitize_filename(Path(filename).stem) or "file"
    suffix = Path(filename).suffix
    for index in range(2, 10_000):
        candidate = directory / f"{stem}_{index}{suffix}"
        if not candidate.exists():
            return candidate
        if candidate.is_file():
            with contextlib.suppress(OSError):
                if candidate.read_bytes() == payload:
                    return candidate
    raise ConversionError(f"zip 解压文件重名过多，无法生成安全文件名: {filename}")


def extract_zip_to_current_directory(zip_path: Path | str) -> List[Path]:
    """把 zip 内容解压到 zip 所在目录，不创建 zip 同名子目录。"""

    source = Path(zip_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_supported_archive(source):
        raise ConversionError(f"不支持的压缩包格式: {source.suffix or '<无扩展名>'}")

    extracted: List[Path] = []
    try:
        with zipfile.ZipFile(source) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                filename = zip_member_basename(info.filename)
                if not filename:
                    continue
                payload = archive.read(info)
                target = unique_extracted_path(source.parent, filename, payload)
                target.write_bytes(payload)
                extracted.append(target)
    except zipfile.BadZipFile as exc:
        raise ConversionError(f"不是有效的 ZIP 压缩包: {source}") from exc
    return extracted


def iter_direct_resource_documents(resources_dir: Path) -> Iterable[Path]:
    """返回 resources 目录直属的可处理文件；不递归进入子目录。"""

    if not resources_dir.is_dir():
        return []
    return (
        child
        for child in sorted(resources_dir.iterdir(), key=lambda item: item.name)
        if child.is_file() and should_process_tree_file(child)
    )


def rewrite_resource_document_link(
    parent_markdown_path: Path | str,
    source_document: Path | str,
    converted_markdown_path: Path | str,
) -> bool:
    """把父 Markdown 中指向资源原文档的链接改为成功生成的 Markdown。"""

    parent_markdown = Path(parent_markdown_path).expanduser().resolve()
    source = Path(source_document).expanduser().resolve()
    converted_markdown = Path(converted_markdown_path).expanduser().resolve()
    if not parent_markdown.is_file() or not converted_markdown.is_file():
        return False

    markdown = parent_markdown.read_text(encoding="utf-8")
    replacement_target = markdown_relpath(converted_markdown, parent_markdown.parent)
    changed = False

    def replace_link(match: re.Match[str]) -> str:
        nonlocal changed

        destination = match.group("destination")
        wrapped = destination.startswith("<") and destination.endswith(">")
        raw_target = destination[1:-1] if wrapped else destination
        decoded_target = unquote(raw_target)
        target_path = Path(decoded_target)
        if target_path.is_absolute() or "://" in decoded_target or decoded_target.startswith("#"):
            return match.group(0)

        resolved_target = (parent_markdown.parent / target_path).resolve()
        if resolved_target != source:
            return match.group(0)

        changed = True
        rewritten_destination = f"<{replacement_target}>" if wrapped else replacement_target
        return match.group("prefix") + rewritten_destination + match.group("suffix")

    rewritten = INLINE_MARKDOWN_LINK_RE.sub(replace_link, markdown)
    if changed:
        parent_markdown.write_text(rewritten, encoding="utf-8")
    return changed


def render_extracted_file_links(parent_markdown: Path, extracted_files: List[Path]) -> str:
    """渲染 zip 解压文件链接列表，供追加到 zip 链接之后。"""

    links = []
    for extracted in extracted_files:
        target = markdown_relpath(extracted, parent_markdown.parent)
        links.append(f"[{extracted.name}]({target})")
    return "（解压文件: " + ", ".join(links) + "）" if links else ""


def rewrite_archive_extraction_links(
    parent_markdown_path: Path | str,
    archive_path: Path | str,
    extracted_files: List[Path],
) -> bool:
    """在父 Markdown 的 zip 链接后追加解压文件链接。"""

    parent_markdown = Path(parent_markdown_path).expanduser().resolve()
    archive = Path(archive_path).expanduser().resolve()
    extracted = [Path(item).expanduser().resolve() for item in extracted_files if Path(item).is_file()]
    if not parent_markdown.is_file() or not extracted:
        return False

    markdown = parent_markdown.read_text(encoding="utf-8")
    appended_links = render_extracted_file_links(parent_markdown, extracted)
    changed = False

    def replace_link(match: re.Match[str]) -> str:
        nonlocal changed

        destination = match.group("destination")
        wrapped = destination.startswith("<") and destination.endswith(">")
        raw_target = destination[1:-1] if wrapped else destination
        decoded_target = unquote(raw_target)
        target_path = Path(decoded_target)
        if target_path.is_absolute() or "://" in decoded_target or decoded_target.startswith("#"):
            return match.group(0)

        resolved_target = (parent_markdown.parent / target_path).resolve()
        if resolved_target != archive:
            return match.group(0)
        if markdown[match.end() :].lstrip().startswith("（解压文件:"):
            return match.group(0)

        changed = True
        return match.group(0) + appended_links

    rewritten = INLINE_MARKDOWN_LINK_RE.sub(replace_link, markdown)
    if changed:
        parent_markdown.write_text(rewritten, encoding="utf-8")
    return changed


def convert_document_tree_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
    max_depth: int = 3,
    split_large_images: bool = True,
    split_min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
    split_min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
    split_max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
    split_max_parts: int = IMAGE_SPLIT_MAX_PARTS,
    split_min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> List[ConversionResult]:
    """转换根文档，并递归转换每层 resources 直属可处理文件。

    max_depth 表示根文档之后最多递归转换多少层资源文档。
    """

    results: List[ConversionResult] = []
    visited: Set[Path] = set()
    max_depth = max(0, max_depth)

    def convert_one(
        source_path: Path | str,
        depth: int,
        current_output: Optional[Path | str] = None,
        current_resources_dir: Optional[Path | str] = None,
        parent_markdown_path: Optional[Path | str] = None,
        required: bool = False,
    ) -> Optional[ConversionResult]:
        source = Path(source_path).expanduser().resolve()
        if source in visited:
            return None
        visited.add(source)

        if is_supported_archive(source):
            extracted_files = extract_zip_to_current_directory(source)
            if parent_markdown_path:
                rewrite_archive_extraction_links(parent_markdown_path, source, extracted_files)
            for extracted in extracted_files:
                if extracted.is_file() and should_process_tree_file(extracted):
                    child_result = convert_one(extracted, depth, parent_markdown_path=parent_markdown_path)
                    if child_result is not None and parent_markdown_path:
                        rewrite_resource_document_link(
                            parent_markdown_path,
                            extracted,
                            child_result.markdown_path,
                        )
            return None

        try:
            result = convert_document_to_markdown(
                source,
                current_output,
                current_resources_dir,
                split_large_images=split_large_images,
                split_min_bytes=split_min_bytes,
                split_min_pixels=split_min_pixels,
                split_max_part_pixels=split_max_part_pixels,
                split_max_parts=split_max_parts,
                split_min_corridor_width=split_min_corridor_width,
            )
        except ConversionError as conversion_exc:
            # 非根文档转换失败时优雅跳过，不扩散到父文档。
            # 这适用于嵌入的 .doc/.docx/.xlsx/PDF 等任何类型，
            # 保留 resources 目录中的原始文件供手动打开。
            if not required:
                print(f"[MarkDocsDown] 跳过子文档（保留原始文件）: {source}",
                      file=sys.stderr)
                return None
            raise conversion_exc
        results.append(result)

        if depth >= max_depth:
            return result

        for resource_document in iter_direct_resource_documents(result.resources_dir):
            child_result = convert_one(resource_document, depth + 1, parent_markdown_path=result.markdown_path)
            if child_result is not None:
                rewrite_resource_document_link(
                    result.markdown_path,
                    resource_document,
                    child_result.markdown_path,
                )
        return result

    convert_one(input_path, 0, output_path, resources_dir, required=True)
    return results


def convert_legacy_doc_to_docx(source: Path, temp_dir: Path) -> Optional[Path]:
    """把旧版 .doc 转成临时 .docx；优先使用 DocToDocx（跨平台），不可用时回退到 textutil。"""

    temp_dir.mkdir(parents=True, exist_ok=True)
    docx_path = temp_dir / f"{sanitize_filename(source.stem)}.docx"

    # 方式一：同目录 DocToDocx.py（LibreOffice / Word / textutil 跨平台）
    dtod = _load_doctodocx()
    if dtod is not None:
        try:
            result_path = dtod.convert_doc_to_docx(source, docx_path)
            if result_path.is_file() and result_path.stat().st_size > 0:
                return result_path
        except Exception:
            pass

    # 方式二：macOS textutil 兜底
    tool = shutil.which("textutil")
    if tool:
        try:
            completed = subprocess.run(
                [tool, "-convert", "docx", "-output", str(docx_path), str(source)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError:
            pass
        else:
            if completed.returncode == 0 and docx_path.is_file() and docx_path.stat().st_size > 0:
                return docx_path

    return None


def openxml_embedding_score(path: Optional[Path]) -> int:
    """粗略统计 OpenXML Word 文档中的嵌入对象数量。"""

    if not path or not path.is_file() or not is_openxml_word(path):
        return -1

    try:
        with zipfile.ZipFile(path) as package:
            names = set(package.namelist())
            score = sum(1 for name in names if name.startswith("word/embeddings/") and not name.endswith("/"))
            if "word/_rels/document.xml.rels" in names:
                root = ET.fromstring(package.read("word/_rels/document.xml.rels"))
                for rel in root.findall(q("rel:Relationship")):
                    if rel.attrib.get("Type") in {REL_PACKAGE, REL_OLE}:
                        score += 1
            return score
    except Exception:
        return -1


def choose_legacy_docx_candidate(source: Path, converted_path: Optional[Path]) -> Optional[Path]:
    """在自动转换结果和同名 .docx 中选择保留嵌入对象更多的候选。"""

    candidates: List[Path] = []
    if converted_path and converted_path.is_file():
        candidates.append(converted_path)

    sibling = source.with_suffix(".docx")
    if sibling.is_file() and sibling not in candidates:
        candidates.append(sibling)

    if not candidates:
        return None

    def rank(candidate: Path) -> tuple[int, int]:
        prefer_converted_on_tie = 1 if converted_path and candidate == converted_path else 0
        return openxml_embedding_score(candidate), prefer_converted_on_tie

    return max(candidates, key=rank)


def read_legacy_doc_text(source: Path) -> str:
    """从旧版 .doc 抽取纯文本，不加载或执行其中的 VBA 宏。"""

    antiword = shutil.which("antiword")
    if antiword:
        try:
            completed = subprocess.run(
                [antiword, str(source)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError:
            pass
        else:
            if completed.returncode == 0 and completed.stdout.strip():
                return completed.stdout

    wvtext = shutil.which("wvText")
    if wvtext:
        with tempfile.TemporaryDirectory(prefix="markdocsdown-wv-") as temp_name:
            output_path = Path(temp_name) / "document.txt"
            try:
                completed = subprocess.run(
                    [wvtext, str(source), str(output_path)],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    check=False,
                )
            except OSError:
                pass
            else:
                if completed.returncode == 0 and output_path.is_file():
                    text = output_path.read_text(encoding="utf-8", errors="replace")
                    if text.strip():
                        return text

    raise ConversionError(
        "无法转换旧版 .doc：textutil 转换失败，且 antiword、wvText 均无法提取正文。"
        "可执行 `brew install wv` 安装 wvText，或用 Microsoft Word / WPS "
        "将文件另存为不含宏的 .docx 后重试。"
    )


def convert_legacy_word_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
    split_large_images: bool = True,
    split_min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
    split_min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
    split_max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
    split_max_parts: int = IMAGE_SPLIT_MAX_PARTS,
    split_min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> ConversionResult:
    """转换旧版二进制 .doc；优先桥接到 .docx，失败时输出纯文本 Markdown。"""

    source = Path(input_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_legacy_word(source):
        raise ConversionError(f"不支持的旧版 Word 输入格式: {source.suffix or '<无扩展名>'}；当前仅支持 .doc")

    markdown_path = (
        Path(output_path).expanduser().resolve()
        if output_path
        else default_directory_output_path(source)
    )
    resource_root = (
        Path(resources_dir).expanduser().resolve() if resources_dir else default_resources_dir(markdown_path)
    )

    with tempfile.TemporaryDirectory(prefix="markdocsdown-doc-") as temp_name:
        temp_dir = Path(temp_name)
        converted_path = convert_legacy_doc_to_docx(source, temp_dir)
        candidate_path = choose_legacy_docx_candidate(source, converted_path)
        if candidate_path:
            return convert_word_to_markdown(
                candidate_path,
                markdown_path,
                resource_root,
                split_large_images=split_large_images,
                split_min_bytes=split_min_bytes,
                split_min_pixels=split_min_pixels,
                split_max_part_pixels=split_max_part_pixels,
                split_max_parts=split_max_parts,
                split_min_corridor_width=split_min_corridor_width,
            )

    text = read_legacy_doc_text(source).strip()
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    body = text if text else "（未发现可转换的文本内容）"
    markdown_path.write_text(f"# {source.stem}\n\n{body}\n", encoding="utf-8")
    return ConversionResult(
        markdown_path=markdown_path,
        resources_dir=resource_root,
        images=[],
        embedded_documents=[],
    )


def convert_word_to_markdown(
    input_path: Path | str,
    output_path: Optional[Path | str] = None,
    resources_dir: Optional[Path | str] = None,
    split_large_images: bool = True,
    split_min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
    split_min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
    split_max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
    split_max_parts: int = IMAGE_SPLIT_MAX_PARTS,
    split_min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
) -> ConversionResult:
    """转换 Word/OpenXML 文档，返回输出路径与抽取资源清单。"""

    source = Path(input_path).expanduser().resolve()
    if not source.exists():
        raise ConversionError(f"文件不存在: {source}")
    if not is_openxml_word(source):
        raise ConversionError(
            f"不支持的输入格式: {source.suffix or '<无扩展名>'}；当前仅支持 .docx/.docm/.dotx/.dotm"
        )

    markdown_path = (
        Path(output_path).expanduser().resolve()
        if output_path
        else default_directory_output_path(source)
    )
    resource_root = (
        Path(resources_dir).expanduser().resolve() if resources_dir else default_resources_dir(markdown_path)
    )
    resource_root.mkdir(parents=True, exist_ok=True)

    try:
        with zipfile.ZipFile(source) as package:
            converter = DocxMarkdownConverter(
                package,
                markdown_path,
                resource_root,
                split_large_images=split_large_images,
                split_min_bytes=split_min_bytes,
                split_min_pixels=split_min_pixels,
                split_max_part_pixels=split_max_part_pixels,
                split_max_parts=split_max_parts,
                split_min_corridor_width=split_min_corridor_width,
            )
            markdown = converter.convert()
    except zipfile.BadZipFile as exc:
        raise ConversionError(f"不是有效的 Word/OpenXML 压缩包: {source}") from exc
    except KeyError as exc:
        raise ConversionError(f"Word 包缺少必要部件: {exc}") from exc

    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text(markdown, encoding="utf-8")
    return ConversionResult(
        markdown_path=markdown_path,
        resources_dir=resource_root,
        images=[resource.path for resource in converter.images],
        embedded_documents=[resource.path for resource in converter.embedded_documents],
    )


class DocxMarkdownConverter:
    """把 Word/OpenXML 包中的 document.xml、关系和资源渲染为 Markdown。"""

    def __init__(
        self,
        package: zipfile.ZipFile,
        markdown_path: Path,
        resources_dir: Path,
        split_large_images: bool = True,
        split_min_bytes: int = IMAGE_SPLIT_MIN_BYTES,
        split_min_pixels: int = IMAGE_SPLIT_MIN_PIXELS,
        split_max_part_pixels: int = IMAGE_SPLIT_MAX_PART_PIXELS,
        split_max_parts: int = IMAGE_SPLIT_MAX_PARTS,
        split_min_corridor_width: int = IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
    ):
        """初始化 package 级索引，缓存关系、样式、资源和拆分图信息。"""

        self.package = package
        self.markdown_path = markdown_path
        self.resources_dir = resources_dir
        self.split_large_images = split_large_images
        self.split_min_bytes = split_min_bytes
        self.split_min_pixels = split_min_pixels
        self.split_max_part_pixels = split_max_part_pixels
        self.split_max_parts = split_max_parts
        self.split_min_corridor_width = split_min_corridor_width
        self.relationships = self.read_relationships("word/_rels/document.xml.rels", "word")
        self.content_types = self.read_content_types()
        self.style_heading_levels = self.read_style_heading_levels()
        self.images: List[Resource] = []
        self.embedded_documents: List[Resource] = []
        self._image_by_part: Dict[str, Resource] = {}
        self._embedding_by_part: Dict[str, Resource] = {}
        self._split_resources_by_path: Dict[Path, List[Resource]] = {}
        self._used_embedding_parts: Set[str] = set()
        self._discarded_embedding_parts: Set[str] = set()

    def convert(self) -> str:
        """渲染 Word 主文档正文，并追加未被正文引用的嵌入文档。"""

        document = ET.fromstring(self.package.read("word/document.xml"))
        body = document.find(q("w:body"))
        if body is None:
            raise ConversionError("word/document.xml 中未找到正文 body")

        blocks: List[str] = []
        for child in list(body):
            tag = local_name(child.tag)
            if tag == "p":
                rendered = self.render_paragraph(child)
                if rendered:
                    blocks.append(rendered)
            elif tag == "tbl":
                rendered = self.render_table(child)
                if rendered:
                    blocks.append(rendered)

        unreferenced = self.extract_unreferenced_embeddings()
        if unreferenced:
            blocks.append(self.render_embedding_summary(unreferenced))

        return "\n\n".join(blocks).rstrip() + "\n"

    def read_relationships(self, rels_name: str, base_dir: str) -> Dict[str, Relationship]:
        """读取 .rels 文件，解析图片、OLE、Package 等资源引用关系。"""

        if rels_name not in self.package.namelist():
            return {}
        root = ET.fromstring(self.package.read(rels_name))
        result: Dict[str, Relationship] = {}
        for rel in root.findall(q("rel:Relationship")):
            rel_id = rel.attrib.get("Id")
            rel_type = rel.attrib.get("Type", "")
            target = rel.attrib.get("Target", "")
            target_mode = rel.attrib.get("TargetMode", "")
            if not rel_id:
                continue
            if target_mode.lower() != "external":
                target = self.resolve_part_name(base_dir, target)
            result[rel_id] = Relationship(rel_id, rel_type, target, target_mode)
        return result

    def read_content_types(self) -> Dict[str, str]:
        """读取 [Content_Types].xml，用于推断资源扩展名。"""

        if "[Content_Types].xml" not in self.package.namelist():
            return {}
        root = ET.fromstring(self.package.read("[Content_Types].xml"))
        defaults: Dict[str, str] = {}
        content_types: Dict[str, str] = {}
        for default in root.findall(q("ct:Default")):
            ext = default.attrib.get("Extension")
            content_type = default.attrib.get("ContentType")
            if ext and content_type:
                defaults[ext.lower()] = content_type
        for override in root.findall(q("ct:Override")):
            part_name = override.attrib.get("PartName", "").lstrip("/")
            content_type = override.attrib.get("ContentType")
            if part_name and content_type:
                content_types[part_name] = content_type
        for name in self.package.namelist():
            suffix = Path(name).suffix.lower().lstrip(".")
            if name not in content_types and suffix in defaults:
                content_types[name] = defaults[suffix]
        return content_types

    def read_style_heading_levels(self) -> Dict[str, int]:
        """读取 Word 样式中的标题级别映射。"""

        if "word/styles.xml" not in self.package.namelist():
            return {}
        root = ET.fromstring(self.package.read("word/styles.xml"))
        heading_levels: Dict[str, int] = {}
        for style in root.findall(q("w:style")):
            style_id = attr(style, "w:styleId")
            if not style_id:
                continue

            level = 0
            outline = style.find("./w:pPr/w:outlineLvl", NS)
            if outline is not None:
                raw_level = attr(outline, "w:val")
                if raw_level and raw_level.isdigit():
                    numeric_level = int(raw_level)
                    if 0 <= numeric_level <= 5:
                        level = numeric_level + 1

            name = style.find("./w:name", NS)
            name_value = attr(name, "w:val") if name is not None else ""
            level = level or self.heading_level_from_text(name_value) or self.heading_level_from_text(style_id)
            if level:
                heading_levels[style_id] = min(level, 6)
        return heading_levels

    def resolve_part_name(self, base_dir: str, target: str) -> str:
        """把 relationship target 解析为包内规范路径。"""

        decoded = unquote(target)
        if decoded.startswith("/"):
            return decoded.lstrip("/")
        return posixpath.normpath(posixpath.join(base_dir, decoded))

    def render_paragraph(self, paragraph: ET.Element, in_table: bool = False) -> str:
        """把 Word 段落渲染为 Markdown 标题、列表项或普通段落。"""

        style_id = self.paragraph_style_id(paragraph)
        content = self.render_inline_content(paragraph).strip()
        if not content:
            return ""

        heading_level = self.heading_level(paragraph, style_id)
        if heading_level and not in_table:
            text_only = re.sub(r"\s+", " ", content).strip()
            return f"{'#' * heading_level} {text_only}"

        if self.is_list_paragraph(paragraph) and not content.startswith(("-", "*", "1.")):
            return f"- {content}"

        return content

    def render_inline_content(self, element: ET.Element) -> str:
        """递归渲染段落、超链接、run 等行内内容。"""

        fragments: List[str] = []
        for child in list(element):
            tag = local_name(child.tag)
            if tag == "r":
                fragments.append(self.render_run(child))
            elif tag == "hyperlink":
                fragments.append(self.render_inline_content(child))
            elif tag in {"pPr", "rPr", "tblPr", "tblGrid", "tcPr", "trPr"}:
                continue
            else:
                fragments.append(self.render_inline_content(child))
        return "".join(fragments)

    def render_run(self, run: ET.Element) -> str:
        """渲染一个 run，包含文字、图片和嵌入对象引用。"""

        fragments: List[str] = []
        text = self.run_text(run)
        if text:
            fragments.append(text)

        for rel_id in self.image_relationship_ids(run):
            image = self.extract_image(rel_id)
            if image:
                fragments.append(self.render_image_resource(image))

        for rel_id in self.embedding_relationship_ids(run):
            embedded = self.extract_embedding(rel_id)
            if embedded:
                self._used_embedding_parts.add(embedded.part_name)
                fragments.append(self.render_embedded_resource(embedded))

        return "".join(fragments)

    def run_text(self, run: ET.Element) -> str:
        """提取 run 中的文本、制表符和换行。"""

        fragments: List[str] = []
        for child in run.iter():
            tag = local_name(child.tag)
            if tag == "t" and child.text:
                fragments.append(child.text)
            elif tag == "tab":
                fragments.append("\t")
            elif tag in {"br", "cr"}:
                fragments.append("\n")
        return "".join(fragments)

    def image_relationship_ids(self, element: ET.Element) -> Iterable[str]:
        """收集元素内部引用的图片 relationship id。"""

        seen: Set[str] = set()
        for blip in element.findall(".//a:blip", NS):
            rel_id = attr(blip, "r:embed") or attr(blip, "r:link")
            if rel_id and rel_id not in seen:
                seen.add(rel_id)
                yield rel_id
        for image_data in element.findall(".//v:imagedata", NS):
            rel_id = attr(image_data, "r:id")
            if rel_id and rel_id not in seen:
                seen.add(rel_id)
                yield rel_id

    def embedding_relationship_ids(self, element: ET.Element) -> Iterable[str]:
        """收集元素内部引用的嵌入对象 relationship id。"""

        seen: Set[str] = set()
        for ole in element.findall(".//o:OLEObject", NS):
            rel_id = attr(ole, "r:id")
            if rel_id and rel_id not in seen:
                seen.add(rel_id)
                yield rel_id
        for obj in element.findall(".//w:object", NS):
            rel_id = attr(obj, "r:id")
            if rel_id and rel_id not in seen:
                seen.add(rel_id)
                yield rel_id

    def extract_image(self, rel_id: str) -> Optional[Resource]:
        """按 relationship id 抽取图片资源并建立 Markdown 引用。"""

        rel = self.relationships.get(rel_id)
        if not rel or rel.rel_type != REL_IMAGE:
            return None
        if rel.target_mode.lower() == "external":
            return Resource(filename=Path(rel.target).name or "external-image", path=Path(rel.target), markdown_link=rel.target, part_name=rel.target)
        if rel.target in self._image_by_part:
            return self._image_by_part[rel.target]
        if rel.target not in self.package.namelist():
            return None

        blob = self.package.read(rel.target)
        extension = self.guess_extension(rel.target, blob, fallback=".bin")
        filename = f"image_{len(self.images) + 1:03d}{extension}"
        resource = self.write_image_resource(filename, rel.target, blob)
        self.register_split_image_resource(resource)
        self.images.append(resource)
        self._image_by_part[rel.target] = resource
        return resource

    def extract_embedding(self, rel_id: str) -> Optional[Resource]:
        """按 relationship id 抽取 Package/OLE 嵌入文档。"""

        rel = self.relationships.get(rel_id)
        if not rel or rel.rel_type not in {REL_PACKAGE, REL_OLE}:
            return None
        if rel.target_mode.lower() == "external":
            return Resource(filename=Path(rel.target).name or "external-embedded", path=Path(rel.target), markdown_link=rel.target, part_name=rel.target)
        return self.extract_embedding_part(rel.target)

    def extract_embedding_part(self, part_name: str) -> Optional[Resource]:
        """从包内 part 抽取嵌入对象，必要时解开 OLE 容器。"""

        if part_name in self._embedding_by_part:
            return self._embedding_by_part[part_name]
        if part_name in getattr(self, "_discarded_embedding_parts", set()):
            return None
        if part_name.endswith("/") or part_name not in self.package.namelist():
            return None

        raw_blob = self.package.read(part_name)
        payload = self.extract_embedded_payload(raw_blob)
        if payload:
            blob = payload.payload
            filename = self.embedded_filename(payload.filename_hint, payload.extension_hint, part_name, blob)
        else:
            blob = raw_blob
            extension = self.guess_extension(part_name, blob, fallback=".bin")
            filename = f"embedded_{len(self.embedded_documents) + 1:03d}{extension}"
        if self.should_discard_embedded_resource(filename, part_name, blob):
            if not hasattr(self, "_discarded_embedding_parts"):
                self._discarded_embedding_parts = set()
            self._discarded_embedding_parts.add(part_name)
            return None
        resource = self.write_resource(filename, part_name, blob)
        preview = self.try_create_vsdx_preview_resource(resource)
        if preview:
            resource = preview
        else:
            self.register_split_image_resource(resource)
        self.embedded_documents.append(resource)
        self._embedding_by_part[part_name] = resource
        return resource

    def should_discard_embedded_resource(self, filename: str, part_name: str, blob: bytes) -> bool:
        """判断嵌入对象是否只是无法解析的 OLE/bin 壳。"""

        suffix = Path(filename).suffix.lower()
        if suffix != ".bin":
            return False
        # OLE2 复合文档（.doc/.xls/.ppt 等）虽为 .bin 后缀，实际是有用数据，不丢弃。
        if blob.startswith(OLE_MAGIC):
            return False
        content_type = self.content_types.get(part_name, "")
        if content_type == "application/vnd.openxmlformats-officedocument.oleObject":
            return True
        return not looks_like_file_payload(blob)

    def try_create_vsdx_preview_resource(self, resource: Resource) -> Optional[Resource]:
        """把 VSDX 嵌入对象转换为单张 PNG 预览。"""

        if resource.path.suffix.lower() not in VISIO_SUFFIXES:
            return None

        preview_path = resource.path.with_suffix(".png")
        try:
            rasterize_vsdx_to_png(resource.path, preview_path)
        except ConversionError:
            return None

        if not preview_path.is_file() or preview_path.stat().st_size <= 0:
            return None

        return Resource(
            filename=preview_path.name,
            path=preview_path,
            markdown_link=markdown_relpath(preview_path, self.markdown_path.parent),
            part_name=f"{resource.part_name}#vsdx-preview",
        )

    def embedded_filename(
        self,
        filename_hint: Optional[str],
        extension_hint: Optional[str],
        part_name: str,
        blob: bytes,
    ) -> str:
        """为嵌入文档生成稳定且带扩展名线索的文件名。"""

        index = len(self.embedded_documents) + 1
        if filename_hint:
            hint = sanitize_filename(basename_from_ole_path(filename_hint))
            stem = sanitize_filename(Path(hint).stem)
            extension = Path(hint).suffix.lower()
            if not extension or extension == ".bin":
                extension = extension_hint or self.guess_extension(part_name, blob, fallback=".bin")
            return f"embedded_{index:03d}_{stem}{extension}"

        extension = extension_hint or self.guess_extension(part_name, blob, fallback=".bin")
        return f"embedded_{index:03d}{extension}"

    def extract_embedded_payload(self, blob: bytes) -> Optional[EmbeddedPayload]:
        """尝试从 OLE 容器中提取真实附件内容。

        若容器本身即为 Word/Excel/PPT 文档（含 WordDocument/Workbook 等流），
        则保留完整容器；否则尝试解包内部嵌入对象。
        """

        if not blob.startswith(OLE_MAGIC):
            return None
        try:
            import olefile
        except ImportError:
            return None

        try:
            ole = olefile.OleFileIO(io.BytesIO(blob))
        except Exception:
            return None

        try:
            streams = ole.listdir(streams=True, storages=False)

            document_extension = self.infer_ole_document_extension(streams)
            if document_extension:
                return EmbeddedPayload(None, blob, document_extension)

            for stream in streams:
                stream_name = "/".join(stream)
                if stream_name.lower().endswith("ole10native"):
                    native = parse_ole10native_stream(ole.openstream(stream).read())
                    if native:
                        return EmbeddedPayload(native.filename, native.payload, None)

            for stream in streams:
                if stream[-1].lower() == "package":
                    payload = ole.openstream(stream).read()
                    if payload:
                        return EmbeddedPayload(None, payload, None)
        finally:
            ole.close()
        return None

    def infer_ole_document_extension(self, streams: List[List[str]]) -> Optional[str]:
        """根据 OLE stream 名称推断旧版 Office 文档扩展名。"""

        stream_names = {"/".join(stream).lower() for stream in streams}
        leaf_names = {stream[-1].lower() for stream in streams}
        if "worddocument" in leaf_names:
            return ".doc"
        if "workbook" in leaf_names or "book" in leaf_names:
            return ".xls"
        if "powerpoint document" in stream_names or "powerpoint document" in leaf_names:
            return ".ppt"
        return None

    def write_resource(self, filename: str, part_name: str, blob: bytes) -> Resource:
        """把资源写入 resources 目录并返回 Markdown 可引用对象。"""

        path = self.resources_dir / filename
        path.write_bytes(blob)
        return Resource(
            filename=filename,
            path=path,
            markdown_link=markdown_relpath(path, self.markdown_path.parent),
            part_name=part_name,
        )

    def write_image_resource(self, filename: str, part_name: str, blob: bytes) -> Resource:
        """写入图片资源；矢量图可转换为 PNG 时优先返回 PNG。"""

        original = self.write_resource(filename, part_name, blob)
        if original.path.suffix.lower() not in VECTOR_IMAGE_SUFFIXES:
            return original

        converted_path = convert_vector_image_to_png(original.path)
        if not converted_path:
            return original

        with contextlib.suppress(OSError):
            original.path.unlink()

        return Resource(
            filename=converted_path.name,
            path=converted_path,
            markdown_link=markdown_relpath(converted_path, self.markdown_path.parent),
            part_name=part_name,
        )

    def register_split_image_resource(self, resource: Resource) -> List[Resource]:
        """为大图登记局部拆分图，供渲染阶段替代原图链接。"""

        if not getattr(self, "split_large_images", False):
            return []

        parts = split_large_image_file(
            resource.path,
            min_bytes=getattr(self, "split_min_bytes", IMAGE_SPLIT_MIN_BYTES),
            min_pixels=getattr(self, "split_min_pixels", IMAGE_SPLIT_MIN_PIXELS),
            max_part_pixels=getattr(self, "split_max_part_pixels", IMAGE_SPLIT_MAX_PART_PIXELS),
            max_parts=getattr(self, "split_max_parts", IMAGE_SPLIT_MAX_PARTS),
            min_corridor_width=getattr(
                self,
                "split_min_corridor_width",
                IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
            ),
        )
        split_resources = [
            Resource(
                filename=part.name,
                path=part,
                markdown_link=markdown_relpath(part, self.markdown_path.parent),
                part_name=f"{resource.part_name}#split/{index:03d}",
            )
            for index, part in enumerate(parts, start=1)
        ]
        self._split_resources_by_path[resource.path] = split_resources
        return split_resources

    def render_resource_split_links(self, resource: Resource) -> str:
        """渲染局部拆分图链接；无拆分图时返回空字符串。"""

        split_resources = self._split_resources_by_path.get(resource.path, [])
        if not split_resources:
            return ""

        lines = []
        for index, split_resource in enumerate(split_resources, start=1):
            lines.append(f"![局部拆分图<{index}>]({split_resource.markdown_link})")
        return "\n" + "\n".join(lines) + "\n"

    def render_image_resource(self, resource: Resource) -> str:
        """渲染图片 Markdown，优先使用局部拆分图。"""

        split_links = self.render_resource_split_links(resource)
        if split_links:
            return split_links
        return f"\n![{resource.filename}]({resource.markdown_link})\n"

    def render_embedded_resource(self, resource: Resource) -> str:
        """渲染嵌入文档链接，若是图片拆分结果则渲染局部图。"""

        split_links = self.render_resource_split_links(resource)
        if split_links:
            return split_links
        if is_supported_split_image(resource.path):
            return f"\n![{resource.filename}]({resource.markdown_link})\n"
        return f"\n嵌入文档: [{resource.filename}]({resource.markdown_link})\n"

    def guess_extension(self, part_name: str, blob: bytes, fallback: str) -> str:
        """综合 part 名、内容类型和文件头推断资源扩展名。

        优先级：
            1. part 名后缀（非 .bin 且非旧版二进制 Office 后缀直接采用）
            2. OpenXML 包嗅探（PK 头）
            3. OLE2 复合文档嗅探（D0CF11E0 头）→ .doc/.xls/.ppt，未知 OLE2 兜底为 .doc
            4. PDF 头
            5. content-type 映射
            6. fallback
        """

        suffix = Path(part_name).suffix.lower()
        if suffix and suffix != ".bin":
            if suffix in {".doc", ".xls", ".ppt"}:
                package_extension = self.guess_openxml_extension(blob)
                if package_extension:
                    return package_extension
            return suffix

        package_extension = self.guess_openxml_extension(blob)
        if package_extension:
            return package_extension

        ole_extension = self.guess_ole_document_extension(blob)
        if ole_extension:
            return ole_extension

        if blob.startswith(b"%PDF-"):
            return ".pdf"

        content_type = self.content_types.get(part_name)
        if content_type in CONTENT_TYPE_EXTENSIONS:
            mapped = CONTENT_TYPE_EXTENSIONS[content_type]
            # oleObject 默认映射为 .bin，但若 blob 是 OLE2 已在上面命中；
            # 这里只是兜底，避免覆盖更准确的判断。
            return mapped

        return suffix or fallback

    def guess_ole_document_extension(self, blob: bytes) -> Optional[str]:
        """嗅探 OLE2 复合文档：识别 Word/Excel/PPT；无法判定但确为 OLE2 时兜底为 .doc。

        Word 文档内嵌的旧版 Office 附件常以 OLE2 容器形式存储，
        若 part 名为 .bin 或缺失扩展名，需要通过 streams 名称推断真实类型。
        """

        if not blob.startswith(OLE_MAGIC):
            return None

        try:
            import olefile
        except ImportError:
            # olefile 未安装时无法判定具体类型，但 OLE2 魔数已确认，
            # 直接兜底为 .doc 比 .bin 更可能正确，至少 Word 能直接打开。
            return ".doc"

        try:
            ole = olefile.OleFileIO(io.BytesIO(blob))
        except Exception:
            return ".doc"

        try:
            streams = ole.listdir(streams=True, storages=False)
        except Exception:
            return ".doc"
        finally:
            ole.close()

        return self.infer_ole_document_extension(streams) or ".doc"

    def guess_openxml_extension(self, blob: bytes) -> Optional[str]:
        """根据 OpenXML 包内部关键文件推断 docx/xlsx/pptx/vsdx。"""

        if not blob.startswith(b"PK"):
            return None
        try:
            with zipfile.ZipFile(io.BytesIO(blob)) as embedded:
                names = set(embedded.namelist())
        except zipfile.BadZipFile:
            return None
        if "word/document.xml" in names:
            return ".docx"
        if "xl/workbook.xml" in names:
            return ".xlsx"
        if "ppt/presentation.xml" in names:
            return ".pptx"
        if "visio/document.xml" in names:
            return ".vsdx"
        return None

    def extract_unreferenced_embeddings(self) -> List[Resource]:
        """补抽取正文没有显式渲染但关系或目录中存在的嵌入对象。"""

        found: List[Resource] = []
        for rel in self.relationships.values():
            if rel.rel_type in {REL_PACKAGE, REL_OLE} and rel.target_mode.lower() != "external":
                resource = self.extract_embedding_part(rel.target)
                if resource and resource.part_name not in self._used_embedding_parts:
                    self._used_embedding_parts.add(resource.part_name)
                    found.append(resource)

        for name in sorted(self.package.namelist()):
            if name.startswith("word/embeddings/") and not name.endswith("/"):
                resource = self.extract_embedding_part(name)
                if resource and resource.part_name not in self._used_embedding_parts:
                    self._used_embedding_parts.add(resource.part_name)
                    found.append(resource)
        return found

    def render_embedding_summary(self, resources: List[Resource]) -> str:
        """把未在正文出现的嵌入文档集中渲染为 Markdown 小节。"""

        lines = ["## 嵌入文档"]
        for resource in resources:
            rendered = self.render_embedded_resource(resource).strip()
            if rendered.startswith("嵌入文档: "):
                rendered = "- " + rendered.removeprefix("嵌入文档: ")
            lines.append(rendered)
        return "\n".join(lines)

    def paragraph_style_id(self, paragraph: ET.Element) -> str:
        """读取段落样式 id。"""

        style = paragraph.find("./w:pPr/w:pStyle", NS)
        return attr(style, "w:val") if style is not None else ""

    def heading_level(self, paragraph: ET.Element, style_id: str) -> int:
        """根据 outline level 或样式判断 Markdown 标题级别。"""

        outline = paragraph.find("./w:pPr/w:outlineLvl", NS)
        if outline is not None:
            raw_level = attr(outline, "w:val")
            if raw_level and raw_level.isdigit():
                numeric_level = int(raw_level)
                if 0 <= numeric_level <= 5:
                    return numeric_level + 1
        if style_id in self.style_heading_levels:
            return self.style_heading_levels[style_id]
        return self.heading_level_from_text(style_id)

    def heading_level_from_text(self, style_id: str) -> int:
        """从样式名称文本中识别 Heading/标题 1-6。"""

        if not style_id:
            return 0
        normalized = style_id.lower().replace(" ", "")
        match = re.search(r"(?:heading|标题)([1-6])", normalized)
        if match:
            return int(match.group(1))
        return 0

    def is_list_paragraph(self, paragraph: ET.Element) -> bool:
        """判断段落是否带 Word 编号/项目符号属性。"""

        return paragraph.find("./w:pPr/w:numPr", NS) is not None

    def render_table(self, table: ET.Element) -> str:
        """把 Word 表格渲染为 Markdown 表格，递归处理单元格内容。"""

        rows: List[List[str]] = []
        for row in table.findall("./w:tr", NS):
            cells: List[str] = []
            for cell in row.findall("./w:tc", NS):
                cell_blocks: List[str] = []
                for child in list(cell):
                    tag = local_name(child.tag)
                    if tag == "p":
                        text = self.render_paragraph(child, in_table=True)
                        if text:
                            cell_blocks.append(text)
                    elif tag == "tbl":
                        nested = self.render_table(child)
                        if nested:
                            cell_blocks.append(nested)
                cells.append(escape_table_cell("\n".join(cell_blocks)))
            if cells:
                rows.append(cells)

        if not rows:
            return ""

        width = max(len(row) for row in rows)
        normalized = [row + [""] * (width - len(row)) for row in rows]
        header = normalized[0]
        lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join("---" for _ in range(width)) + " |",
        ]
        for row in normalized[1:]:
            lines.append("| " + " | ".join(row) + " |")
        return "\n".join(lines)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """解析 CLI 参数，保持默认输出结构由输入文件名推导。"""

    parser = argparse.ArgumentParser(
        description=f"MarkDocsDown {VERSION}: 强力 Word/Excel/PDF/Visio/ZIP 转 Markdown，并递归抽取 resources 文档",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""默认输出结构:
  input.docx -> input/input.md
  input.xlsx -> input/input.md
  input.pdf  -> input/input.md
  input.vsdx -> input/input.md
  input.zip  -> 对 zip 所在目录原地解压并转换其中支持的文档
  资源目录    -> input/resources/

支持格式:
  Word:  .docx .docm .dotx .dotm .doc
  Excel: .xlsx .xlsm .xltx .xltm .xls
  PDF:   .pdf
  Visio: .vsdx .vsdm
  ZIP:   .zip

递归规则:
  默认递归处理每层 resources 直属 Word/Excel/PDF/Visio/ZIP 文件，不进入其它子目录。
  --max-recursion-depth 控制根文档之后最多递归多少层，默认 3。

可选依赖:
  启动转换前会自动安装缺失的 Python 依赖：
    openpyxl, xlrd, olefile, Pillow, numpy, aspose-imaging-python-net, PyMuPDF
  .doc 旧版 Word：优先使用 macOS textutil 转 .docx；失败时使用 antiword 纯文本兜底。
  .pdf：使用 PyMuPDF (fitz) 抽取文本和嵌入图片。
  .vsdx：使用 LibreOffice 转 PDF，再合成为一张 PNG。

示例:
  python3 MarkDocsDown.py input.docx
  python3 MarkDocsDown.py input.xlsx --no-recursive
  python3 MarkDocsDown.py input.pdf --no-recursive
  python3 MarkDocsDown.py input.vsdx --no-recursive
  python3 MarkDocsDown.py input.zip
  python3 MarkDocsDown.py input.docx --max-recursion-depth 3
""",
    )
    parser.add_argument("--version", action="version", version=f"MarkDocsDown {VERSION}")
    parser.add_argument("input_file", help="输入 Word/Excel/PDF/Visio/ZIP 文件（.docx/.docm/.dotx/.dotm/.doc/.xlsx/.xlsm/.xltx/.xltm/.xls/.pdf/.vsdx/.vsdm/.zip）")
    parser.add_argument("--no-recursive", action="store_true", help="只转换输入文档，不递归处理 resources 中的文档")
    parser.add_argument(
        "--max-recursion-depth",
        type=int,
        default=3,
        help="根文档之后最多递归转换多少层 resources 文档，默认 3",
    )
    parser.add_argument("--no-split-large-images", action="store_true", help="不对大图生成局部拆分图")
    parser.add_argument(
        "--split-min-bytes",
        type=int,
        default=IMAGE_SPLIT_MIN_BYTES,
        help=f"图片文件小于该字节数不拆分，默认 {IMAGE_SPLIT_MIN_BYTES}",
    )
    parser.add_argument(
        "--split-min-pixels",
        type=int,
        default=IMAGE_SPLIT_MIN_PIXELS,
        help=f"图片像素数小于该值不拆分，默认 {IMAGE_SPLIT_MIN_PIXELS}",
    )
    parser.add_argument(
        "--split-max-part-pixels",
        type=int,
        default=IMAGE_SPLIT_MAX_PART_PIXELS,
        help=f"单张局部图的目标最大像素数，默认 {IMAGE_SPLIT_MAX_PART_PIXELS}",
    )
    parser.add_argument(
        "--split-max-parts",
        type=int,
        default=IMAGE_SPLIT_MAX_PARTS,
        help=f"单张原图最多拆分成多少张局部图，默认 {IMAGE_SPLIT_MAX_PARTS}",
    )
    parser.add_argument(
        "--split-min-corridor-width",
        type=int,
        default=IMAGE_SPLIT_MIN_CORRIDOR_WIDTH,
        help=f"允许切割的贯穿空白走廊最小宽度，默认 {IMAGE_SPLIT_MIN_CORRIDOR_WIDTH}px",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 主入口：安装依赖、执行转换并输出转换摘要。"""

    args = parse_args(argv)
    try:
        check_python_version()
        ensure_runtime_dependencies()
        input_file = Path(args.input_file).expanduser()
        if args.no_recursive and not is_supported_archive(input_file):
            results = [
                convert_document_to_markdown(
                    args.input_file,
                    split_large_images=not args.no_split_large_images,
                    split_min_bytes=args.split_min_bytes,
                    split_min_pixels=args.split_min_pixels,
                    split_max_part_pixels=args.split_max_part_pixels,
                    split_max_parts=args.split_max_parts,
                    split_min_corridor_width=args.split_min_corridor_width,
                )
            ]
        else:
            results = convert_document_tree_to_markdown(
                args.input_file,
                max_depth=0 if args.no_recursive else args.max_recursion_depth,
                split_large_images=not args.no_split_large_images,
                split_min_bytes=args.split_min_bytes,
                split_min_pixels=args.split_min_pixels,
                split_max_part_pixels=args.split_max_part_pixels,
                split_max_parts=args.split_max_parts,
                split_min_corridor_width=args.split_min_corridor_width,
            )
        if not results:
            raise ConversionError("未发现可转换的支持文档")
    except ConversionError as exc:
        message = str(exc)
        if getattr(exc, "kind", "runtime") == "environment":
            print(message, file=sys.stderr)
            return 2
        print(f"[MarkDocsDown] 错误: {exc}", file=sys.stderr)
        return 1

    result = results[0]
    print(f"[MarkDocsDown] Markdown: {result.markdown_path}")
    print(f"[MarkDocsDown] Resources: {result.resources_dir}")
    print(f"[MarkDocsDown] Images: {len(result.images)}")
    print(f"[MarkDocsDown] Embedded: {len(result.embedded_documents)}")
    print(f"[MarkDocsDown] Converted documents: {len(results)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
