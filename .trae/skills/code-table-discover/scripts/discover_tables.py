#!/usr/bin/env python3
"""发现 DAO 关联的数据库表及业务含义。

只读扫描后端代码仓库中的 DAO/BO/IValue/Engine/Mapper 等数据访问层代码，
按综合证据排序高频表，并为 DAO/实体复用分析生成索引。

含义推断仅依赖 SQL 实测、BO meta 注释、数据访问符号（DAO/Engine/Mapper 类名）和
`.ai-sdd/context/data/` 下已沉淀的业务含义索引；不基于硬编码表前缀做项目特定推断，
不同项目可在 context 索引中自行维护表前缀与业务含义的映射。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple


DAO_PATH_PARTS = {
    "dao",
    "bo",
    "boimpl",
    "engine",
    "engines",
    "ivalue",
    "ivalues",
    "mapper",
    "mappers",
    "repository",
    "repositories",
    "entity",
    "entities",
    "structure",
}

SOURCE_SUFFIXES = {
    ".java",
    ".xml",
    ".bo",
    ".sql",
    ".properties",
    ".yml",
    ".yaml",
}

SKIP_DIRS = {
    ".git",
    ".gitnexus",
    "target",
    "build",
    "bin",
    "classes",
    "out",
    "dist",
    "node_modules",
    ".idea",
    ".gradle",
    ".settings",
    "test-output",
}

SQL_TABLE_RE = re.compile(
    r"\b(?:from|join|update|into|merge\s+into|delete\s+from|truncate\s+table)\s+"
    r"([A-Za-z_][A-Za-z0-9_$#]*(?:\.[A-Za-z_][A-Za-z0-9_$#]*)?)",
    re.IGNORECASE,
)

BO_META_RE = re.compile(
    r"(?:table(?:Name)?|tablename|TableName|TABLE_NAME|table_name)\s*[:=]\s*['\"]?([A-Za-z_][A-Za-z0-9_$#]*)",
    re.IGNORECASE,
)

CLASS_NAME_RE = re.compile(r"\b(?:class|interface)\s+([A-Za-z_][A-Za-z0-9_]*)")
IMPORT_BO_RE = re.compile(r"\bimport\s+([A-Za-z0-9_.]*\.(?:BO|QBO)[A-Za-z0-9_]*(?:Engine|Bean|Value));")
BO_CALL_RE = re.compile(r"\b((?:BO|QBO)[A-Za-z0-9_]*(?:Engine|Bean|Value))\b")

MARKDOWN_INDEX_RE = re.compile(r"^\|\s*`?([A-Z][A-Z0-9_$#]+)`?\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")
HEADER_RE = re.compile(r"^##+\s+(.+?)\s*$")

STOP_TABLES = {
    "SELECT",
    "WHERE",
    "SET",
    "VALUES",
    "DUAL",
    "NULL",
    "DATE",
    "SYSDATE",
    "COUNT",
    "SUM",
    "MAX",
    "MIN",
    "AVG",
}

# 表前缀业务含义的硬编码推断已移除。不同项目的表前缀含义差异较大，不能把
# 某个工作区的表名前缀约定写成通用规则。
# 含义推断顺序：业务含义索引（.ai-sdd/context/data/）> SQL 实测 > BO meta > 数据访问符号。

# 仓库名 → 数据表业务含义索引中的章节标题。
# 默认为空，运行时由 `load_repo_to_section_from_profile(workspace)` 从
# project-profile.yaml -> repositories[] 自动构造（优先使用 role/description 作为中文标题，否则退化为 name）。
# `section_for_hit` 和 `create_context_file_skeleton` 共用本字典；未命中的 repo 退化为 `其他（<repo>）`。
REPO_TO_SECTION: Dict[str, str] = {}


@dataclass
class TableHit:
    table: str
    repos: Set[str] = field(default_factory=set)
    score: int = 0
    evidence: Counter = field(default_factory=Counter)
    files: Counter = field(default_factory=Counter)
    dao_candidates: Counter = field(default_factory=Counter)
    symbols: Counter = field(default_factory=Counter)
    meaning: str = ""
    group: str = ""
    center: str = ""
    confidence: str = "low"


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".", help="工作区根目录，默认当前目录。")
    parser.add_argument("--repo", action="append", default=[], help="要扫描的仓库名称或路径，可重复传入。")
    parser.add_argument("--top", type=int, default=100, help="输出表数量，默认 100。")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown", help="输出格式。")
    parser.add_argument("--output", help="可选的预览结果输出文件。")
    parser.add_argument("--business-index", help="数据表业务含义索引 Markdown 文件路径。")
    parser.add_argument(
        "--write-context",
        action="store_true",
        help="将缺失表合并到 .ai-sdd/context/data 中已有的数据表业务含义索引。",
    )
    parser.add_argument(
        "--context-output",
        help="可选的已有数据上下文合并目标；默认使用数据表业务含义索引，不用于创建独立报告。",
    )
    parser.add_argument(
        "--context-index",
        help="context-index.yaml 的路径；当 --output 创建了新文件且该路径不在 context-index.yaml 中时，自动追加 on-demand 条目。",
    )
    return parser.parse_args(argv)


def read_text(path: Path) -> str:
    for enc in ("utf-8", "gbk", "gb18030", "latin-1"):
        try:
            return path.read_text(encoding=enc, errors="strict")
        except UnicodeDecodeError:
            continue
        except OSError:
            return ""
    try:
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def normalize_table(raw: str) -> Optional[str]:
    table = raw.strip().strip("`\"'[](){};,")
    if "." in table:
        table = table.split(".")[-1]
    table = re.sub(r"\$\{[^}]+\}", "", table)
    table = re.sub(r"\{[^}]+\}", "", table)
    table = table.upper()
    table = table.rstrip("_")
    if not table or table in STOP_TABLES:
        return None
    if len(table) < 3:
        return None
    if not re.match(r"^[A-Z][A-Z0-9_$#]*$", table):
        return None
    return table


def camel_to_table(name: str) -> Optional[str]:
    """从类/接口名推断表名。

    仅接受数据层/BO 层的命名约定。**拒绝** Service / SV / Controller / Handler
    / Test / Util / Helper / Config / VO / DTO / Form 等非数据层类名作为推断来源，
    避免将业务组件误识别为数据库表（修复 P2-3："名称到表的推断过于激进"）。

    接受的后缀：
      - DAO / DAOImpl / Mapper / Repository / Engine
      - BO / QBO / IBO  / Bean / Value / IValue
      - Impl（仅当已剥掉上面任一后缀时保留 — 与"先剥后缀再拆分"逻辑一致）
    """
    original = name
    # 只去掉纯接口前缀 "I"（后接大写字母）；保留 "Ins"、"Impl" 等以小写字母延续的前缀
    name = re.sub(r"^(?:I(?=[A-Z])|BO|QBO)", "", name)
    name = re.sub(r"(?:DAOImpl|DAO|Engine|Bean|Value|IValue|Mapper|Repository|BO|QBO|Impl)$", "", name)
    if not name or name == original and len(name) < 4:
        return None
    # 拒绝非数据层后缀：若原始名字以这些结尾（剥离规则未覆盖），说明它根本不是
    # DAO/BO/Mapper 等，不应被推断为表。
    non_data_layer_suffixes = (
        "Service", "SV", "Controller", "Handler", "Interceptor", "Listener",
        "Test", "Tests", "Util", "Utils", "Helper", "Helpers", "Config",
        "Configuration", "VO", "DTO", "Form", "Model", "Enum", "Constant",
        "Constants", "Exception", "Factory", "Builder", "Strategy",
    )
    if original.endswith(non_data_layer_suffixes):
        return None
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    name = name.replace("__", "_").upper()
    return normalize_table(name)


def _is_data_layer_repo(repo_type: str) -> bool:
    """判定一个 repository type 是否包含数据访问层（DAO/Mapper 等）。

    与 load_repo_to_section_from_profile 中的过滤逻辑保持完全一致：
    type 字段（小写后）为 "backend" 即视为包含数据访问层（V2.1 画像仅定义 backend / frontend-h5 / frontend-pc）。
    """
    type_ = (repo_type or "").lower()
    return "backend" in type_


def load_project_repos(workspace: Path) -> List[str]:
    explicit = []
    for filename in ("project-profile.yaml", "project-config.yaml", "project-config.yml"):
        path = workspace / filename
        if not path.exists():
            continue
        text = read_text(path)
        current: Dict[str, str] = {}
        in_repos = False
        for line in text.splitlines():
            if re.match(r"^repositories:\s*$", line):
                in_repos = True
                continue
            if in_repos and re.match(r"^[A-Za-z_][A-Za-z0-9_-]*:\s*", line) and not line.startswith(" "):
                break
            m_name = re.match(r"\s*-\s+name:\s*[\"']?([^\"'#]+)", line)
            if m_name:
                if current.get("path") and _is_data_layer_repo(current.get("type", "")):
                    explicit.append(current["path"])
                current = {"name": m_name.group(1).strip()}
                continue
            m_key = re.match(r"\s+(path|type|language):\s*[\"']?([^\"'#]+)", line)
            if m_key and current is not None:
                current[m_key.group(1)] = m_key.group(2).strip()
        if current.get("path") and _is_data_layer_repo(current.get("type", "")):
            explicit.append(current["path"])
        if explicit:
            return explicit
    fallback = []
    for child in workspace.iterdir():
        if child.is_dir() and (child / "src").exists():
            fallback.append(child.name)
    return sorted(fallback)


def load_repo_to_section_from_profile(workspace: Path) -> Dict[str, str]:
    """从 project-profile.yaml -> repositories[] 解析仓库名到中文章节标题的映射。

    - 标题优先级：display_name > role > description > name；最终模板为 `{title}（{name}）`。
    - 仅返回 type=backend 的仓库；其它仓库不参与数据表索引分组。
    - 解析失败或文件缺失时返回空字典，由 `section_for_hit` 退化处理。
    """
    mapping: Dict[str, str] = {}
    for filename in ("project-profile.yaml", "project-config.yaml", "project-config.yml"):
        path = workspace / filename
        if not path.exists():
            continue
        text = read_text(path)
        current: Dict[str, str] = {}
        in_repos = False
        items: List[Dict[str, str]] = []
        for line in text.splitlines():
            if re.match(r"^repositories:\s*$", line):
                in_repos = True
                continue
            if in_repos and re.match(r"^[A-Za-z_][A-Za-z0-9_-]*:\s*", line) and not line.startswith(" "):
                break
            if not in_repos:
                continue
            m_name = re.match(r"\s*-\s+name:\s*[\"']?([^\"'#]+)", line)
            if m_name:
                if current:
                    items.append(current)
                current = {"name": m_name.group(1).strip()}
                continue
            m_key = re.match(r"\s+(path|type|language|role|description|display_name):\s*[\"']?([^\"'#]+)", line)
            if m_key and current is not None:
                current[m_key.group(1)] = m_key.group(2).strip().strip('"').strip("'")
        if current:
            items.append(current)
        for item in items:
            name = item.get("name", "").strip()
            type_ = item.get("type", "").lower()
            if not name or "backend" not in type_:
                continue
            title = item.get("display_name") or item.get("role") or item.get("description") or name
            mapping[name] = f"{title}（{name})"
        if mapping:
            return mapping
    return mapping


def load_business_index(path: Path) -> Dict[str, Dict[str, str]]:
    index: Dict[str, Dict[str, str]] = {}
    if not path.exists():
        return index
    section = ""
    for line in read_text(path).splitlines():
        header = HEADER_RE.match(line)
        if header:
            section = header.group(1).strip()
            continue
        m = MARKDOWN_INDEX_RE.match(line)
        if not m:
            continue
        table = normalize_table(m.group(1))
        if not table or table == "TABLE":
            continue
        index[table] = {
            "meaning": clean_cell(m.group(2)),
            "group": clean_cell(m.group(3)),
            "center": section,
        }
    return index


def clean_cell(value: str) -> str:
    value = re.sub(r"\*\*", "", value.strip())
    value = re.sub(r"<br\s*/?>", " / ", value)
    return value.strip()


def is_data_access_file(path: Path, repo_root: Path) -> bool:
    if path.suffix not in SOURCE_SUFFIXES:
        return False
    try:
        rel = path.relative_to(repo_root)
    except ValueError:
        rel = path
    parts = {p.lower() for p in rel.parts}
    if path.suffix == ".bo":
        return True
    if parts & DAO_PATH_PARTS:
        return True
    name = path.name.lower()
    return any(token in name for token in ("dao", "mapper", "engine", "bean", "ivalue", "repository"))


def iter_files(repo_root: Path) -> Iterable[Path]:
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        root_path = Path(root)
        for name in files:
            path = root_path / name
            if is_data_access_file(path, repo_root):
                yield path


def add_hit(
    hits: Dict[str, TableHit],
    table: Optional[str],
    repo: str,
    evidence: str,
    path: Path,
    weight: int,
    symbol: str = "",
    dao_symbol: str = "",
) -> None:
    if not table:
        return
    hit = hits.setdefault(table, TableHit(table=table))
    hit.repos.add(repo)
    hit.score += weight
    hit.evidence[evidence] += 1
    hit.files[str(path)] += 1
    if symbol:
        hit.symbols[symbol] += 1
    if dao_symbol:
        hit.dao_candidates[dao_symbol] += 1


def scan_file(path: Path, repo_root: Path, repo: str, hits: Dict[str, TableHit]) -> None:
    text = read_text(path)
    if not text:
        return
    rel_path = path.relative_to(repo_root.parent) if repo_root.parent in path.parents else path
    class_names = CLASS_NAME_RE.findall(text)
    dao_symbol = next((c for c in class_names if "DAO" in c or "Mapper" in c or "Repository" in c), "")

    for raw in SQL_TABLE_RE.findall(strip_comments(text)):
        add_hit(hits, normalize_table(raw), repo, "sql", rel_path, 8, dao_symbol=dao_symbol)

    if path.suffix == ".bo":
        for raw in BO_META_RE.findall(text):
            add_hit(hits, normalize_table(raw), repo, "bo-meta", rel_path, 6, dao_symbol=dao_symbol)

    for class_name in class_names:
        table = camel_to_table(class_name)
        if table:
            evidence = "dao-name" if "DAO" in class_name or "Mapper" in class_name else "bo-name"
            weight = 3 if evidence == "dao-name" else 4
            add_hit(hits, table, repo, evidence, rel_path, weight, symbol=class_name, dao_symbol=dao_symbol)

    for imported in IMPORT_BO_RE.findall(text):
        symbol = imported.rsplit(".", 1)[-1]
        add_hit(hits, camel_to_table(symbol), repo, "bo-import", rel_path, 3, symbol=symbol, dao_symbol=dao_symbol)

    for symbol in BO_CALL_RE.findall(text):
        add_hit(hits, camel_to_table(symbol), repo, "bo-call", rel_path, 2, symbol=symbol, dao_symbol=dao_symbol)


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.DOTALL)
    text = re.sub(r"//.*", " ", text)
    return text


def infer_meaning(table: str, hit: TableHit) -> Tuple[str, str]:
    if hit.symbols:
        symbol = hit.symbols.most_common(1)[0][0]
        words = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", symbol)
        return f"根据数据访问符号 `{symbol}` 推断（{words}）", "推断"
    return "未知；复用前必须检查代表 DAO/BO 文件", "未知"


def enrich_hits(hits: Dict[str, TableHit], business_index: Dict[str, Dict[str, str]]) -> None:
    for table, hit in hits.items():
        known = business_index.get(table)
        if known:
            hit.meaning = known.get("meaning", "")
            hit.group = known.get("group", "")
            hit.center = known.get("center", "")
            hit.confidence = "high" if hit.evidence.get("sql") or hit.evidence.get("bo-meta") else "medium"
        else:
            hit.meaning, hit.group = infer_meaning(table, hit)
            hit.confidence = "medium" if hit.evidence.get("sql") else "low"


def rank_hits(hits: Dict[str, TableHit], top: int) -> List[TableHit]:
    ranked = sorted(
        hits.values(),
        key=lambda h: (
            h.score,
            h.evidence.get("sql", 0),
            h.evidence.get("bo-meta", 0),
            len(h.files),
            h.table,
        ),
        reverse=True,
    )
    return ranked[:top]


def evidence_summary(hit: TableHit) -> str:
    return ", ".join(f"{k}:{v}" for k, v in hit.evidence.most_common())


def short_files(hit: TableHit, limit: int = 3) -> str:
    files = [path for path, _ in hit.files.most_common(limit)]
    return "<br>".join(files)


def repos_summary(hit: TableHit) -> str:
    return ", ".join(sorted(hit.repos))


def confidence_label(confidence: str) -> str:
    return {
        "high": "高",
        "medium": "中",
        "low": "低",
    }.get(confidence, confidence)


def markdown_report(ranked: List[TableHit], workspace: Path, scanned_repos: List[str]) -> str:
    lines = [
        "# DAO 表发现结果",
        "",
        f"- 工作区：`{workspace}`",
        f"- 仓库：`{', '.join(scanned_repos)}`",
        f"- 输出表数量：{len(ranked)}",
        "",
        "| 排名 | 表名 | 仓库 | 得分 | 置信度 | 证据 | 业务含义 | 分组 | 代表文件 |",
        "|---:|---|---|---:|---|---|---|---|---|",
    ]
    for i, hit in enumerate(ranked, 1):
        lines.append(
            "| {rank} | `{table}` | {repo} | {score} | {confidence} | {evidence} | {meaning} | {group} | {files} |".format(
                rank=i,
                table=hit.table,
                repo=escape_md(repos_summary(hit)),
                score=hit.score,
                confidence=confidence_label(hit.confidence),
                evidence=escape_md(evidence_summary(hit)),
                meaning=escape_md(hit.meaning),
                group=escape_md(hit.group or hit.center),
                files=escape_md(short_files(hit)),
            )
        )
    return "\n".join(lines) + "\n"


def json_report(ranked: List[TableHit]) -> str:
    payload = []
    for hit in ranked:
        payload.append(
            {
                "table": hit.table,
                "repos": sorted(hit.repos),
                "score": hit.score,
                "confidence": hit.confidence,
                "evidence": dict(hit.evidence),
                "meaning": hit.meaning,
                "group": hit.group,
                "center": hit.center,
                "representative_files": [p for p, _ in hit.files.most_common(8)],
                "symbols": [s for s, _ in hit.symbols.most_common(8)],
                "dao_candidates": [s for s, _ in hit.dao_candidates.most_common(8)],
            }
        )
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def resolve_business_index(workspace: Path, explicit: Optional[str]) -> Path:
    """解析数据表业务含义索引文件路径。

    优先级：
    1. CLI 显式传入的 --business-index 参数；
    2. 默认约定路径：
       `.ai-sdd/context/data/核心数据模型（data-model）/数据表业务含义索引（table-business-index）.md`
    """
    if explicit:
        return Path(explicit).expanduser().resolve()

    return workspace / ".ai-sdd/context/data/核心数据模型（data-model）/数据表业务含义索引（table-business-index）.md"


def resolve_context_target(workspace: Path, explicit: Optional[str], business_index: Path) -> Path:
    if explicit:
        path = Path(explicit).expanduser()
        return path if path.is_absolute() else workspace / path
    return business_index


def section_for_hit(hit: TableHit) -> str:
    for repo in sorted(hit.repos):
        if repo in REPO_TO_SECTION:
            return REPO_TO_SECTION[repo]
    return "其他"


def row_for_hit(hit: TableHit) -> str:
    meaning = hit.meaning
    if hit.group == "推断" and not meaning.startswith("代码扫描推断"):
        meaning = f"代码扫描推断：{meaning}"
    group = hit.group if hit.group not in {"推断", "未知"} else "DAO扫描推断"
    return f"| `{hit.table}` | {meaning} | {group} |\n"


def can_merge_hit(hit: TableHit) -> Tuple[bool, str]:
    if hit.confidence == "low":
        return False, "低置信度"
    if not hit.meaning or hit.meaning.startswith("未知"):
        return False, "未知含义"
    if hit.meaning.startswith(("根据表前缀", "根据数据访问符号")):
        return False, "仅为推断含义，无实际业务语义"
    return True, ""


def insert_rows_by_section(text: str, rows_by_section: Dict[str, List[str]]) -> str:
    lines = text.splitlines(keepends=True)
    for section, rows in rows_by_section.items():
        header = f"## {section}"
        start = next((i for i, line in enumerate(lines) if line.strip() == header), None)
        if start is None:
            continue
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        insert_at = end
        while insert_at > start and lines[insert_at - 1].strip() == "":
            insert_at -= 1
        if insert_at > start and lines[insert_at - 1].strip() == "---":
            insert_at -= 1
        lines[insert_at:insert_at] = rows
    return "".join(lines)


def create_context_file_skeleton(target: Path, scanned_repos: List[str]) -> None:
    """创建新的数据表业务含义索引文件，按扫描仓库生成各中心章节骨架。先于 merge 函数调用。"""
    today = date.today().isoformat()
    lines: List[str] = [
        "<!--",
        "【文档说明】",
        "承载内容：全系统数据表业务含义速查索引，按服务中心分组列出数据表及其业务含义。",
        "内容来源：code-table-discover 代码扫描自动生成，经核查补充。",
        "对 Agent 的意义：在 design/tasks/apply 阶段快速查找某张表的业务含义和归属服务中心。",
        "-->",
        "",
        "# 数据表业务含义索引（Table Business Index）",
        "",
        "> 本文档汇总全系统各服务中心的数据表，按归属中心分组，提供表名→业务含义的速查索引。",
        "> 表名来源：优先从 SQL 实测提取，其次按 CamelCase→SNAKE_CASE 规范推断。",
        "",
        "---",
        "",
    ]
    seen_sections: Set[str] = set()
    for repo in scanned_repos:
        section = REPO_TO_SECTION.get(repo, f"其他（{repo}）")
        if section not in seen_sections:
            lines += [
                f"## {section}",
                "",
                "| 表名 | 业务含义 | 功能分组 |",
                "|------|---------|---------|\n",
            ]
            seen_sections.add(section)
    lines.append(f"<!-- 来源：code-table-discover 代码扫描自动生成，生成日期：{today} -->")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def merge_into_table_business_index(
    target: Path,
    ranked: List[TableHit],
    scanned_repos: Optional[List[str]] = None,
) -> Dict[str, object]:
    # 如果目标文件不存在，先创建骨架文件
    if not target.exists() or not read_text(target).strip():
        create_context_file_skeleton(target, scanned_repos or [])

    text = read_text(target)
    if not text.strip():
        return {"target": str(target), "added": [], "skipped_existing": [], "skipped_unmerged": [h.table for h in ranked]}

    existing = set(load_business_index(target).keys())
    rows_by_section: Dict[str, List[str]] = {}    # 章节已存在时插入
    new_sections: Dict[str, List[str]] = {}        # 章节不存在时追加新章节
    added: List[str] = []
    skipped_existing: List[str] = []
    skipped_unmerged: List[str] = []

    for hit in ranked:
        if hit.table in existing:
            skipped_existing.append(hit.table)
            continue
        ok, reason = can_merge_hit(hit)
        if not ok:
            skipped_unmerged.append(f"{hit.table}（{reason}）")
            continue
        section = section_for_hit(hit)
        if f"## {section}" in text:
            rows_by_section.setdefault(section, []).append(row_for_hit(hit))
        else:
            # 章节不存在时收集到 new_sections，后续追加到文件末尾
            new_sections.setdefault(section, []).append(row_for_hit(hit))
        added.append(hit.table)
        existing.add(hit.table)

    merged = text
    if rows_by_section:
        merged = insert_rows_by_section(merged, rows_by_section)

    if new_sections:
        for section, rows in new_sections.items():
            section_block = (
                f"\n## {section}\n\n"
                f"| 表名 | 业务含义 | 功能分组 |\n"
                f"|------|---------|------------|\n"
                + "".join(rows)
            )
            merged = merged.rstrip() + "\n" + section_block + "\n"

    if rows_by_section or new_sections:
        today = date.today().isoformat()
        source = f"<!-- 来源：code-table-discover 高频 DAO 表扫描，导入日期：{today} -->"
        if source not in merged:
            merged = merged.rstrip() + "\n\n" + source + "\n"
        target.write_text(merged, encoding="utf-8")

    return {
        "target": str(target),
        "added": added,
        "skipped_existing": skipped_existing,
        "skipped_unmerged": skipped_unmerged,
    }


def print_merge_summary(summary: Dict[str, object]) -> None:
    print(f"合并目标：{summary['target']}", file=sys.stderr)
    print(f"新增表：{len(summary['added'])}", file=sys.stderr)
    if summary["added"]:
        print("  " + ", ".join(summary["added"]), file=sys.stderr)
    print(f"已存在跳过：{len(summary['skipped_existing'])}", file=sys.stderr)
    print(f"未合并跳过：{len(summary['skipped_unmerged'])}", file=sys.stderr)
    if summary["skipped_unmerged"]:
        print("  " + ", ".join(summary["skipped_unmerged"][:20]), file=sys.stderr)


def update_context_index(context_index_path: Path, new_file_rel: str) -> bool:
    """将新建的输出文件注册到 context-index.yaml（如果尚未存在）。

    new_file_rel 为相对于 .ai-sdd/context/ 的路径，例如：
      data/核心数据模型（data-model）/dao-table.md

    Returns True 表示成功添加，False 表示已存在或文件不存在。
    """
    if not context_index_path.exists():
        return False
    text = read_text(context_index_path)
    if new_file_rel in text:
        return False  # 已注册，跳过
    entry = (
        f"\n# 代码扫描产出（code-table-discover 自动追加）\n"
        f"\n- path: {new_file_rel}\n"
        f"  summary: \"DAO/BO/Engine 代码扫描产出：全系统数据表频率排名与代表 DAO/BO 文件索引（code-table-discover 生成）\"\n"
        f"  scope: all\n"
        f"  stage: [design, tasks, apply]\n"
        f"  load_policy: on-demand\n"
        f"  triggers:\n"
        f"    - \"需要了解全系统数据表访问频率分布、DAO/BO 扫描证据或数据层实体归属\"\n"
        f"    - \"需要查找某张表的代表 DAO/BO 文件、确认 DAO 复用候选或验证表名推断证据\"\n"
    )
    context_index_path.write_text(text.rstrip() + "\n" + entry, encoding="utf-8")
    return True


def main(argv: Sequence[str]) -> int:
    args = parse_args(argv)
    workspace = Path(args.workspace).expanduser().resolve()
    if not workspace.exists():
        print(f"工作区不存在：{workspace}", file=sys.stderr)
        return 2

    repos = args.repo or load_project_repos(workspace)
    repos = [repo.strip().rstrip("/") for repo in repos if repo.strip()]
    if not repos:
        print("未选择仓库。请传入 --repo，或在包含 project-profile.yaml 的工作区运行。", file=sys.stderr)
        return 2

    REPO_TO_SECTION.update(load_repo_to_section_from_profile(workspace))

    business_index_path = resolve_business_index(workspace, args.business_index)
    business_index = load_business_index(business_index_path)
    hits: Dict[str, TableHit] = {}
    scanned_repos: List[str] = []

    for repo in repos:
        repo_root = (workspace / repo).resolve()
        if not repo_root.exists() or not repo_root.is_dir():
            print(f"跳过不存在的仓库：{repo}", file=sys.stderr)
            continue
        scanned_repos.append(repo)
        for path in iter_files(repo_root):
            scan_file(path, repo_root, repo, hits)

    enrich_hits(hits, business_index)
    ranked = rank_hits(hits, max(args.top, 1))
    report = json_report(ranked) if args.format == "json" else markdown_report(ranked, workspace, scanned_repos)

    if args.write_context:
        context_target = resolve_context_target(workspace, args.context_output, business_index_path)
        summary = merge_into_table_business_index(context_target, ranked, scanned_repos)
        print_merge_summary(summary)

    if args.output:
        output = Path(args.output)
        if not output.is_absolute():
            output = workspace / output
        output_is_new = not output.exists()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(report, encoding="utf-8")
        # 当新建输出文件且提供了 --context-index 时，自动将该文件注册到 context-index.yaml
        if output_is_new and args.context_index:
            ci_path = Path(args.context_index).expanduser()
            if not ci_path.is_absolute():
                ci_path = workspace / ci_path
            context_dir = workspace / ".ai-sdd" / "context"
            try:
                rel_str = str(output.relative_to(context_dir)).replace("\\", "/")
            except ValueError:
                rel_str = str(output.relative_to(workspace)).replace("\\", "/")
            added_to_ci = update_context_index(ci_path, rel_str)
            if added_to_ci:
                print(f"context-index.yaml：已追加条目 {rel_str}", file=sys.stderr)
            else:
                print(f"context-index.yaml：条目已存在，无需更新。", file=sys.stderr)
    else:
        print(report, end="")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
