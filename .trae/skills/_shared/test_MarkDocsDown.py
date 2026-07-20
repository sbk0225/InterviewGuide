import base64
import importlib.util
import io
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest
from docx import Document
from docx.shared import Inches
from openpyxl import Workbook
from PIL import Image, ImageDraw


MODULE_PATH = Path(__file__).with_name("MarkDocsDown.py")
PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGOSHzRgAAAAABJRU5ErkJggg=="
)


def load_module():
    spec = importlib.util.spec_from_file_location("MarkDocsDown", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def create_fixture_docx(path: Path) -> None:
    image_path = path.with_name("fixture-image.png")
    image_path.write_bytes(PNG_BYTES)

    doc = Document()
    doc.add_heading("复杂需求文档", level=1)
    doc.add_paragraph("这是一段正文。")
    doc.add_picture(str(image_path), width=Inches(0.3))
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "字段"
    table.cell(0, 1).text = "说明"
    table.cell(1, 0).text = "客户"
    table.cell(1, 1).text = "多人保底"
    doc.save(path)

    inject_embedded_xlsx(path)


def create_plain_fixture_docx(path: Path) -> None:
    doc = Document()
    doc.add_heading("纯 Word 文档", level=1)
    doc.add_paragraph("没有嵌入附件。")
    doc.save(path)


def create_fixture_xlsx(path: Path) -> None:
    workbook = Workbook()
    summary = workbook.active
    summary.title = "汇总"
    summary.append(["产品", "数量", "说明"])
    summary.append(["多人保底", 3, "主卡\n成员"])
    summary.append(["融合宽带", 1, "含|特殊字符"])

    detail = workbook.create_sheet("明细")
    detail.append(["号码", "状态"])
    detail.append(["13800138000", "生效"])
    detail.append(["13900139000", "待确认"])

    workbook.save(path)


def create_split_fixture_png(path: Path) -> None:
    image = Image.new("RGB", (1000, 600), "white")
    draw = ImageDraw.Draw(image)
    for origin_x in (40, 580):
        draw.rectangle((origin_x, 80, origin_x + 320, 170), fill=(0, 110, 90), outline="black", width=3)
        draw.rectangle((origin_x + 30, 330, origin_x + 350, 420), fill=(0, 110, 90), outline="black", width=3)
        draw.line((origin_x + 160, 170, origin_x + 190, 330), fill="black", width=4)
        draw.text((origin_x + 18, 72), "flow block title", fill="white")
        draw.text((origin_x + 65, 352), "next step", fill="white")
    image.save(path)


def create_watermarked_corridor_png(path: Path) -> None:
    create_split_fixture_png(path)
    with Image.open(path) as image:
        draw = ImageDraw.Draw(image)
        draw.line((470, 20, 530, 580), fill=(235, 235, 235), width=12)
        draw.text((470, 280), "evaluation", fill=(235, 235, 235))
        image.save(path)


def create_connected_panels_png(path: Path) -> None:
    create_split_fixture_png(path)
    with Image.open(path) as image:
        draw = ImageDraw.Draw(image)
        draw.line((390, 300, 610, 300), fill="black", width=6)
        image.save(path)


def create_many_panels_png(path: Path) -> None:
    image = Image.new("RGB", (900, 1200), "white")
    draw = ImageDraw.Draw(image)
    for index in range(6):
        top = 30 + index * 195
        draw.rectangle((80, top, 820, top + 115), fill=(0, 110, 90), outline="black", width=3)
        draw.text((110, top + 40), f"independent flow {index + 1}", fill="white")
    image.save(path)


def create_single_component_png(path: Path) -> None:
    image = Image.new("RGB", (900, 500), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 880, 480), outline="black", width=6)
    for y in range(60, 460, 60):
        draw.line((40, y, 860, y), fill="black", width=3)
    for x in range(100, 850, 120):
        draw.line((x, 40, x, 460), fill="black", width=3)
    image.save(path)


def image_bytes(path: Path) -> bytes:
    return path.read_bytes()


def inject_embedded_xlsx(docx_path: Path) -> None:
    rels_name = "word/_rels/document.xml.rels"
    document_name = "word/document.xml"
    content_types_name = "[Content_Types].xml"
    embedded_name = "word/embeddings/sample.xlsx"
    embedded_bytes = b"PK\x03\x04fake-xlsx-package"

    ns_rel = "http://schemas.openxmlformats.org/package/2006/relationships"
    ns_w = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    ns_r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ns_o = "urn:schemas-microsoft-com:office:office"
    ns_ct = "http://schemas.openxmlformats.org/package/2006/content-types"

    with zipfile.ZipFile(docx_path, "r") as zf:
        package_files = {info.filename: zf.read(info.filename) for info in zf.infolist()}

    rels = ET.fromstring(package_files[rels_name])
    ET.SubElement(
        rels,
        f"{{{ns_rel}}}Relationship",
        {
            "Id": "rIdEmbeddedFixture",
            "Type": "http://schemas.openxmlformats.org/officeDocument/2006/relationships/package",
            "Target": "embeddings/sample.xlsx",
        },
    )
    package_files[rels_name] = ET.tostring(rels, encoding="utf-8", xml_declaration=True)

    document = ET.fromstring(package_files[document_name])
    body = document.find(f"{{{ns_w}}}body")
    assert body is not None
    paragraph = ET.Element(f"{{{ns_w}}}p")
    run = ET.SubElement(paragraph, f"{{{ns_w}}}r")
    obj = ET.SubElement(run, f"{{{ns_w}}}object")
    ET.SubElement(
        obj,
        f"{{{ns_o}}}OLEObject",
        {
            f"{{{ns_r}}}id": "rIdEmbeddedFixture",
            "ProgID": "Excel.Sheet.12",
        },
    )
    sect_pr = body.find(f"{{{ns_w}}}sectPr")
    insert_at = list(body).index(sect_pr) if sect_pr is not None else len(list(body))
    body.insert(insert_at, paragraph)
    package_files[document_name] = ET.tostring(document, encoding="utf-8", xml_declaration=True)

    content_types = ET.fromstring(package_files[content_types_name])
    ET.SubElement(
        content_types,
        f"{{{ns_ct}}}Override",
        {
            "PartName": "/word/embeddings/sample.xlsx",
            "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        },
    )
    package_files[content_types_name] = ET.tostring(content_types, encoding="utf-8", xml_declaration=True)
    package_files[embedded_name] = embedded_bytes

    temp_path = docx_path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(temp_path, "w") as zf:
        for name, payload in package_files.items():
            zf.writestr(name, payload)
    temp_path.replace(docx_path)


def test_convert_docx_extracts_images_tables_and_embedded_documents(tmp_path):
    module = load_module()
    input_path = tmp_path / "fixture.docx"
    output_path = tmp_path / "out.md"
    create_fixture_docx(input_path)

    result = module.convert_word_to_markdown(input_path, output_path)

    markdown = output_path.read_text(encoding="utf-8")
    assert result.markdown_path == output_path
    assert result.resources_dir == tmp_path / "resources"
    assert "# 复杂需求文档" in markdown
    assert "这是一段正文。" in markdown
    assert "| 字段 | 说明 |" in markdown
    assert "| 客户 | 多人保底 |" in markdown
    assert "![image_001.png](resources/image_001.png)" in markdown
    assert "[embedded_001.xlsx](resources/embedded_001.xlsx)" in markdown
    assert (tmp_path / "resources" / "image_001.png").is_file()
    assert (tmp_path / "resources" / "embedded_001.xlsx").read_bytes() == b"PK\x03\x04fake-xlsx-package"


def test_convert_xlsx_writes_markdown_into_same_named_directory(tmp_path):
    module = load_module()
    input_path = tmp_path / "需求清单.xlsx"
    create_fixture_xlsx(input_path)

    result = module.convert_excel_to_markdown(input_path)

    expected_output = tmp_path / "需求清单" / "需求清单.md"
    markdown = expected_output.read_text(encoding="utf-8")
    assert result.markdown_path == expected_output
    assert "# 需求清单" in markdown
    assert "## 汇总" in markdown
    assert "| 产品 | 数量 | 说明 |" in markdown
    assert "| 多人保底 | 3 | 主卡<br>成员 |" in markdown
    assert "| 融合宽带 | 1 | 含\\|特殊字符 |" in markdown
    assert "## 明细" in markdown
    assert "| 号码 | 状态 |" in markdown
    assert "| 13800138000 | 生效 |" in markdown
    assert result.images == []
    assert result.embedded_documents == []


def test_convert_xlsx_respects_explicit_output_path(tmp_path):
    module = load_module()
    input_path = tmp_path / "book.xlsx"
    output_path = tmp_path / "custom.md"
    create_fixture_xlsx(input_path)

    result = module.convert_excel_to_markdown(input_path, output_path)

    assert result.markdown_path == output_path
    assert output_path.is_file()


def test_convert_xls_writes_markdown_into_same_named_directory(tmp_path, monkeypatch):
    module = load_module()
    input_path = tmp_path / "legacy.xls"
    input_path.write_bytes(b"fake legacy xls")

    monkeypatch.setattr(
        module,
        "read_xls_workbook_tables",
        lambda source: [("旧版表", [["字段", "说明"], ["客户", "多人保底"]])],
        raising=False,
    )

    result = module.convert_excel_to_markdown(input_path)

    markdown = (tmp_path / "legacy" / "legacy.md").read_text(encoding="utf-8")
    assert result.markdown_path == tmp_path / "legacy" / "legacy.md"
    assert "## 旧版表" in markdown
    assert "| 客户 | 多人保底 |" in markdown


def test_convert_document_dispatches_excel_and_word_to_same_named_directories(tmp_path):
    module = load_module()
    xlsx_path = tmp_path / "book.xlsx"
    docx_path = tmp_path / "fixture.docx"
    create_fixture_xlsx(xlsx_path)
    create_fixture_docx(docx_path)

    excel_result = module.convert_document_to_markdown(xlsx_path)
    word_result = module.convert_document_to_markdown(docx_path)

    assert excel_result.markdown_path == tmp_path / "book" / "book.md"
    assert word_result.markdown_path == tmp_path / "fixture" / "fixture.md"


def test_convert_document_dispatches_legacy_doc_via_docx_bridge(tmp_path, monkeypatch):
    module = load_module()
    doc_path = tmp_path / "legacy.doc"
    doc_path.write_bytes(b"fake legacy doc")

    def fake_convert_legacy_doc_to_docx(source, temp_dir):
        converted = temp_dir / "legacy.docx"
        create_plain_fixture_docx(converted)
        return converted

    monkeypatch.setattr(
        module,
        "convert_legacy_doc_to_docx",
        fake_convert_legacy_doc_to_docx,
        raising=False,
    )

    result = module.convert_document_to_markdown(doc_path)

    markdown = (tmp_path / "legacy" / "legacy.md").read_text(encoding="utf-8")
    assert result.markdown_path == tmp_path / "legacy" / "legacy.md"
    assert "# 纯 Word 文档" in markdown


def test_cli_converts_xlsx_to_same_named_directory(tmp_path):
    module = load_module()
    xlsx_path = tmp_path / "cli-book.xlsx"
    create_fixture_xlsx(xlsx_path)

    exit_code = module.main([str(xlsx_path)])

    assert exit_code == 0
    assert (tmp_path / "cli-book" / "cli-book.md").is_file()


def test_convert_document_recursively_converts_supported_resources(tmp_path):
    module = load_module()
    input_path = tmp_path / "root.xlsx"
    create_fixture_xlsx(input_path)

    first_result = module.convert_document_to_markdown(input_path)
    first_result.resources_dir.mkdir(parents=True)
    resource_book = first_result.resources_dir / "embedded.xlsx"
    resource_doc = first_result.resources_dir / "embedded_word.docx"
    create_fixture_xlsx(resource_book)
    create_plain_fixture_docx(resource_doc)

    results = module.convert_document_tree_to_markdown(input_path)

    assert results[0].markdown_path == tmp_path / "root" / "root.md"
    assert results[0].resources_dir == tmp_path / "root" / "resources"
    assert (tmp_path / "root" / "resources" / "embedded" / "embedded.md").is_file()
    assert (tmp_path / "root" / "resources" / "embedded_word" / "embedded_word.md").is_file()


def test_recursive_conversion_includes_legacy_doc_and_xls_resources(tmp_path, monkeypatch):
    module = load_module()
    input_path = tmp_path / "root.xlsx"
    create_fixture_xlsx(input_path)

    first_result = module.convert_document_to_markdown(input_path)
    first_result.resources_dir.mkdir(parents=True)
    (first_result.resources_dir / "legacy_book.xls").write_bytes(b"fake legacy xls")
    (first_result.resources_dir / "legacy_doc.doc").write_bytes(b"fake legacy doc")

    monkeypatch.setattr(
        module,
        "read_xls_workbook_tables",
        lambda source: [("旧版表", [["字段", "说明"], ["客户", "多人保底"]])],
        raising=False,
    )

    def fake_convert_legacy_doc_to_docx(source, temp_dir):
        converted = temp_dir / "legacy.docx"
        create_plain_fixture_docx(converted)
        return converted

    monkeypatch.setattr(
        module,
        "convert_legacy_doc_to_docx",
        fake_convert_legacy_doc_to_docx,
        raising=False,
    )

    results = module.convert_document_tree_to_markdown(input_path)

    assert len(results) == 3
    assert (tmp_path / "root" / "resources" / "legacy_book" / "legacy_book.md").is_file()
    assert (tmp_path / "root" / "resources" / "legacy_doc" / "legacy_doc.md").is_file()


def test_recursive_conversion_only_scans_direct_resource_files_and_stops_at_depth(tmp_path):
    module = load_module()
    input_path = tmp_path / "root.xlsx"
    create_fixture_xlsx(input_path)
    first_result = module.convert_document_to_markdown(input_path)
    first_result.resources_dir.mkdir(parents=True)

    ignored_nested = first_result.resources_dir / "nested" / "ignored.xlsx"
    ignored_nested.parent.mkdir()
    create_fixture_xlsx(ignored_nested)

    current = first_result.resources_dir / "level1.xlsx"
    create_fixture_xlsx(current)
    for level in range(1, 4):
        result = module.convert_document_to_markdown(current)
        result.resources_dir.mkdir(parents=True)
        current = result.resources_dir / f"level{level + 1}.xlsx"
        create_fixture_xlsx(current)

    results = module.convert_document_tree_to_markdown(input_path, max_depth=3)

    assert len(results) == 4
    assert not (first_result.resources_dir / "nested" / "ignored" / "ignored.md").exists()
    assert (first_result.resources_dir / "level1" / "level1.md").is_file()
    assert (first_result.resources_dir / "level1" / "resources" / "level2" / "level2.md").is_file()
    assert (
        first_result.resources_dir
        / "level1"
        / "resources"
        / "level2"
        / "resources"
        / "level3"
        / "level3.md"
    ).is_file()
    assert not (
        first_result.resources_dir
        / "level1"
        / "resources"
        / "level2"
        / "resources"
        / "level3"
        / "resources"
        / "level4"
        / "level4.md"
    ).exists()


def test_parse_ole10native_stream_extracts_original_payload():
    module = load_module()
    payload = b"actual embedded file bytes"
    label = "附件.xlsx".encode("gbk") + b"\x00"
    original_path = "C:\\temp\\附件.xlsx".encode("gbk") + b"\x00"
    temp_path = "C:\\Users\\tester\\AppData\\Local\\Temp\\附件.xlsx".encode("gbk") + b"\x00"
    native_body = (
        b"\x02\x00"
        + label
        + original_path
        + b"\x00\x00\x03\x00"
        + len(temp_path).to_bytes(4, "little")
        + temp_path
        + len(payload).to_bytes(4, "little")
        + payload
    )
    native = len(native_body).to_bytes(4, "little") + native_body

    result = module.parse_ole10native_stream(native)

    assert result is not None
    assert result.filename == "附件.xlsx"
    assert result.payload == payload


def test_vector_image_resource_links_converted_png(tmp_path, monkeypatch):
    module = load_module()

    def fake_convert(source_path):
        png_path = source_path.with_suffix(".png")
        png_path.write_bytes(PNG_BYTES)
        return png_path

    monkeypatch.setattr(module, "convert_vector_image_to_png", fake_convert)
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()

    resource = converter.write_image_resource("image_001.emf", "word/media/image1.emf", b"fake-emf")

    assert resource.filename == "image_001.png"
    assert resource.markdown_link == "resources/image_001.png"
    assert not (tmp_path / "resources" / "image_001.emf").exists()
    assert (tmp_path / "resources" / "image_001.png").read_bytes() == PNG_BYTES


def test_vector_image_resource_keeps_original_when_conversion_fails(tmp_path, monkeypatch):
    module = load_module()

    monkeypatch.setattr(module, "convert_vector_image_to_png", lambda source_path: None)
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()

    resource = converter.write_image_resource("image_001.emf", "word/media/image1.emf", b"fake-emf")

    assert resource.filename == "image_001.emf"
    assert resource.markdown_link == "resources/image_001.emf"
    assert (tmp_path / "resources" / "image_001.emf").read_bytes() == b"fake-emf"


def test_large_image_split_respects_file_size_threshold(tmp_path):
    module = load_module()
    source = tmp_path / "large.png"
    create_split_fixture_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=source.stat().st_size + 1,
        min_pixels=1,
        max_part_pixels=120_000,
    )

    assert parts == []


def test_large_image_split_respects_resolution_threshold(tmp_path):
    module = load_module()
    source = tmp_path / "large.png"
    create_split_fixture_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1000 * 600 + 1,
        max_part_pixels=120_000,
    )

    assert parts == []


def test_large_image_split_links_are_rendered_near_original_resource(tmp_path):
    module = load_module()
    source = tmp_path / "fixture.png"
    create_split_fixture_png(source)
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()
    converter.split_large_images = True
    converter.split_min_bytes = 0
    converter.split_min_pixels = 1
    converter.split_max_part_pixels = 300_000
    converter.split_max_parts = 4
    converter.split_min_corridor_width = 40
    converter._split_resources_by_path = {}

    resource = converter.write_resource("large.png", "word/media/large.png", image_bytes(source))
    converter.register_split_image_resource(resource)
    rendered = converter.render_resource_split_links(resource)

    assert "![局部拆分图<1>](resources/large_parts/part_001.png)" in rendered
    assert (tmp_path / "resources" / "large_parts" / "part_001.png").is_file()


def test_large_image_split_replaces_original_image_link(tmp_path):
    module = load_module()
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()
    part_dir = converter.resources_dir / "large_parts"
    part_dir.mkdir()
    part = part_dir / "part_001.png"
    part.write_bytes(PNG_BYTES)
    resource = module.Resource(
        filename="large.png",
        path=converter.resources_dir / "large.png",
        markdown_link="resources/large.png",
        part_name="word/media/large.png",
    )
    converter._split_resources_by_path = {
        resource.path: [
            module.Resource(
                filename=part.name,
                path=part,
                markdown_link="resources/large_parts/part_001.png",
                part_name="word/media/large.png#split/001",
            )
        ]
    }

    rendered = converter.render_image_resource(resource)

    assert "resources/large.png" not in rendered
    assert rendered == "\n![局部拆分图<1>](resources/large_parts/part_001.png)\n"


def test_large_image_split_replaces_original_embedded_link(tmp_path):
    module = load_module()
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()
    part_dir = converter.resources_dir / "embedded_parts"
    part_dir.mkdir()
    part = part_dir / "part_001.png"
    part.write_bytes(PNG_BYTES)
    resource = module.Resource(
        filename="embedded.png",
        path=converter.resources_dir / "embedded.png",
        markdown_link="resources/embedded.png",
        part_name="word/embeddings/embedded.png",
    )
    converter._split_resources_by_path = {
        resource.path: [
            module.Resource(
                filename=part.name,
                path=part,
                markdown_link="resources/embedded_parts/part_001.png",
                part_name="word/embeddings/embedded.png#split/001",
            )
        ]
    }

    rendered = converter.render_embedded_resource(resource)

    assert "resources/embedded.png" not in rendered
    assert rendered == "\n![局部拆分图<1>](resources/embedded_parts/part_001.png)\n"


def test_embedding_summary_replaces_original_link_when_split_exists(tmp_path):
    module = load_module()
    converter = object.__new__(module.DocxMarkdownConverter)
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()
    part_dir = converter.resources_dir / "embedded_parts"
    part_dir.mkdir()
    part = part_dir / "part_001.png"
    part.write_bytes(PNG_BYTES)
    resource = module.Resource(
        filename="embedded.png",
        path=converter.resources_dir / "embedded.png",
        markdown_link="resources/embedded.png",
        part_name="word/embeddings/embedded.png",
    )
    converter._split_resources_by_path = {
        resource.path: [
            module.Resource(
                filename=part.name,
                path=part,
                markdown_link="resources/embedded_parts/part_001.png",
                part_name="word/embeddings/embedded.png#split/001",
            )
        ]
    }

    rendered = converter.render_embedding_summary([resource])

    assert "resources/embedded.png" not in rendered
    assert "![局部拆分图<1>](resources/embedded_parts/part_001.png)" in rendered


def test_large_image_split_uses_blank_corridor_between_independent_flows(tmp_path):
    module = load_module()
    source = tmp_path / "corridor.png"
    create_split_fixture_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1,
        max_part_pixels=300_000,
        max_parts=4,
        min_corridor_width=40,
    )

    assert len(parts) == 2


def test_large_image_split_ignores_light_watermark_in_corridor(tmp_path):
    module = load_module()
    source = tmp_path / "watermark.png"
    create_watermarked_corridor_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1,
        max_part_pixels=300_000,
        max_parts=4,
        min_corridor_width=40,
    )

    assert len(parts) == 2


def test_large_image_split_refuses_connector_crossing_corridor(tmp_path):
    module = load_module()
    source = tmp_path / "connected.png"
    create_connected_panels_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1,
        max_part_pixels=300_000,
        max_parts=4,
        min_corridor_width=40,
    )

    assert parts == []


def test_large_image_split_never_generates_more_than_four_parts(tmp_path):
    module = load_module()
    source = tmp_path / "many.png"
    create_many_panels_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1,
        max_part_pixels=180_000,
        max_parts=4,
        min_corridor_width=40,
    )

    assert 1 < len(parts) <= 4


def test_large_image_split_skips_image_without_safe_corridor(tmp_path):
    module = load_module()
    source = tmp_path / "single.png"
    create_single_component_png(source)

    parts = module.split_large_image_file(
        source,
        min_bytes=0,
        min_pixels=1,
        max_part_pixels=120_000,
        max_parts=4,
        min_corridor_width=40,
    )

    assert parts == []


def test_blank_corridor_finder_rejects_line_crossing_the_band():
    pytest.importorskip("numpy")
    module = load_module()
    image = Image.new("RGB", (300, 180), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 30, 100, 150), fill="black")
    draw.rectangle((200, 30, 280, 150), fill="black")
    draw.line((100, 90, 200, 90), fill="black", width=4)
    mask = module.image_content_mask(image)

    corridors = module.find_blank_corridors(
        mask,
        (0, 0, 300, 180),
        axis="x",
        min_width=30,
    )

    assert corridors == []


def test_split_cli_defaults_to_four_parts_and_safe_corridors():
    module = load_module()
    args = module.parse_args(["input.docx"])

    assert args.split_max_parts == 4
    assert args.split_min_corridor_width == 40


def test_cli_version_outputs_release_version(capsys):
    module = load_module()

    with pytest.raises(SystemExit) as exc_info:
        module.parse_args(["--version"])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out.strip() == "MarkDocsDown 1.2"


def test_cli_help_documents_defaults_and_supported_formats(capsys):
    module = load_module()

    with pytest.raises(SystemExit) as exc_info:
        module.parse_args(["--help"])

    help_text = capsys.readouterr().out
    assert exc_info.value.code == 0
    assert "MarkDocsDown 1.2" in help_text
    assert "input.docx -> input/input.md" in help_text
    assert "input/resources/" in help_text
    assert ".doc/.xls" in help_text
    assert "--max-recursion-depth" in help_text
    assert "-o" not in help_text
    assert "--output" not in help_text
    assert "--resources-dir" not in help_text


def test_cli_rejects_custom_output_and_resources_dir_options(capsys):
    module = load_module()

    with pytest.raises(SystemExit) as output_exc:
        module.parse_args(["input.docx", "--output", "custom.md"])
    with pytest.raises(SystemExit) as resources_exc:
        module.parse_args(["input.docx", "--resources-dir", "custom-resources"])

    assert output_exc.value.code == 2
    assert resources_exc.value.code == 2
    assert "unrecognized arguments" in capsys.readouterr().err


def test_main_ensures_runtime_dependencies_before_conversion(tmp_path, monkeypatch):
    module = load_module()
    input_path = tmp_path / "book.xlsx"
    create_fixture_xlsx(input_path)
    calls = []

    def fake_ensure_runtime_dependencies():
        calls.append("deps")

    def fake_convert_document_tree_to_markdown(*args, **kwargs):
        assert calls == ["deps"]
        markdown_path = tmp_path / "book" / "book.md"
        resources_dir = tmp_path / "book" / "resources"
        return [module.ConversionResult(markdown_path, resources_dir, [], [])]

    monkeypatch.setattr(module, "ensure_runtime_dependencies", fake_ensure_runtime_dependencies, raising=False)
    monkeypatch.setattr(module, "convert_document_tree_to_markdown", fake_convert_document_tree_to_markdown)

    assert module.main([str(input_path)]) == 0


def test_rejects_markdown_input(tmp_path):
    module = load_module()
    input_path = tmp_path / "already.md"
    input_path.write_text("# 已经是 Markdown", encoding="utf-8")

    with pytest.raises(module.ConversionError, match="不支持的输入格式"):
        module.convert_word_to_markdown(input_path)


# ---------------------------------------------------------------------------
# P3-14 补充：PDF 转换 + 损坏文件容错（与现有 pytest 风格一致；仅依赖 fitz）
# ---------------------------------------------------------------------------

import fitz as _fitz  # PyMuPDF：脚本自身 convert_pdf_to_markdown 的运行期依赖


def _build_pdf(path: Path, text: str) -> None:
    """用 PyMuPDF 直接造一个含文本的最小 PDF，不依赖任何 Office 库。"""
    doc = _fitz.open()
    doc.new_page().insert_text((72, 72), text)
    doc.save(str(path))
    doc.close()


def test_convert_pdf_extracts_text_and_writes_markdown(tmp_path):
    """P3-14：convert_pdf_to_markdown 应生成 .md 并保留文本内容。"""
    module = load_module()
    pdf_path = tmp_path / "sample.pdf"
    _build_pdf(pdf_path, "Hello PDF world")

    result = module.convert_pdf_to_markdown(pdf_path)

    markdown_path = tmp_path / "sample" / "sample.md"
    assert result.markdown_path == markdown_path
    assert result.markdown_path.is_file()
    text = markdown_path.read_text(encoding="utf-8")
    assert "# sample" in text
    assert "Hello PDF world" in text


def test_convert_document_dispatches_pdf(tmp_path):
    """P3-14：convert_document_to_markdown 应识别 .pdf 并交给 PDF 分支。"""
    module = load_module()
    pdf_path = tmp_path / "dispatch.pdf"
    _build_pdf(pdf_path, "dispatch ok")

    result = module.convert_document_to_markdown(pdf_path)

    assert result.markdown_path.is_file()
    assert "dispatch ok" in result.markdown_path.read_text(encoding="utf-8")


def test_corrupt_pdf_raises_conversion_error(tmp_path):
    """P3-14：损坏 PDF 输入必须抛 ConversionError，而非未捕获异常。"""
    module = load_module()
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"%PDF-1.4\ngarbage not a real pdf")
    with pytest.raises(module.ConversionError):
        module.convert_pdf_to_markdown(broken)


def test_recursive_conversion_expands_zip_into_current_directory(tmp_path, monkeypatch):
    module = load_module()
    root = tmp_path / "root.xlsx"
    create_fixture_xlsx(root)
    first_result = module.convert_document_to_markdown(root)
    first_result.resources_dir.mkdir(parents=True)

    inner = tmp_path / "inner.xlsx"
    create_fixture_xlsx(inner)
    archive = first_result.resources_dir / "bundle.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.write(inner, "inner.xlsx")
        zf.writestr("notes.txt", "ignore me")
    first_result.markdown_path.write_text(
        "# root\n\n嵌入文档: [bundle.zip](resources/bundle.zip)\n",
        encoding="utf-8",
    )
    original_convert_document_to_markdown = module.convert_document_to_markdown

    def fake_convert_document_to_markdown(source, *args, **kwargs):
        if Path(source).resolve() == root.resolve():
            return first_result
        return original_convert_document_to_markdown(source, *args, **kwargs)

    monkeypatch.setattr(module, "convert_document_to_markdown", fake_convert_document_to_markdown)

    results = module.convert_document_tree_to_markdown(root)
    markdown = first_result.markdown_path.read_text(encoding="utf-8")

    assert (first_result.resources_dir / "inner.xlsx").is_file()
    assert (first_result.resources_dir / "inner" / "inner.md").is_file()
    assert not (first_result.resources_dir / "bundle" / "inner.xlsx").exists()
    assert "[bundle.zip](resources/bundle.zip)" in markdown
    assert "[inner.xlsx](resources/inner/inner.md)" in markdown
    assert "[notes.txt](resources/notes.txt)" in markdown
    assert len(results) == 2


def test_legacy_doc_prefers_sibling_docx_when_it_has_more_embeddings(tmp_path, monkeypatch):
    module = load_module()
    doc_path = tmp_path / "legacy.doc"
    doc_path.write_bytes(b"legacy doc bytes")

    sibling_docx = tmp_path / "legacy.docx"
    doc = Document()
    doc.add_heading("手工转换版本", level=1)
    doc.add_paragraph("正文。")
    doc.save(sibling_docx)
    inject_embedded_xlsx(sibling_docx)

    def fake_convert_legacy_doc_to_docx(source, temp_dir):
        converted = temp_dir / "legacy.docx"
        create_plain_fixture_docx(converted)
        return converted

    monkeypatch.setattr(module, "convert_legacy_doc_to_docx", fake_convert_legacy_doc_to_docx)

    result = module.convert_legacy_word_to_markdown(doc_path)

    markdown = result.markdown_path.read_text(encoding="utf-8")
    assert "手工转换版本" in markdown
    assert "embedded_001.xlsx" in markdown
    assert (result.resources_dir / "embedded_001.xlsx").is_file()


def test_vsdx_is_rendered_as_one_image(tmp_path, monkeypatch):
    module = load_module()
    vsdx_path = tmp_path / "diagram.vsdx"
    vsdx_path.write_bytes(b"PK\x03\x04fake-vsdx")

    def fake_rasterize(source, output_path):
        output_path.write_bytes(b"png")
        return output_path

    monkeypatch.setattr(module, "rasterize_vsdx_to_png", fake_rasterize)

    result = module.convert_document_to_markdown(vsdx_path)

    markdown = result.markdown_path.read_text(encoding="utf-8")
    assert "![diagram.png](resources/diagram.png)" in markdown
    assert "part_" not in markdown
    assert result.images == [result.resources_dir / "diagram.png"]


def test_unknown_bin_embedding_is_discarded(tmp_path):
    module = load_module()

    class FakePackage:
        def namelist(self):
            return ["word/embeddings/oleObject1.bin"]

        def read(self, name):
            assert name == "word/embeddings/oleObject1.bin"
            return b"not a useful embedded file"

    converter = object.__new__(module.DocxMarkdownConverter)
    converter.package = FakePackage()
    converter.markdown_path = tmp_path / "out.md"
    converter.resources_dir = tmp_path / "resources"
    converter.resources_dir.mkdir()
    converter.content_types = {
        "word/embeddings/oleObject1.bin": "application/vnd.openxmlformats-officedocument.oleObject"
    }
    converter.embedded_documents = []
    converter._embedding_by_part = {}
    converter._split_resources_by_path = {}
    converter.split_large_images = True

    resource = converter.extract_embedding_part("word/embeddings/oleObject1.bin")

    assert resource is None
    assert list(converter.resources_dir.iterdir()) == []
    assert converter.embedded_documents == []


def test_recursive_conversion_skips_vsdx_resource_when_rasterization_fails(tmp_path, monkeypatch):
    module = load_module()
    root = tmp_path / "root.xlsx"
    create_fixture_xlsx(root)
    first_result = module.convert_document_to_markdown(root)
    first_result.resources_dir.mkdir(parents=True)
    (first_result.resources_dir / "diagram.vsdx").write_bytes(b"PK\x03\x04fake-vsdx")

    def fail_rasterize(source, output_path):
        raise module.ConversionError("cannot render")

    monkeypatch.setattr(module, "rasterize_vsdx_to_png", fail_rasterize)

    results = module.convert_document_tree_to_markdown(root)

    assert len(results) == 1
    assert results[0].markdown_path == first_result.markdown_path


def test_vsdx_rasterization_falls_back_to_package_summary(tmp_path, monkeypatch):
    module = load_module()
    vsdx_path = tmp_path / "summary.vsdx"
    with zipfile.ZipFile(vsdx_path, "w") as zf:
        zf.writestr("[Content_Types].xml", "<Types/>")
        zf.writestr(
            "visio/pages/page1.xml",
            '<PageContents xmlns="http://schemas.microsoft.com/office/visio/2012/main">'
            "<Shapes><Shape><Text>开户流程</Text></Shape></Shapes>"
            "</PageContents>",
        )

    monkeypatch.setattr(module, "find_libreoffice_executable", lambda: None)

    image_path = module.rasterize_vsdx_to_png(vsdx_path, tmp_path / "summary.png")

    assert image_path.is_file()
    assert image_path.suffix == ".png"
    assert image_path.stat().st_size > 0


def test_recursive_conversion_skips_vsdx_when_preview_png_exists(tmp_path, monkeypatch):
    module = load_module()
    root = tmp_path / "root.xlsx"
    create_fixture_xlsx(root)
    first_result = module.convert_document_to_markdown(root)
    first_result.resources_dir.mkdir(parents=True)
    (first_result.resources_dir / "diagram.vsdx").write_bytes(b"PK\x03\x04fake-vsdx")
    (first_result.resources_dir / "diagram.png").write_bytes(b"png")

    def fail_if_called(source, output_path):
        raise AssertionError("previewed VSDX should not be converted again")

    monkeypatch.setattr(module, "rasterize_vsdx_to_png", fail_if_called)

    results = module.convert_document_tree_to_markdown(root)

    assert len(results) == 1
    assert not (first_result.resources_dir / "diagram" / "diagram.md").exists()
