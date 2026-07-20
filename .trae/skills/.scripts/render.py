#!/usr/bin/env python3
"""
render.py — V2.1 统一渲染器。

从 project-profile.yaml 读取配置，将模板渲染到目标工作区。

V2.1 主要变更（与 V2 相比）：
- schema_version 参考校验（未知版本 WARN 不阻断；∈ SUPPORTED_SCHEMA_VERSIONS，当前 = {"2.1"}）
- architecture.backend_centers 合并入 repositories[].{center_type, role}
- scopes 默认由 repositories[].type 自动派生（仍可在 profile 中显式覆盖）
- tools.api_registry_mcp 由 endpoint 非空推导启用，去掉 available 字段
- tools.context_search_mcp.available 控制是否渲染 aispec context 搜索 MCP，缺省 true
- tools.context_search_mcp.mode 控制 aispec MCP 接入方式（stdio|http，缺省 stdio；V2.1-006）
- tools.mcp_clients.vscode 别名废弃，统一使用 copilot（旧 profile 兼容自动映射）
- paths 走 DEFAULT_PATHS 默认值，profile 显式声明优先

用法：
    python render.py [--check] [--config|--context|--ai-sdd-tree|--all]
                     [--output-dir=DIR] [--templates-dir=DIR]

模式（默认 --config）：
    --config        渲染配置类（AGENTS/CLAUDE/openspec config + MCP）
    --context       渲染 .ai-sdd/context/ 骨架（含 context-index.yaml）
    --ai-sdd-tree   把 templates/ai-sdd-tree/ 复制到 .ai-sdd/（缺失文件/子目录递归补齐，已有不覆盖）
    --all           等于 --config + --context + --ai-sdd-tree

选项：
    --check            比较渲染结果与现有文件，仅输出差异（不写入）
    --output-dir=DIR   渲染目标根目录（默认：含 project-profile.yaml 的最近父目录）
    --templates-dir=DIR  模板根目录。
                       默认值：<脚本所在>/../templates/（asiainfo-sdd 仓库内位置）。
                       推荐由 aispec CLI 显式传入，从 npm 包目录定位。

注意：
    模板与 schema 不会被复制到工作区。不再支持 .ai-sdd/templates/ 或
    .ai-sdd-templates/ 作为 fallback 路径；如检测到这些目录请删除。
"""

import argparse
import json
import re
import shutil
import sys
import difflib
from pathlib import Path

try:
    import yaml
except ImportError:
    print("ERROR: 需要 PyYAML。请运行: pip install pyyaml", file=sys.stderr)
    sys.exit(1)


# ===========================================================================
# Schema 版本 & 默认值
# ===========================================================================

SUPPORTED_SCHEMA_VERSIONS = {"2.1"}
"""project-profile.yaml 中 schema_version 必须等于其中之一；否则 render 拒绝执行。"""

DEFAULT_PATHS = {
    "ddl_directory":         ".ai-sdd/artifacts/changes/{change-name}/sql/",
    "db_config_location":    ".ai-sdd/artifacts/changes/{change-name}/db/",
    "e2e_directory":         ".ai-sdd/artifacts/changes/{change-name}/e2e/",
    "test_source_directory": ".ai-sdd/artifacts/changes/{change-name}/test-sources/{repo}/",
    "test_cases_directory":  ".ai-sdd/artifacts/changes/{change-name}/test-cases/{repo}/",
    "test_data_directory":   ".ai-sdd/artifacts/changes/{change-name}/test-data/{repo}/",
    "test_runner_directory": ".ai-sdd/artifacts/changes/{change-name}/runners/{repo}/",
    "test_report_directory": ".ai-sdd/artifacts/changes/{change-name}/reports/{repo}/",
}

DEFAULT_SCOPE_LABEL = {
    "backend":     "后端 Java/DB",
    "frontend-h5": "H5 前端",
    "frontend-pc": "PC 前端",
    "components":  "共享组件库",
}

DEFAULT_SCOPE_DESCRIPTION = {
    "backend":     "后端逻辑（Java/DB）",
    "frontend-h5": "H5 前端（移动端）",
    "frontend-pc": "PC 端前端",
    "components":  "可被多仓库直接引用的共享组件（UI/工具/业务组件）",
}

def aispec_mcp_stdio() -> dict:
    """stdio 模式不写入 --workspace，由 aispec 从进程 CWD 向上发现 .ai-sdd/context。

    MCP 客户端通常以项目根为 cwd 拉起子进程；省略绝对路径可避免 Git 共享实例仓后
    路径失效。显式 --workspace 仍可在命令行手动指定。
    """
    return {
        "type": "stdio",
        "command": "aispec",
        "args": ["mcp", "start"],
    }


# aispec HTTP 默认值与 cli/lib/mcp/http-server.js 保持一致
AISPEC_HTTP_DEFAULT_HOST = "127.0.0.1"
AISPEC_HTTP_DEFAULT_PORT = 7789
AISPEC_HTTP_DEFAULT_PATH = "/mcp"


def check_schema_version(profile: dict, profile_path: Path) -> None:
    """schema_version 仅作参考，不再阻断渲染。
    normalize_profile 已覆盖已知结构差异；AI（ai-sdd-update Phase 3）
    负责发现字段级变化并引导迁移。
    未知版本只打印 WARN，继续渲染，结果由用户/AI 判断。
    """
    sv = str(profile.get("schema_version", "")).strip()
    if sv not in SUPPORTED_SCHEMA_VERSIONS:
        supported = " / ".join(sorted(SUPPORTED_SCHEMA_VERSIONS))
        print(
            f"[WARN] {profile_path.name} 的 schema_version={sv!r} 不在已知版本列表 ({supported})，"
            f"继续渲染但结果可能不完全准确。"
            f"建议运行 ai-sdd-update 让 AI 检查字段差异。",
            file=sys.stderr,
        )


# ===========================================================================
# Profile 归一化（centers 合并入 repositories、scopes 派生、paths 默认值）
# ===========================================================================

def derive_scopes(repos: list, existing: list) -> list:
    """V2.1：scopes 默认由 repositories[].type 派生；profile 显式声明则原样返回。
    fullstack 仓库同时归入 backend scope，且若有 frontend_type 还归入对应 frontend scope。
    components 仓库归入独立 components scope。
    """
    if existing:
        return existing
    by_kind: dict = {}
    for r in repos:
        rtype = r.get("type", "")
        if rtype == "backend":
            by_kind.setdefault("backend", []).append(r["name"])
        elif rtype == "frontend-h5":
            by_kind.setdefault("frontend-h5", []).append(r["name"])
        elif rtype == "frontend-pc":
            by_kind.setdefault("frontend-pc", []).append(r["name"])
        elif rtype == "components":
            by_kind.setdefault("components", []).append(r["name"])
        elif rtype == "fullstack":
            by_kind.setdefault("backend", []).append(r["name"])
            ft = r.get("frontend_type")
            if ft in ("h5", "pc"):
                by_kind.setdefault(f"frontend-{ft}", []).append(r["name"])
    out = []
    for name in ("backend", "frontend-h5", "frontend-pc", "components"):
        if name not in by_kind:
            continue
        kind = name if name in ("backend", "components") else "frontend"
        out.append({
            "name":         name,
            "scope_label":  DEFAULT_SCOPE_LABEL[name],
            "kind":         kind,
            "description":  DEFAULT_SCOPE_DESCRIPTION[name],
            "repositories": by_kind[name],
        })
    return out


def derive_centers(repos: list, legacy_centers: list) -> list:
    """V2.1：center 信息以 repository.center_type/role 为准；缺失则回退到 legacy 顶层 backend_centers。

    返回结构：[{name, center_type, role}]，含 type=backend 和 type=fullstack 的仓库。
    fullstack 仓库使用 center_types[] 列表，每项派生一条记录。
    """
    by_name = {r["name"]: r for r in repos if r.get("type") == "backend"}
    out = []
    legacy_by_name = {c["name"]: c for c in (legacy_centers or [])}
    for name, r in by_name.items():
        ct = r.get("center_type") or legacy_by_name.get(name, {}).get("center_type", "")
        role = r.get("role") or legacy_by_name.get(name, {}).get("role", "")
        if ct:
            out.append({"name": name, "center_type": ct, "role": role})
    # fullstack 仓库：从 center_types[] 列表逐条展开
    for r in repos:
        if r.get("type") == "fullstack":
            for ct_item in r.get("center_types", []):
                if ct_item.get("type"):
                    out.append({
                        "name":        r["name"],
                        "center_type": ct_item["type"],
                        "role":        ct_item.get("role", ""),
                    })
    # legacy 中可能含 repositories 里没有的"虚拟" center（少见）
    for name, c in legacy_by_name.items():
        if name not in by_name:
            out.append({"name": name, "center_type": c.get("center_type", ""), "role": c.get("role", "")})
    return out


def apply_paths_defaults(profile: dict) -> dict:
    """合并 profile.paths 与 DEFAULT_PATHS（profile 优先）。返回合并后的 paths。"""
    user = profile.get("paths") or {}
    merged = {**DEFAULT_PATHS, **{k: v for k, v in user.items() if v}}
    return merged


def normalize_profile(profile: dict) -> dict:
    """对 profile 做归一化（不修改原 dict）：
       - centers 合并入 repositories（V2.1 兼容老 profile）
       - scopes 自动派生（若 profile 未显式提供）
       - paths 用默认值补齐
       - mcp_clients.vscode 自动映射为 copilot（V2.1 起 vscode 别名已废弃，给出警告）
    """
    p = dict(profile)  # 浅拷贝
    repos = list(p.get("repositories", []))
    arch  = dict(p.get("architecture", {}))
    tools = dict(p.get("tools", {}))

    # mcp_clients vscode → copilot 兼容
    mcp_clients = dict(tools.get("mcp_clients", {}))
    if "vscode" in mcp_clients:
        print("[WARN] tools.mcp_clients.vscode 已废弃；请改用 `copilot`（V2.1）。当前已自动映射。", file=sys.stderr)
        if "copilot" not in mcp_clients:
            mcp_clients["copilot"] = mcp_clients["vscode"]
        mcp_clients.pop("vscode", None)
        tools["mcp_clients"] = mcp_clients

    # api_registry_mcp endpoint 推导（去掉 available 字段依赖）
    api = dict(tools.get("api_registry_mcp", {}))
    if "available" in api:
        # 兼容旧 profile：available=false 时清空 endpoint
        if not api.get("available", False):
            api["endpoint"] = ""
        api.pop("available", None)
        tools["api_registry_mcp"] = api

    # context_search_mcp 默认开启；显式 available=false 时不渲染 aispec MCP server。
    # mode 默认 stdio；未声明时也按 stdio 处理（V2.1-006）。
    context_search = dict(tools.get("context_search_mcp", {}) or {})
    if "available" not in context_search:
        context_search["available"] = True
    if "mode" not in context_search or not str(context_search.get("mode") or "").strip():
        context_search["mode"] = "stdio"
    tools["context_search_mcp"] = context_search

    # gitnexus.mode 默认 stdio；未声明时也按 stdio 处理（V2.1-005）
    gn = dict(tools.get("gitnexus") or {})
    if "mode" not in gn or not str(gn.get("mode") or "").strip():
        gn["mode"] = "stdio"
    tools["gitnexus"] = gn

    p["tools"] = tools

    # centers 合并：legacy `architecture.backend_centers` 的 center_type/role
    # 回写到对应 backend repository（V2.1 之前的旧 profile 兼容）。
    legacy_centers = arch.get("backend_centers")
    if isinstance(legacy_centers, list) and legacy_centers:
        legacy_by_name = {c["name"]: c for c in legacy_centers if "name" in c}
        new_repos = []
        for r in repos:
            r2 = dict(r)
            if r2.get("type") == "backend" and r2.get("name") in legacy_by_name:
                lc = legacy_by_name[r2["name"]]
                if not r2.get("center_type") and lc.get("center_type"):
                    r2["center_type"] = lc["center_type"]
                if not r2.get("role") and lc.get("role"):
                    r2["role"] = lc["role"]
            new_repos.append(r2)
        repos = new_repos
        p["repositories"] = repos

    centers = derive_centers(repos, legacy_centers if isinstance(legacy_centers, list) else [])
    arch["backend_centers"] = centers  # 内部使用，渲染时透明
    p["architecture"] = arch

    # scopes 派生
    p["scopes"] = derive_scopes(repos, p.get("scopes") or [])

    # paths 默认值
    p["paths"] = apply_paths_defaults(p)

    return p


# ===========================================================================
# 描述与显示辅助
# ===========================================================================

def _lang_display(repo: dict) -> str:
    lang = repo.get("language", "java")
    return lang[0].upper() + lang[1:] if lang else ""


def _backend_connector(display: str) -> str:
    last = display[-1] if display else ""
    return " 后端" if last and ord(last) < 0x3000 else "后端"


_UNMAPPED_FRAMEWORKS_WARNED: set[str] = set()


def _framework_short(framework: str) -> str:
    """从 repositories[].framework 推导 AGENTS/CLAUDE 表格用的短标签。

    V2.1-008 起优先匹配枚举值：
      后端 CSF/AppFrame | CSF/SpringBoot | HTTP/AppFrame | HTTP/SpringBoot | Task
      前端 Vue | React | JSP+jQuery | Tapestry+jQuery | WADE
    旧长名（如 "CSF（统一服务框架）"、"Vue 2.x + TouchUI"）走兼容分支归一化。
    未命中走 fallback（去括号 -> 截 30 字符）并输出 [UNMAPPED] 警告。
    """
    fw = (framework or "").strip()
    if not fw:
        return ""

    # 枚举值直接返回（V2.1-008）
    ENUM = {
        "CSF/AppFrame", "CSF/SpringBoot", "HTTP/AppFrame", "HTTP/SpringBoot", "Task",
        "Vue", "React", "JSP+jQuery", "Tapestry+jQuery", "WADE",
    }
    if fw in ENUM:
        return fw

    # 兼容旧长名 / 旧枚举（迁移期）
    if fw == "CSF" or "CSF" in fw and "AppFrame" in fw:
        return "CSF/AppFrame"
    if "SpringBoot" in fw or "Spring Boot" in fw:
        return "CSF/SpringBoot" if "CSF" in fw else "HTTP/SpringBoot"
    if "HTTP" in fw and "AppFrame" in fw:
        return "HTTP/AppFrame"
    if "Task" in fw or "task" in fw:
        return "Task"
    if "Tapestry" in fw:
        return "Tapestry+jQuery"
    if "WADE" in fw or "Wade" in fw:
        return "WADE"
    if "Vue" in fw:
        return "Vue"
    if "JSP" in fw or "jQuery" in fw or "AMD" in fw:
        return "JSP+jQuery"
    if "React" in fw:
        return "React"
    if "AppFrame" in fw:
        return "CSF/AppFrame"
    if "Element" in fw:
        return "Vue"

    fallback = fw.split("（")[0].split("(")[0].strip()
    fallback = fallback[:30] + "…" if len(fallback) > 30 else fallback
    if fw not in _UNMAPPED_FRAMEWORKS_WARNED:
        print(
            f"[UNMAPPED] framework 未命中已知枚举：{fw!r} -> fallback={fallback!r}。"
            f" 如需正式短标签，请在 render.py _framework_short 中追加规则。",
            file=sys.stderr,
        )
        _UNMAPPED_FRAMEWORKS_WARNED.add(fw)
    return fallback


def _frontend_language(framework: str) -> str:
    """从 frontend_framework 推导前端语言（fullstack 仓库用）。

    V2.1-008：fullstack 仓库不单独配前端 language，由前端框架推导。
    JSP+jQuery / Tapestry+jQuery -> Java（服务端渲染）；Vue / React / WADE -> JavaScript。
    """
    fw = (framework or "").upper()
    if "JSP" in fw or "TAPESTRY" in fw:
        return "Java"
    return "JavaScript"


def _frontend_framework_short(repo: dict) -> str:
    """fullstack 仓库前端框架短标签（V2.1-007）。"""
    return _framework_short(repo.get("frontend_framework", ""))


def _repo_framework(repo: dict) -> str:
    return _framework_short(repo.get("framework", ""))


def needs_lang_prefix_agents(framework: str) -> bool:
    """后端 framework（含 CSF/HTTP/Task）在 AGENTS 表格中加 Java/ 前缀。"""
    fw = (framework or "").upper()
    return any(k in fw for k in ("CSF", "HTTP", "TASK"))


def repo_desc_agents(repo: dict) -> str:
    rtype = repo.get("type", "")
    display = repo.get("display_name", repo["name"])
    fw = _repo_framework(repo)
    lang = _lang_display(repo)
    if rtype == "backend":
        fw_str = f"{lang}/{fw}" if needs_lang_prefix_agents(fw) else fw
        suffix = _backend_connector(display)
        return f"{display}{suffix}（{fw_str}）"
    if rtype == "fullstack":
        backend_fw_str = f"{lang}/{fw}" if needs_lang_prefix_agents(fw) else fw
        ff = _frontend_framework_short(repo)
        ft = repo.get("frontend_type", "")
        if ff and ft:
            fl = _frontend_language(ff)
            frontend_str = f" + {fl}/{ff}"
        else:
            frontend_str = ""
        ct_list = repo.get("center_types", [])
        layers = []
        if ft:
            layers.append(f"frontend-{ft}")
        layers.extend(ct.get("type", "") for ct in ct_list if ct.get("type"))
        layers_str = "+".join(layers)
        return f"{display}（fullstack {layers_str}，{backend_fw_str}{frontend_str}）"
    if rtype == "components":
        role = repo.get("role", "")
        role_str = f"，{role}" if role else ""
        return f"{display}（共享组件，{fw}{role_str}）"
    return f"{display}（{fw}）"


def repo_desc_claude(repo: dict) -> str:
    rtype = repo.get("type", "")
    display = repo.get("display_name", repo["name"])
    fw = _repo_framework(repo)
    lang = _lang_display(repo)
    if rtype == "backend":
        detail = repo.get("role", display)
        return f"后端（{lang}/{fw}，{detail}）"
    if rtype == "fullstack":
        ff = _frontend_framework_short(repo)
        ft = repo.get("frontend_type", "")
        if ff and ft:
            fl = _frontend_language(ff)
            frontend_str = f" + {fl}/{ff}"
        else:
            frontend_str = ""
        ct_list = repo.get("center_types", [])
        layers = []
        if ft:
            layers.append(f"frontend-{ft}")
        layers.extend(ct.get("type", "") for ct in ct_list if ct.get("type"))
        layers_str = "+".join(layers)
        return f"全栈（{lang}/{fw}{frontend_str}，{layers_str}）"
    if rtype == "components":
        detail = repo.get("role", display)
        return f"共享组件（{lang}/{fw}，{detail}）"
    return f"{display}（{fw}）"


def gitnexus_label(repo: dict) -> str:
    rtype = repo.get("type", "")
    display = repo.get("display_name", repo["name"])
    if rtype == "backend":
        suffix = _backend_connector(display)
        return f"{display}{suffix}"
    if rtype == "fullstack":
        return f"{display}（全栈）"
    if rtype == "components":
        return f"{display}（共享组件）"
    return display


def repo_nickname(repo_name: str) -> str:
    return repo_name.split("-")[-1]


def build_repos_table_agents(repos: list) -> str:
    return "".join(
        f"| `{r['path']}/` | {repo_desc_agents(r)} | `{r.get('gitnexus_index', r['name'])}` |\n"
        for r in repos
    )


def build_repos_table_gitnexus_rules(repos: list) -> str:
    """GitNexus 规则表格：列顺序 仓库 | repo | 说明。"""
    return "".join(
        f"| `{r['path']}/` | `{r.get('gitnexus_index', r['name'])}` | {repo_desc_agents(r)} |\n"
        for r in repos
    )


def build_repos_table_claude(repos: list) -> str:
    return "".join(
        f"| `{r['path']}/` | {repo_desc_claude(r)} |\n" for r in repos
    )


def build_gitnexus_mapping(repos: list) -> str:
    return "".join(
        f'- {gitnexus_label(r)} -> `repo: "{r.get("gitnexus_index", r["name"])}"`\n'
        for r in repos
    )


def build_path_examples(repos: list) -> str:
    """生成 2-3 个带仓库前缀的路径示例，优先包含一个前端源码路径。"""
    examples = []
    if repos:
        examples.append(f"`{repos[0]['path']}/...`")
    # 优先找纯前端仓库的 src 路径；其次 fullstack 仓库的 frontend_source_root
    frontend_example = None
    for r in repos:
        if r.get("type") in ("frontend-h5", "frontend-pc"):
            frontend_example = f"`{r['path']}/src/...`"
            break
    if not frontend_example:
        for r in repos:
            if r.get("type") == "fullstack" and r.get("frontend_type"):
                fsr = r.get("frontend_source_root", "")
                if fsr:
                    root = fsr.rstrip("/")
                    frontend_example = f"`{root}/...`"
                else:
                    frontend_example = f"`{r['path']}/...`"
                break
    if frontend_example and frontend_example not in examples:
        examples.append(frontend_example)
    if len(repos) > 1:
        tail = f"`{repos[-1]['path']}/...`"
        if tail not in examples:
            examples.append(tail)
    return "、".join(examples)


def build_scope_frontend_lines(scopes: list, repos_by_name: dict) -> str:
    lines = []
    for scope in scopes:
        if scope.get("kind") == "frontend":
            scope_name = scope["name"]
            repos = scope.get("repositories", [])
            label = scope.get("scope_label", scope_name)
            if repos:
                lines.append(f"  - {label}（{repos[0]}）→ {scope_name}\n")
    return "".join(lines)


def build_backend_repos_list(scopes: list) -> str:
    for scope in scopes:
        if scope.get("kind") == "backend":
            return "、".join(scope.get("repositories", []))
    return ""


def build_frontend_specs(repos: list, scopes: list) -> str:
    """返回前端仓库名列表（按 scope.repositories 顺序），供模板列出
    "设计/任务时需参考的前端仓库"。

    语义对齐：R-C1 修正后，FRONTEND_SPECS 仅承载"仓库清单"，具体 UI 规范与代码模式
    须由 Agent 在设计/任务阶段进入对应仓库的 README / docs / 现有 UI 代码读取，
    不得在 openspec config 中静态列举组件库 / 目录 / 规范。返回仓库全名（而非
    nickname），便于 Agent 直接据此路径定位仓库；frontmatter 中可同时显示
    display_name，便于人类阅读。

    无前端仓库（含 fullstack 仓库未声明 frontend_type）时返回空字符串，
    模板侧可用 {#IF {{FRONTEND_SPECS}}#} ... {#ENDIF#} 整段隐藏相关条目。
    """
    repos_by_name = {r["name"]: r for r in repos}
    ordered = []
    for scope in scopes:
        if scope.get("kind") == "frontend":
            for rname in scope.get("repositories", []):
                if rname in repos_by_name:
                    ordered.append(repos_by_name[rname])
    return "、".join(
        f"{r['name']}（{r.get('display_name', r['name'])}）" for r in ordered
    )


def build_backend_tasks_phase_template(repos: list) -> str:
    """V2.1：从 repositories[].center_type（backend）和 center_types[]（fullstack）派生 BSV/PSV 列表。"""
    bsv = []
    psv = []
    for r in repos:
        if r.get("type") == "backend":
            ct = r.get("center_type", "")
            if ct == "BSV":
                bsv.append(r["name"])
            elif ct == "PSV":
                psv.append(r["name"])
        elif r.get("type") == "fullstack":
            for ct_item in r.get("center_types", []):
                ct = ct_item.get("type", "")
                if ct == "BSV":
                    bsv.append(r["name"])
                elif ct == "PSV":
                    psv.append(r["name"])
    bsv_str = " / ".join(bsv) if bsv else "（无）"
    psv_str = " / ".join(psv) if psv else "（无）"
    bsv_phases = (
        "Phase 1 DDL/DML → Phase 2 BO/IValues → Phase 3 DAO → Phase 4 BSV-ServiceImpl"
        " → Phase 4-Task ET（仅异步）→ Phase 5 BSV-CSF/adapter"
    )
    psv_phases = "Phase 6 PSV-ServiceImpl → Phase 7 PSV-CSF/adapter"
    return (
        f"后端任务按分层模板拆分：BSV（{bsv_str}）为 {bsv_phases}；"
        f"PSV（{psv_str}）为 {psv_phases}。"
    )


# ===========================================================================
# MCP server 块渲染
# ===========================================================================

def _render_mcp_block(servers: dict, indent: str = "    ") -> str:
    """把 servers dict 序列化为 mcpServers 内的 JSON 片段。

    字段值类型支持：
      - list → `json.dumps(..., ensure_ascii=False)`
      - bool → lowercase `true` / `false`
      - dict → `json.dumps(..., ensure_ascii=False)`（如 headers={Authorization: Bearer ...}）
      - 其他（int/str） → 直接写出（str 不加引号，交给 json.dumps 统一处理）
    """
    lines = []
    items = list(servers.items())
    for i, (name, cfg) in enumerate(items):
        is_last = i == len(items) - 1
        lines.append(f'{indent}"{name}": {{\n')
        cfg_items = list(cfg.items())
        for j, (k, v) in enumerate(cfg_items):
            is_last_field = j == len(cfg_items) - 1
            comma = "" if is_last_field else ","
            if isinstance(v, (list, dict)):
                lines.append(f'{indent}  "{k}": {json.dumps(v, ensure_ascii=False)}{comma}\n')
            elif isinstance(v, bool):
                lines.append(f'{indent}  "{k}": {str(v).lower()}{comma}\n')
            else:
                lines.append(f'{indent}  "{k}": {json.dumps(v, ensure_ascii=False)}{comma}\n')
        lines.append(f"{indent}}}{'' if is_last else ','}\n")
    return "".join(lines)


def _coerce_mcp_port(value, default: int, *, source: str) -> int:
    """把 profile 中的 port 归一化为整数。

    - None / 空串 / 0 → 回退 default（保持原 `int(x or default)` 语义）
    - 合法整数或纯数字字符串 → 该整数
    - 其它非法值（如 "abc"）→ WARN 并回退 default，避免整个渲染因单字段抛异常中断
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        return default
    try:
        n = int(value)
    except (TypeError, ValueError):
        print(
            f"[WARN] tools.{source}.port={value!r} 不是合法整数，已回退为 {default}。",
            file=sys.stderr,
        )
        return default
    return n or default


def _api_endpoint(tools: dict) -> str:
    """V2.1：endpoint 非空即视为启用 api-registry。"""
    return (tools.get("api_registry_mcp", {}).get("endpoint") or "").strip()


def _context_search_mcp_available(tools: dict) -> bool:
    """context_search_mcp 缺省启用；仅显式 available=false 时关闭。"""
    cfg = tools.get("context_search_mcp")
    if not isinstance(cfg, dict):
        return True
    return cfg.get("available", True) is not False


def _context_search_mcp_mode(tools: dict) -> str:
    """读取 tools.context_search_mcp.mode；缺省 stdio。未知值告警并 fallback 到 stdio。"""
    cfg = tools.get("context_search_mcp")
    if not isinstance(cfg, dict):
        return "stdio"
    mode = str(cfg.get("mode", "stdio")).strip().lower()
    if mode not in ("stdio", "http"):
        print(
            f"[WARN] tools.context_search_mcp.mode={mode!r} 未知，已回退为 stdio。"
            f" 合法值：stdio | http",
            file=sys.stderr,
        )
        return "stdio"
    return mode


def _context_search_http_url(tools: dict) -> str:
    """解析 aispec http 模式 endpoint：url 优先，否则按 host+port+path 拼装。"""
    cfg = tools.get("context_search_mcp") or {}
    explicit = str(cfg.get("url") or "").strip()
    if explicit:
        return explicit.rstrip("/")
    host = str(cfg.get("host") or AISPEC_HTTP_DEFAULT_HOST).strip() or AISPEC_HTTP_DEFAULT_HOST
    port = _coerce_mcp_port(cfg.get("port"), AISPEC_HTTP_DEFAULT_PORT, source="context_search_mcp")
    path = str(cfg.get("path") or AISPEC_HTTP_DEFAULT_PATH).strip() or AISPEC_HTTP_DEFAULT_PATH
    if not path.startswith("/"):
        path = "/" + path
    return f"http://{host}:{port}{path.rstrip('/')}"


def _context_search_http_headers(tools: dict) -> dict | None:
    """http 模式下若配 auth_token，返回 {Authorization: Bearer <token>}；否则 None。"""
    token = str((tools.get("context_search_mcp") or {}).get("auth_token") or "").strip()
    if not token:
        return None
    return {"Authorization": f"Bearer {token}"}


def aispec_mcp_block(tools: dict, *, client: str) -> dict:
    """按 mode 返回 aispec MCP server 块；按 client 形态裁剪字段。

    client 取值：vscode | opencode | cursor | qoder | trae
      - vscode  : 保留 type+command/args 或 type+url(+headers)
      - opencode: stdio→type=local；http→type=remote
      - cursor  : stdio 无 type；http 仅 url(+headers)
      - qoder   : stdio 保留 type:stdio（历史行为）；http 带 type:http
      - trae    : 永不写 type
    """
    if not _context_search_mcp_available(tools):
        return {}
    mode = _context_search_mcp_mode(tools)
    if mode == "stdio":
        base = aispec_mcp_stdio()
        if client == "cursor":
            return {"command": base["command"], "args": base["args"]}
        if client == "qoder":
            return base  # qoder/claude 历史行为保留 type:stdio
        if client == "trae":
            return {"command": base["command"], "args": base["args"]}
        if client == "opencode":
            return {
                "type": "local",
                "command": [base["command"], *base["args"]],
                "enabled": True,
            }
        # vscode
        return base
    # http
    headers = _context_search_http_headers(tools)
    url = _context_search_http_url(tools)
    if client == "vscode":
        cfg = {"type": "http", "url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "opencode":
        cfg = {"type": "remote", "url": url, "enabled": True}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "cursor":
        cfg = {"url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "qoder":
        cfg = {"type": "http", "url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "trae":
        cfg = {"url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    return {"type": "http", "url": url}


def _gitnexus_mcp_mode(tools: dict) -> str:
    """读取 tools.gitnexus.mode；缺省 stdio。未知值告警并 fallback 到 stdio。"""
    gn = tools.get("gitnexus")
    if not isinstance(gn, dict):
        return "stdio"
    mode = str(gn.get("mode", "stdio")).strip().lower()
    if mode not in ("stdio", "http"):
        print(
            f"[WARN] tools.gitnexus.mode={mode!r} 未知，已回退为 stdio。"
            f" 合法值：stdio | http",
            file=sys.stderr,
        )
        return "stdio"
    return mode


def _gitnexus_http_url(tools: dict) -> str:
    """解析 http 模式 endpoint：url 优先，否则按 host+port+path 拼装。"""
    gn = tools.get("gitnexus") or {}
    explicit = str(gn.get("url") or "").strip()
    if explicit:
        return explicit.rstrip("/")
    host = str(gn.get("host") or "127.0.0.1").strip() or "127.0.0.1"
    port = _coerce_mcp_port(gn.get("port"), 3000, source="gitnexus")
    path = str(gn.get("path") or "/mcp").strip() or "/mcp"
    if not path.startswith("/"):
        path = "/" + path
    return f"http://{host}:{port}{path.rstrip('/')}"


def _gitnexus_http_headers(tools: dict) -> dict | None:
    """http 模式下若配 auth_token，返回 {Authorization: Bearer <token>}；否则 None。"""
    token = str((tools.get("gitnexus") or {}).get("auth_token") or "").strip()
    if not token:
        return None
    return {"Authorization": f"Bearer {token}"}


def gitnexus_mcp_stdio() -> dict:
    return {"type": "stdio", "command": "gitnexus", "args": ["mcp"]}


def gitnexus_mcp_http(tools: dict) -> dict:
    """http 模式 server 块。保留所有 client 通用字段（url/headers/type）。"""
    cfg = {"type": "http", "url": _gitnexus_http_url(tools)}
    headers = _gitnexus_http_headers(tools)
    if headers:
        cfg["headers"] = headers
    return cfg


def gitnexus_mcp_block(tools: dict, *, client: str) -> dict:
    """按 mode 返回 gitnexus MCP server 块；按 client 形态裁剪字段。

    client 取值：vscode | opencode | cursor | qoder | trae
      - vscode  : 保留 type+url(+headers)
      - opencode: type=http；去掉 type=http 之外不需要；保留 url+enabled
      - cursor  : 仅 url（无 type 字段）
      - qoder   : type=http+url（也支持 sse，按 type 透传）
      - trae    : 仅 url（无 type 字段）+ 可选 headers
    """
    gn = tools.get("gitnexus") or {}
    if not gn.get("available", False):
        return {}
    mode = _gitnexus_mcp_mode(tools)
    if mode == "stdio":
        base = gitnexus_mcp_stdio()
        if client == "cursor":
            return {"command": base["command"], "args": base["args"]}
        if client == "qoder":
            return {"command": base["command"], "args": base["args"]}
        if client == "trae":
            # Trae 不支持 type 字段
            return {"command": base["command"], "args": base["args"]}
        if client == "opencode":
            return {"type": "local", "command": base["command"].split() + [a for a in base["args"]],
                    "enabled": True}
        # vscode
        return base
    # http
    headers = _gitnexus_http_headers(tools)
    url = _gitnexus_http_url(tools)
    if client == "vscode":
        cfg = {"type": "http", "url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "opencode":
        cfg = {"type": "remote", "url": url, "enabled": True}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "cursor":
        cfg = {"url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "qoder":
        cfg = {"type": "http", "url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    if client == "trae":
        # Trae 不支持 type 字段；保留 url + headers
        cfg = {"url": url}
        if headers:
            cfg["headers"] = headers
        return cfg
    return {"type": "http", "url": url}


def build_vscode_mcp_servers(tools: dict) -> str:
    servers = {}
    aispec = aispec_mcp_block(tools, client="vscode")
    if aispec:
        servers["aispec"] = aispec
    gn = gitnexus_mcp_block(tools, client="vscode")
    if gn:
        servers["gitnexus"] = gn
    ep = _api_endpoint(tools)
    if ep:
        servers["api-registry"] = {"type": "http", "url": ep}
    return _render_mcp_block(servers)


def build_opencode_mcp_servers(tools: dict) -> str:
    servers = {}
    aispec = aispec_mcp_block(tools, client="opencode")
    if aispec:
        servers["aispec"] = aispec
    gn = gitnexus_mcp_block(tools, client="opencode")
    if gn:
        servers["gitnexus"] = gn
    ep = _api_endpoint(tools)
    if ep:
        servers["api-registry"] = {"type": "remote", "url": ep, "enabled": True}
    return _render_mcp_block(servers)


def build_cursor_mcp_servers(tools: dict) -> str:
    servers = {}
    aispec = aispec_mcp_block(tools, client="cursor")
    if aispec:
        servers["aispec"] = aispec
    gn = gitnexus_mcp_block(tools, client="cursor")
    if gn:
        servers["gitnexus"] = gn
    ep = _api_endpoint(tools)
    if ep:
        servers["api-registry"] = {"url": ep}
    return _render_mcp_block(servers)


def build_qoder_mcp_servers(tools: dict) -> str:
    # .mcp.json 同时供 Qoder 与 Claude Code 使用。
    servers = {}
    aispec = aispec_mcp_block(tools, client="qoder")
    if aispec:
        servers["aispec"] = aispec
    gn = gitnexus_mcp_block(tools, client="qoder")
    if gn:
        servers["gitnexus"] = gn
    ep = _api_endpoint(tools)
    if ep:
        servers["api-registry"] = {"type": "sse", "url": ep}
    return _render_mcp_block(servers)


def build_trae_mcp_servers(tools: dict) -> str:
    # Trae 的 .trae/mcp.json 不支持 `type` 字段：
    #   - stdio: { command, args, env }
    #   - http:  { url, headers }
    servers = {}
    aispec = aispec_mcp_block(tools, client="trae")
    if aispec:
        servers["aispec"] = aispec
    gn = gitnexus_mcp_block(tools, client="trae")
    if gn:
        servers["gitnexus"] = gn
    ep = _api_endpoint(tools)
    if ep:
        # 不写 "type"，仅保留 url；headers 由用户按需补充
        servers["api-registry"] = {"url": ep}
    return _render_mcp_block(servers)


# ===========================================================================
# 变量表
# ===========================================================================

def build_variables(profile: dict, output_dir: Path | None = None) -> dict:
    """build_variables 假定 profile 已经过 normalize_profile 归一化。"""
    repos = profile.get("repositories", [])
    scopes = profile.get("scopes", [])
    tools = profile.get("tools", {})
    project = profile.get("project", {})

    return {
        "PROJECT_DISPLAY_NAME": project.get("display_name", ""),
        "PROJECT_DESCRIPTION": project.get("description", ""),
        "PROJECT_NAME": project.get("name", ""),
        "REPOS_TABLE_AGENTS": build_repos_table_agents(repos),
        "REPOS_TABLE_CLAUDE": build_repos_table_claude(repos),
        "REPOS_TABLE_GITNEXUS_RULES": build_repos_table_gitnexus_rules(repos),
        "GITNEXUS_MAPPING": build_gitnexus_mapping(repos),
        "PATH_EXAMPLES": build_path_examples(repos),
        "SCOPE_FRONTEND_LINES": build_scope_frontend_lines(scopes, {r["name"]: r for r in repos}),
        "BACKEND_REPOS_LIST": build_backend_repos_list(scopes),
        "FRONTEND_SPECS": build_frontend_specs(repos, scopes),
        "BACKEND_TASKS_PHASE_TEMPLATE": build_backend_tasks_phase_template(repos),
        "VSCODE_MCP_SERVERS": build_vscode_mcp_servers(tools),
        "OPENCODE_MCP_SERVERS": build_opencode_mcp_servers(tools),
        "CURSOR_MCP_SERVERS": build_cursor_mcp_servers(tools),
        "QODER_MCP_SERVERS": build_qoder_mcp_servers(tools),
        "TRAE_MCP_SERVERS": build_trae_mcp_servers(tools),
    }


# ===========================================================================
# 模板渲染
# ===========================================================================

def render_template_str(content: str, variables: dict) -> str:
    """模板字符串占位符替换 + 简单条件块渲染。

    占位符语法：`{{VAR}}`  →  variables['VAR']（强制 str 化，None 视为空串）。
    条件块语法（R-C2 引入，目前可选使用）：
        `{#IF {{VAR}}#} ... {#ENDIF#}`    当 VAR 替换后非空字符串时保留块内容；
        `{#IF !{{VAR}}#} ... {#ENDIF#}`   当 VAR 替换后为空字符串时保留块内容。
        块内允许嵌套 `{{VAR}}` 占位符；条件块之间**禁止嵌套**（同种块）。
        条件标记与 `{{VAR}}` 替换均不区分缩进，但单行书写最直观。

    处理顺序：**先评估条件块再统一替换 `{{VAR}}`**——若先做占位符替换，
    `{#IF {{X}}#}` 中的 `{{X}}` 会被提前替换为字面值，破坏条件标记语法。
    因此先按"变量在不在 / 真值"决定整段去留，再做剩余占位符替换。

    设计边界：
        - 仅支持条件块，不支持循环 / 嵌套对象 / 算术；
        - 任何"按 scope 增删段落"的多分支逻辑仍然应在 Python 层（build_*）
          预拼成完整字符串后再交给本函数；
        - 模板不应使用 `{% if %}{% for %}` 等 jinja 风格语法；遇到未知标记
          会原样保留，避免静默误删。
    """

    if_pattern = re.compile(
        r"\{#IF\s+(!?)\s*\{\{([A-Z0-9_]+)\}\}#\}(.*?)\{#ENDIF#\}",
        re.DOTALL,
    )

    def _resolve(match: re.Match) -> str:
        negate, var_name, body = match.group(1), match.group(2), match.group(3)
        resolved = variables.get(var_name, "")
        truthy = bool(resolved) and str(resolved).strip() != ""
        keep = (not truthy) if negate else truthy
        return body if keep else ""

    content = if_pattern.sub(_resolve, content)

    for k, v in variables.items():
        content = content.replace(f"{{{{{k}}}}}", "" if v is None else str(v))
    return content


def render_template_file(path: Path, variables: dict) -> str:
    return render_template_str(path.read_text(encoding="utf-8"), variables)


# ===========================================================================
# 模板根目录定位
# ===========================================================================

def resolve_templates_dir(arg: str | None, output_dir: Path, script_dir: Path) -> Path:
    """定位模板根目录。
    - 优先：--templates-dir 显式参数（aispec CLI 调用时始终传）
    - 回退：<脚本所在>/../templates/（asiainfo-sdd 仓库内运行时）
    - 不再支持任何 .ai-sdd/* 或 .ai-sdd-templates/* 作为 fallback
    """
    if arg:
        return Path(arg).resolve()
    cand = script_dir.parent / "templates"
    if (cand / "config").exists():
        return cand
    raise FileNotFoundError(
        "无法定位模板根目录。请用 --templates-dir 显式指定，"
        "或确认脚本运行在 asiainfo-sdd 仓库内（scripts/render.py 同级的 templates/ 存在）。"
    )


# ===========================================================================
# 模式 1：渲染配置类（AGENTS/CLAUDE/openspec config + MCP）
# ===========================================================================

def get_config_targets(tpl_dir: Path, output_dir: Path, profile: dict) -> list:
    """[(tpl, out), ...]；config 模板路径同时兼容两种布局：
       - V2 顶层：tpl_dir/config/*.tpl
       - skill 内嵌：tpl_dir/AGENTS.md.tpl（旧布局）"""
    config_dir = tpl_dir / "config"
    if not config_dir.exists():
        config_dir = tpl_dir
    mcp_dir = config_dir / "mcp"

    mcp_clients = profile.get("tools", {}).get("mcp_clients", {})
    def client_on(name): return mcp_clients.get(name, True)

    targets = [
        (config_dir / "AGENTS.md.tpl",            output_dir / "AGENTS.md"),
        (config_dir / "CLAUDE.md.tpl",            output_dir / "CLAUDE.md"),
        (config_dir / "openspec-config.yaml.tpl", output_dir / "openspec" / "config.yaml"),
    ]
    # V2.1：mcp_clients 只保留 copilot 别名（normalize 阶段已把 vscode 映射过来）
    if client_on("copilot"):
        targets.append((mcp_dir / "vscode-mcp.json.tpl", output_dir / ".vscode" / "mcp.json"))
    if client_on("opencode"):
        targets.append((mcp_dir / "opencode.json.tpl", output_dir / "opencode.json"))
    if client_on("cursor"):
        targets.append((mcp_dir / "cursor-mcp.json.tpl", output_dir / ".cursor" / "mcp.json"))
    if client_on("qoder") or client_on("claude"):
        targets.append((mcp_dir / "qoder-mcp.json.tpl", output_dir / ".mcp.json"))
    if client_on("trae"):
        targets.append((mcp_dir / "trae-mcp.json.tpl", output_dir / ".trae" / "mcp.json"))
    return targets


def render_config(tpl_dir: Path, output_dir: Path, variables: dict,
                  profile: dict, check: bool) -> bool:
    targets = get_config_targets(tpl_dir, output_dir, profile)
    has_diff = False
    for tpl, out in targets:
        if not tpl.exists():
            print(f"[SKIP] 模板不存在：{tpl.name}")
            continue
        rendered = render_template_file(tpl, variables)
        rel = out.relative_to(output_dir)
        if check:
            diff = compute_diff(out, rendered)
            if diff:
                has_diff = True
                print(f"\n{'='*60}\n[DIFF] {rel}\n{'='*60}")
                print("".join(diff), end="")
            else:
                print(f"[OK]   {rel}")
        else:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(rendered, encoding="utf-8")
            print(f"[写入] {rel}")
    return has_diff


# ===========================================================================
# 模式 2：渲染 .ai-sdd/context/ 骨架
# ===========================================================================

def render_context(tpl_dir: Path, output_dir: Path, variables: dict, check: bool,
                   tpl_only: bool = False) -> bool:
    """
    把 templates/context/ 下所有文件复制到 .ai-sdd/context/。

    - *.tpl 文件：做占位符替换并去掉 .tpl 后缀（profile 派生内容，可安全重渲）。
    - 普通文件：原样复制（人工/AI 填充的骨架，仅 init 时写入）。

    tpl_only=True（对应 --context-tpl）：只处理 .tpl 文件，跳过普通文件。
    适用于 profile 变更后的增量同步（如新增/删除仓库），不会覆盖已填充的 context 内容。
    """
    src = tpl_dir / "context"
    if not src.exists():
        print(f"[SKIP] context 模板根不存在：{src}")
        return False
    dst_root = output_dir / ".ai-sdd" / "context"
    has_diff = False

    for src_path in src.rglob("*"):
        if src_path.is_dir() or src_path.name == ".gitkeep":
            continue
        is_tpl = src_path.name.endswith(".tpl")
        # tpl_only 模式下跳过非 .tpl 文件
        if tpl_only and not is_tpl:
            continue
        rel = src_path.relative_to(src)
        # *.md.tpl → *.md；*.yaml.tpl → *.yaml；其他保持
        if is_tpl:
            dst_rel = rel.with_name(rel.name[:-4])
            content = render_template_str(src_path.read_text(encoding="utf-8"), variables)
        else:
            dst_rel = rel
            content = src_path.read_text(encoding="utf-8")
        dst = dst_root / dst_rel
        out_rel = dst.relative_to(output_dir)
        if check:
            if is_tpl:
                # .tpl 派生文件：写入时始终覆盖，check 展示真实 diff
                diff = compute_diff(dst, content)
                if diff:
                    has_diff = True
                    print(f"\n{'='*60}\n[DIFF] {out_rel}\n{'='*60}")
                    print("".join(diff), end="")
                else:
                    print(f"[OK]   {out_rel}")
            else:
                # 普通骨架文件：写入时 skip-if-exists，check 报告状态而非 diff
                dst_stem_dir = dst.parent / dst.stem
                if dst.exists() or dst_stem_dir.is_dir():
                    print(f"[SKIP] {out_rel} 已存在，不覆盖")
                else:
                    has_diff = True
                    print(f"[NEW]  {out_rel} 将新增骨架文件")
        elif is_tpl:
            # profile 派生内容（.tpl）：始终重渲，不跳过
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content, encoding="utf-8")
            print(f"[写入] {out_rel}")
        else:
            # 普通骨架文件：仅在目标文件与同名目录均不存在时写入
            # 骨架 .md 填充后可能被 AI 扩展为同名目录（去掉扩展名），需同时检查
            dst_stem_dir = dst.parent / dst.stem
            if dst.exists() or dst_stem_dir.is_dir():
                print(f"[SKIP] {out_rel} 已存在，跳过")
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(content, encoding="utf-8")
                print(f"[写入] {out_rel}")
    return has_diff


# ===========================================================================
# 模式 3：复制 ai-sdd-tree（lib/tools/template/scripts/raw/requirements/artifacts）
# ===========================================================================

def _copy_ai_sdd_tree_entry(src: Path, dst: Path, output_dir: Path, check: bool) -> bool:
    """
    递归补齐 ai-sdd-tree 条目到目标：
    - 已存在的文件：跳过（不覆盖）
    - 不存在的文件：复制
    - 已存在的目录：继续下钻，补齐缺失子项（避免空目录挡住新增内容）
    - 不存在的目录：整体 copytree
    """
    has_diff = False
    out_rel = dst.relative_to(output_dir)

    if src.name in (".DS_Store", "Thumbs.db"):
        return False

    if src.is_file():
        if check:
            if dst.exists():
                print(f"[OK]   {out_rel}")
            else:
                print(f"[MISS] {out_rel} 将新增文件")
                has_diff = True
        else:
            if dst.exists():
                print(f"[SKIP] {out_rel} 已存在，跳过")
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
                print(f"[写入] {out_rel}")
        return has_diff

    if not src.is_dir():
        return False

    if check:
        if not dst.exists():
            print(f"[MISS] {out_rel}/ 将新增子目录")
            return True
        for child in sorted(src.iterdir(), key=lambda p: p.name):
            has_diff = _copy_ai_sdd_tree_entry(
                child, dst / child.name, output_dir, check
            ) or has_diff
        return has_diff

    if not dst.exists():
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".DS_Store", "Thumbs.db"))
        print(f"[写入] {out_rel}/")
        return False

    # 目录已存在：不下整目录覆盖，只补齐缺失子项（与 template 同策略）
    for child in sorted(src.iterdir(), key=lambda p: p.name):
        has_diff = _copy_ai_sdd_tree_entry(
            child, dst / child.name, output_dir, check
        ) or has_diff
    return has_diff


def render_ai_sdd_tree(tpl_dir: Path, output_dir: Path, check: bool) -> bool:
    """
    把 templates/ai-sdd-tree/ 复制到 .ai-sdd/。

    与 context 骨架类似：已有文件不覆盖；缺失文件/子目录递归补齐。
    这样 update 时即使 `.ai-sdd/scripts/` 已存在（含历史空目录），
    仍能补齐其中新增内容（如 gitnexus-patches），行为与 template/ 一致。
    """
    src = tpl_dir / "ai-sdd-tree"
    if not src.exists():
        print(f"[SKIP] ai-sdd-tree 模板根不存在：{src}")
        return False
    dst_root = output_dir / ".ai-sdd"
    has_diff = False
    dst_root.mkdir(parents=True, exist_ok=True)

    for entry in sorted(src.iterdir(), key=lambda p: p.name):
        has_diff = _copy_ai_sdd_tree_entry(
            entry, dst_root / entry.name, output_dir, check
        ) or has_diff
    return has_diff


# ===========================================================================
# diff 辅助
# ===========================================================================

def compute_diff(path: Path, rendered: str) -> list:
    original = path.read_text(encoding="utf-8") if path.exists() else ""
    return list(difflib.unified_diff(
        original.splitlines(keepends=True),
        rendered.splitlines(keepends=True),
        fromfile=f"current/{path.name}",
        tofile=f"rendered/{path.name}",
    ))


# ===========================================================================
# 主程序
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(description="V2 SDD 统一渲染器")
    parser.add_argument("--check", action="store_true", help="只比较不写入")
    parser.add_argument("--output-dir", default=None,
                        help="渲染目标根目录（默认：含 project-profile.yaml 的最近父目录）")
    parser.add_argument("--templates-dir", default=None,
                        help="模板根目录（默认：脚本同级 ../templates/；推荐由 aispec CLI 显式传入）")

    mode = parser.add_argument_group("模式（默认 --config）")
    mode.add_argument("--config", action="store_true", help="渲染配置类（AGENTS/CLAUDE/openspec/MCP）")
    mode.add_argument("--context", action="store_true", help="渲染 context 完整骨架（含静态骨架文件，仅 init 时使用）")
    mode.add_argument("--ai-sdd-tree", action="store_true", help="复制 ai-sdd-tree")
    mode.add_argument("--all", action="store_true", help="--config + --context + --ai-sdd-tree")

    if "--context-tpl" in sys.argv:
        print(
            "ERROR: --context-tpl 已暂时禁用；请使用 --context（init 全量骨架）"
            "或 aispec update / ai-sdd-update 处理 context 变更。",
            file=sys.stderr,
        )
        sys.exit(2)

    args = parser.parse_args()

    script_dir = Path(__file__).resolve().parent

    if args.output_dir:
        output_dir = Path(args.output_dir).resolve()
    else:
        # 从 cwd 向上找 project-profile.yaml
        cwd = Path.cwd()
        cand = cwd
        for _ in range(10):
            if (cand / "project-profile.yaml").exists():
                output_dir = cand
                break
            cand = cand.parent
        else:
            print("ERROR: 找不到 project-profile.yaml；请用 --output-dir 指定。", file=sys.stderr)
            sys.exit(1)

    profile_path = output_dir / "project-profile.yaml"
    if not profile_path.exists():
        print(f"ERROR: {profile_path} 不存在。", file=sys.stderr)
        sys.exit(1)

    with open(profile_path, encoding="utf-8") as f:
        raw_profile = yaml.safe_load(f)

    check_schema_version(raw_profile, profile_path)
    profile = normalize_profile(raw_profile)
    variables = build_variables(profile, output_dir)

    try:
        tpl_dir = resolve_templates_dir(args.templates_dir, output_dir, script_dir)
    except FileNotFoundError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    # 决定执行哪些模式
    do_config  = args.config or args.all or not (args.context or args.ai_sdd_tree)
    do_context = args.context or args.all
    do_tree    = args.ai_sdd_tree or args.all

    print(f"workspace: {output_dir}")
    print(f"templates: {tpl_dir}")
    print(f"profile:   {profile_path.name}")
    print(f"模式: config={do_config} context={do_context} ai-sdd-tree={do_tree}")
    print(f"---")

    has_diff = False
    if do_config:
        print("\n## 渲染配置类")
        has_diff = render_config(tpl_dir, output_dir, variables, profile, args.check) or has_diff
    if do_context:
        print("\n## 渲染 context 骨架（完整，含静态骨架文件）")
        has_diff = render_context(tpl_dir, output_dir, variables, args.check, tpl_only=False) or has_diff
    if do_tree:
        print("\n## 复制 ai-sdd-tree")
        has_diff = render_ai_sdd_tree(tpl_dir, output_dir, args.check) or has_diff

    if args.check:
        if has_diff:
            print("\n⚠ 检测到差异（见上方 [DIFF]）。运行不带 --check 写入。")
            sys.exit(1)
        print("\n✓ 所有文件与现有版本完全一致。")
    else:
        print("\n✓ 渲染完成。")


if __name__ == "__main__":
    main()
