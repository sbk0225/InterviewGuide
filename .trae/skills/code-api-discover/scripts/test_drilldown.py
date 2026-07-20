import importlib.util
from pathlib import Path


def load_drilldown_module():
    script_path = Path(__file__).with_name("drilldown.py")
    spec = importlib.util.spec_from_file_location("drilldown", script_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_output_dir_uses_layer_package_method_layout():
    drilldown = load_drilldown_module()

    path = drilldown.build_output_path(
        ".ai-sdd/context/system/api-drilldown",
        "service-layer",
        "com.example.IFooService",
        "queryFoo",
    )

    assert path == (
        ".ai-sdd/context/system/api-drilldown/service-layer/"
        "com.example.IFooService/queryFoo.md"
    )


def test_report_uses_local_api_drilldown_template():
    drilldown = load_drilldown_module()
    root = drilldown.CallNode(
        "FooServiceImpl",
        "queryFoo",
        "demo/src/FooServiceImpl.java",
        0,
        body="{ return queryDao.queryFoo(name); }",
        javadoc="查询 Foo 信息。",
    )

    report = drilldown.render_full_report(
        root,
        method="queryFoo",
        class_name="FooServiceImpl",
        source_iface="com.example.IFooService",
        module="service-layer",
    )

    assert report.startswith("# queryFoo\n")
    assert "## 基本信息" in report
    assert "**方法名**: `queryFoo`" in report
    assert "**原始接口**: `com.example.IFooService`" in report
    assert "**层次**: `service-layer`" in report
    assert "**实现类**: `FooServiceImpl`" in report
    assert "**源文件**: `demo/src/FooServiceImpl.java`" in report
    assert "**业务描述**: 查询 Foo 信息。" in report
    assert "## 方法签名" in report
    assert "## 调用方式" in report
    assert "## 参数说明" in report
    assert "## 返回值" in report
    assert "## 调用链" in report
    assert "## 统计摘要" not in report


def test_cycle_detection_uses_parent_context_and_resolved_file(tmp_path):
    """循环检测必须区分：1) 同名局部变量在不同方法里调用；2) 真正循环。

    修复后期望：从 A.parent 进入 ZServiceImpl.handle 之后，再次遇到
    zserviceimpl.handle 时 parent_key 与 resolved_key 都会命中 → 不再展开。
    """
    drilldown = load_drilldown_module()

    (tmp_path / "A.java").write_text(
        "class A {\n"
        "  public void parent() {\n"
        "    zserviceimpl.handle();\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "ZServiceImpl.java").write_text(
        "class ZServiceImpl {\n"
        "  public void handle() {\n"
        "    zserviceimpl.handle();\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )

    drilldown._file_content_cache.clear()
    drilldown._find_file_cache.clear()
    drilldown._method_bodies_cache.clear()
    drilldown.SOURCE_DIRS = [""]

    root_a = drilldown.build_call_tree("A", "parent", str(tmp_path), max_depth=3)
    assert root_a.class_name == "A"
    assert root_a.method_name == "parent"
    assert len(root_a.children) == 1
    child = root_a.children[0]
    assert child.class_name == "zserviceimpl"
    assert child.method_name == "handle"
    assert child.file_path and child.file_path.lower().endswith("zserviceimpl.java")
    # 真正循环：不应再向下展开
    assert child.children == []


def test_cycle_detection_does_not_block_distinct_parent_calls(tmp_path):
    """同名局部变量 `zserviceimpl.handle()` 在不同父方法里出现，不应被误判为循环。"""
    drilldown = load_drilldown_module()

    (tmp_path / "A.java").write_text(
        "class A {\n"
        "  public void m1() { zserviceimpl.handle(); }\n"
        "  public void m2() { zserviceimpl.handle(); }\n"
        "}\n",
        encoding="utf-8",
    )
    (tmp_path / "ZServiceImpl.java").write_text(
        "class ZServiceImpl {\n"
        "  public void handle() {}\n"
        "}\n",
        encoding="utf-8",
    )

    drilldown._file_content_cache.clear()
    drilldown._find_file_cache.clear()
    drilldown._method_bodies_cache.clear()
    drilldown.SOURCE_DIRS = [""]

    root = drilldown.build_call_tree("A", "m1", str(tmp_path), max_depth=2)
    assert len(root.children) == 1
    assert root.children[0].class_name == "zserviceimpl"
    assert root.children[0].method_name == "handle"


# ---------------------------------------------------------------------------
# P3-15 补充：drilldown.py 关键函数基础覆盖
# ---------------------------------------------------------------------------


def test_extract_method_bodies_returns_top_level_methods():
    """P3-15：extract_method_bodies 必须返回顶层方法体；不进入嵌套大括号。"""
    drilldown = load_drilldown_module()
    content = (
        "class Foo {\n"
        "  public void m1() { return; }\n"
        "  public void m2() { if (a) { b(); c(); } else { d(); } }\n"
        "  public String m3() { return \"ok {not closed\"; }\n"
        "}\n"
    )
    bodies = drilldown.extract_method_bodies(content)
    assert "m1" in bodies and "m2" in bodies and "m3" in bodies
    assert "b();" in bodies["m2"]
    assert "d();" in bodies["m2"]
    # 字符串里的 '{' 不应破坏深度计数导致 m3 提前闭合
    assert bodies["m3"].rstrip().endswith("}")


def test_extract_javadoc_strips_block_comment_markers():
    """P3-15：extract_javadoc 必须把 Javadoc 转为纯文本并去除注释符号。"""
    drilldown = load_drilldown_module()
    content = (
        "/** 查询 Foo 信息\n * @param name 名称\n */\n"
        "public void queryFoo(String name) { return; }\n"
    )
    doc = drilldown.extract_javadoc(content, "queryFoo")
    assert doc is not None
    assert "查询 Foo 信息" in doc
    assert "*/" not in doc
    assert "/**" not in doc
    assert "queryFoo" not in doc  # 注释前的签名不应被吸入


def test_find_calls_in_body_dedups_by_type_method_pair():
    """P3-15：find_calls_in_body 必须按 (type, method) 去重，保留出现顺序。"""
    drilldown = load_drilldown_module()
    body = (
        "fooService.query(a);\n"
        "barDao.get(b);\n"
        "fooService.query(c);\n"  # 重复
        "fooService.update(d);\n"
    )
    calls = drilldown.find_calls_in_body(body)
    keys = [tuple(c) for c in calls]
    assert keys.count(("fooService", "query")) == 1
    assert ("fooService", "update") in keys
    # 首次出现位置应在重复出现之前
    assert keys.index(("fooService", "query")) < keys.index(("fooService", "update"))


def test_derive_source_iface_returns_fqcn_for_impl_class(tmp_path):
    """P3-15：derive_source_iface 必须从源文件 package 声明构造 FQCN。"""
    drilldown = load_drilldown_module()
    impl = tmp_path / "FooServiceImpl.java"
    impl.write_text(
        "package com.example.svc;\n"
        "public class FooServiceImpl {\n"
        "  public void query() { return; }\n"
        "}\n",
        encoding="utf-8",
    )
    drilldown._file_content_cache.clear()
    drilldown._find_file_cache.clear()
    fqcn = drilldown.derive_source_iface("FooServiceImpl", str(tmp_path))
    assert fqcn == "com.example.svc.FooServiceImpl"


def test_derive_source_iface_passthrough_for_already_qualified_name():
    """P3-15：已是 FQCN 时直接返回，不查文件。"""
    drilldown = load_drilldown_module()
    fqcn = drilldown.derive_source_iface("com.example.Foo", "/nonexistent")
    assert fqcn == "com.example.Foo"


def test_derive_source_iface_returns_none_for_unknown_class(tmp_path):
    """P3-15：找不到源文件时返回 None。"""
    drilldown = load_drilldown_module()
    drilldown._file_content_cache.clear()
    drilldown._find_file_cache.clear()
    assert drilldown.derive_source_iface("NotExistImpl", str(tmp_path)) is None
