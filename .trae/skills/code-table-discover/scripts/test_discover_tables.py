"""discover_tables.py 回归测试。"""

import importlib.util
import tempfile
from pathlib import Path


def load_module():
    spec = importlib.util.spec_from_file_location(
        "discover_tables", Path(__file__).with_name("discover_tables.py")
    )
    module = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_camel_to_table_accepts_dao_and_bo():
    dt = load_module()
    assert dt.camel_to_table("UserOrderDAO") == "USER_ORDER"
    assert dt.camel_to_table("UserOrderDAOImpl") == "USER_ORDER"
    assert dt.camel_to_table("UserOrderMapper") == "USER_ORDER"
    assert dt.camel_to_table("UserOrderRepository") == "USER_ORDER"
    # BO 是被剥前缀而非后缀，所以 "UserOrderBO" → 剥 "BO" 前缀得到 "UserOrder" → "USER_ORDER"
    assert dt.camel_to_table("UserOrderBO") == "USER_ORDER"
    # IBO/QBO 同理
    assert dt.camel_to_table("IUserOrderBO") == "USER_ORDER"


def test_camel_to_table_rejects_non_data_layer_suffixes():
    """修复 P2-3：拒绝 Service/SV/Controller 等非数据层类名被推断为表。"""
    dt = load_module()
    for name in (
        "OrderService",
        "OrderSV",
        "OrderController",
        "OrderHandler",
        "OrderTest",
        "OrderUtil",
        "OrderHelper",
        "OrderConfig",
        "OrderDTO",
        "OrderVO",
        "OrderForm",
        "OrderModel",
        "OrderEnum",
        "OrderFactory",
    ):
        assert dt.camel_to_table(name) is None, f"{name} 不应被推断为表"


def test_can_merge_hit_filters_low_confidence_and_unknown():
    """can_merge_hit 不是死代码（line 636 有调用）。验证其过滤逻辑。"""
    dt = load_module()
    hit_low = dt.TableHit(table="t1", confidence="low")
    ok, reason = dt.can_merge_hit(hit_low)
    assert ok is False and "低置信度" in reason

    hit_unknown = dt.TableHit(table="t2", confidence="high", meaning="未知含义")
    ok, reason = dt.can_merge_hit(hit_unknown)
    assert ok is False and "未知含义" in reason

    hit_inferred = dt.TableHit(
        table="t3", confidence="high", meaning="根据表前缀推断：USER 业务域"
    )
    ok, reason = dt.can_merge_hit(hit_inferred)
    assert ok is False and "推断" in reason

    hit_valid = dt.TableHit(
        table="t4", confidence="high", meaning="用户订单主表"
    )
    ok, reason = dt.can_merge_hit(hit_valid)
    assert ok is True and reason == ""


def test_scan_file_does_not_treat_service_class_as_table():
    """扫描含 Service 和 DAO 两种类名的源文件，确认 Service 不会被加入 hits。"""
    dt = load_module()
    with tempfile.TemporaryDirectory() as td:
        repo = Path(td) / "crm-ord"
        (repo / "src").mkdir(parents=True)
        java = repo / "src" / "OrderService.java"
        java.write_text(
            "package demo;\n"
            "class OrderService {\n"
            "  public void process() {\n"
            "    orderDao.query();\n"
            "  }\n"
            "}\n",
            encoding="utf-8",
        )
        dao = repo / "src" / "OrderDAO.java"
        dao.write_text(
            "package demo;\n"
            "class OrderDAO {\n"
            "  public void query() {}\n"
            "}\n",
            encoding="utf-8",
        )
        dt._file_content_cache = {}
        hits: dict = {}
        dt.scan_file(java, repo, "crm-ord", hits)
        # OrderService 不应被加入 hits（Service 后缀被拒绝）
        assert "ORDER_SERVICE" not in hits
        dt.scan_file(dao, repo, "crm-ord", hits)
        # OrderDAO 应被加入 hits
        assert "ORDER" in hits
