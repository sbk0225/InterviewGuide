#!/usr/bin/env python3
"""Deterministic helpers for AI-SDD Git governance skills."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence


FIXED_EXCLUDES = (
    ".ai-sdd/.context-graph/",
    ".ai-sdd/.memory/",
    ".ai-sdd/artifacts/",
    ".ai-sdd/raw/",
)
OPTIONAL_PATHS = (
    ".ai-sdd/requirements/",
    "openspec/changes/",
)
SKILL_PREFIXES = (
    ".agents/skills/",
    ".claude/skills/",
    ".codex/skills/",
    ".cursor/skills/",
    ".github/skills/",
    ".opencode/skills/",
    ".qoder/skills/",
    ".trae/skills/",
)
CONFIG_FILES = {
    ".gitignore",
    ".mcp.json",
    "AGENTS.md",
    "CLAUDE.md",
    "project-profile.yaml",
    "scenarios.example.yaml",
    "scenarios.yaml",
}
CONFIG_PREFIXES = (
    ".agents/",
    ".claude/",
    ".codex/",
    ".cursor/",
    ".github/",
    ".opencode/",
    ".qoder/",
    ".trae/",
)
BRANCH_TYPES = ("sdd", "openspec", "config", "skills")


class GovernanceError(RuntimeError):
    pass


def run(
    args: Sequence[str],
    *,
    cwd: Path,
    check: bool = True,
    capture: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        list(args), cwd=cwd, text=True, capture_output=capture, check=False
    )
    if check and result.returncode != 0:
        message = (result.stderr or result.stdout or "command failed").strip()
        raise GovernanceError(f"{' '.join(args)}: {message}")
    return result


def git(repo: Path, *args: str, check: bool = True) -> str:
    return run(("git", *args), cwd=repo, check=check).stdout.strip()


def fetch_remote(repo: Path, remote: str) -> None:
    """Refresh configured remote-tracking refs, including deleted branches."""
    git(repo, "fetch", "--prune", remote)


def repo_root(path: str | Path) -> Path:
    candidate = Path(path).expanduser().resolve()
    result = run(
        ("git", "rev-parse", "--show-toplevel"),
        cwd=candidate,
        check=False,
    )
    if result.returncode != 0:
        raise GovernanceError(f"不是 Git 工作区: {candidate}")
    return Path(result.stdout.strip()).resolve()


def clean_worktree(repo: Path) -> bool:
    return not git(repo, "status", "--porcelain=v1", "--untracked-files=all")


def require_clean(repo: Path) -> None:
    status = git(repo, "status", "--short")
    if status:
        raise GovernanceError(f"工作区不干净，先提交或暂存本地变更:\n{status}")


def current_branch(repo: Path) -> str:
    branch = git(repo, "branch", "--show-current")
    if not branch:
        raise GovernanceError("当前处于 detached HEAD，无法执行该操作")
    return branch


def normalize_path(path: str) -> str:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized.lstrip("/")


def has_prefix(path: str, prefixes: Iterable[str]) -> bool:
    normalized = normalize_path(path)
    return any(normalized == p.rstrip("/") or normalized.startswith(p) for p in prefixes)


def branch_type(branch: str) -> str | None:
    prefix = branch.split("/", 1)[0]
    return prefix if prefix in BRANCH_TYPES else None


def load_business_repos(repo: Path) -> set[str]:
    profile = repo / "project-profile.yaml"
    if not profile.is_file():
        raise GovernanceError("缺少 project-profile.yaml，无法确定业务代码仓库边界")
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise GovernanceError("缺少 PyYAML，无法安全解析 project-profile.yaml") from exc

    try:
        data = yaml.safe_load(profile.read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        raise GovernanceError(f"project-profile.yaml 解析失败: {exc}") from exc
    if not isinstance(data, dict):
        raise GovernanceError("project-profile.yaml 顶层必须是 YAML 对象")
    entries = data.get("repositories", [])
    if not isinstance(entries, list):
        raise GovernanceError("project-profile.yaml 的 repositories 必须是列表")
    return {
        normalize_path(str(item["path"])).rstrip("/")
        for item in entries
        if isinstance(item, dict) and item.get("path")
    }


def optional_path_enabled(repo: Path, path: str) -> bool:
    result = run(
        ("git", "check-ignore", "--no-index", "--quiet", path),
        cwd=repo,
        check=False,
    )
    return result.returncode != 0


def allowed_for_type(kind: str, path: str) -> bool:
    path = normalize_path(path)
    if kind == "sdd":
        return has_prefix(path, (".ai-sdd/",))
    if kind == "openspec":
        return has_prefix(path, ("openspec/", ".ai-sdd/"))
    if kind == "skills":
        return has_prefix(path, SKILL_PREFIXES)
    if kind == "config":
        if path in CONFIG_FILES:
            return True
        if has_prefix(path, SKILL_PREFIXES):
            return False
        return has_prefix(path, CONFIG_PREFIXES)
    return False


def changed_paths(repo: Path, base: str, target: str) -> list[tuple[str, str]]:
    output = run(
        ("git", "diff", "--name-status", "-z", "-M", f"{base}...{target}"),
        cwd=repo,
    ).stdout
    fields = output.split("\0")
    if fields and fields[-1] == "":
        fields.pop()
    changes: list[tuple[str, str]] = []
    index = 0
    while index < len(fields):
        status = fields[index]
        index += 1
        if not status:
            continue
        if status[0] in {"R", "C"}:
            if index + 1 >= len(fields):
                raise GovernanceError("无法解析 Git rename/copy diff")
            old_path = normalize_path(fields[index])
            new_path = normalize_path(fields[index + 1])
            index += 2
            changes.append((f"{status}-from", old_path))
            changes.append((f"{status}-to", new_path))
        else:
            if index >= len(fields):
                raise GovernanceError("无法解析 Git name-status diff")
            changes.append((status, normalize_path(fields[index])))
            index += 1
    return changes


def gitlinks_in_diff(repo: Path, base: str, target: str) -> list[str]:
    output = git(repo, "diff", "--raw", f"{base}...{target}")
    return [line for line in output.splitlines() if " 160000 " in line or line.startswith(":160000")]


@dataclass
class ScopeReport:
    branch: str
    kind: str | None
    base: str
    target: str
    changes: list[tuple[str, str]]
    errors: list[str]
    warnings: list[str]

    @property
    def ok(self) -> bool:
        return not self.errors

    def as_dict(self) -> dict[str, object]:
        return {
            "result": "PASS" if self.ok else "BLOCK",
            "branch": self.branch,
            "type": self.kind,
            "base": self.base,
            "target": self.target,
            "files": [{"status": s, "path": p} for s, p in self.changes],
            "errors": self.errors,
            "warnings": self.warnings,
        }


def scope_report(repo: Path, base: str, target: str, branch: str) -> ScopeReport:
    kind = branch_type(branch)
    changes = changed_paths(repo, base, target)
    errors: list[str] = []
    warnings: list[str] = []
    business_repos = load_business_repos(repo)

    if not kind:
        errors.append(f"分支名必须使用以下前缀之一: {', '.join(BRANCH_TYPES)}")
    if not changes:
        errors.append("分支相对基线没有已提交变更")
    for _, path in changes:
        if any(has_prefix(path, (f"{business}/",)) for business in business_repos):
            errors.append(f"包含独立业务代码仓库路径: {path}")
        if has_prefix(path, FIXED_EXCLUDES):
            errors.append(f"包含固定排除目录: {path}")
        for optional in OPTIONAL_PATHS:
            if has_prefix(path, (optional,)) and not optional_path_enabled(repo, optional):
                errors.append(f"包含团队当前未启用的可选目录: {path}")
        if kind and not allowed_for_type(kind, path):
            errors.append(f"路径与 {kind}/* 分支类型不匹配: {path}")

    links = gitlinks_in_diff(repo, base, target)
    if links:
        errors.extend(f"检测到 gitlink: {line}" for line in links)
    if not clean_worktree(repo):
        warnings.append("工作区存在未提交变更，报告只覆盖已提交 diff")
    return ScopeReport(branch, kind, base, target, changes, errors, warnings)


def print_report(report: ScopeReport, as_json: bool = False) -> None:
    if as_json:
        print(json.dumps(report.as_dict(), ensure_ascii=False, indent=2))
        return
    print(f"结果: {'PASS' if report.ok else 'BLOCK'}")
    print(f"分支: {report.branch} ({report.kind or 'unknown'})")
    print(f"比较: {report.base}...{report.target}")
    print(f"变更文件: {len(report.changes)}")
    for status, path in report.changes:
        print(f"  {status:4} {path}")
    for warning in report.warnings:
        print(f"警告: {warning}")
    for error in report.errors:
        print(f"阻断: {error}")


def detect_nested_repos(root: Path) -> list[str]:
    repos: list[str] = []
    for child in sorted(root.iterdir()):
        if child.name == ".git" or not child.is_dir():
            continue
        marker = child / ".git"
        if marker.exists():
            repos.append(child.name)
    return repos


def audit_tracked_scope(
    root: Path,
    business: Iterable[str],
    include_requirements: bool,
    include_changes: bool,
) -> list[str]:
    """Return tracked paths that violate the configured governance boundary."""
    if not (root / ".git").exists():
        return []
    violations: list[str] = []
    tracked = run(("git", "ls-files", "-z"), cwd=root).stdout.split("\0")
    for path in (normalize_path(p) for p in tracked if p):
        if any(has_prefix(path, (f"{repo}/",)) for repo in business):
            violations.append(f"已跟踪业务代码仓库路径: {path}")
        if has_prefix(path, FIXED_EXCLUDES):
            violations.append(f"已跟踪固定排除目录: {path}")
        if has_prefix(path, (OPTIONAL_PATHS[0],)) and not include_requirements:
            violations.append(f"已跟踪团队当前未启用的可选目录: {path}")
        if has_prefix(path, (OPTIONAL_PATHS[1],)) and not include_changes:
            violations.append(f"已跟踪团队当前未启用的可选目录: {path}")
    staged = git(root, "ls-files", "--stage")
    violations.extend(
        f"检测到 gitlink: {line}"
        for line in staged.splitlines()
        if line.startswith("160000 ")
    )
    return violations


def update_gitignore(root: Path, business: list[str], include_requirements: bool, include_changes: bool) -> None:
    path = root / ".gitignore"
    begin = "# BEGIN AI-SDD GIT GOVERNANCE"
    end = "# END AI-SDD GIT GOVERNANCE"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    pattern = re.compile(rf"\n?{re.escape(begin)}.*?{re.escape(end)}\n?", re.S)
    old = pattern.sub("\n", old).rstrip()
    lines = [begin, "# Independent business code repositories", *(f"{p}/" for p in business)]
    lines.extend(("", "# AI-SDD local runtime outputs", *FIXED_EXCLUDES))
    if not include_requirements:
        lines.append(".ai-sdd/requirements/")
    if not include_changes:
        lines.append("openspec/changes/")
    lines.append(end)
    content = (old + "\n\n" if old else "") + "\n".join(lines) + "\n"
    path.write_text(content, encoding="utf-8")


def cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.repo).expanduser().resolve()
    if not root.is_dir():
        raise GovernanceError(f"工作区目录不存在: {root}")
    existing_root = run(
        ("git", "rev-parse", "--show-toplevel"), cwd=root, check=False
    )
    if existing_root.returncode == 0:
        detected_root = Path(existing_root.stdout.strip()).resolve()
        if detected_root != root:
            raise GovernanceError(
                f"目标目录位于其他 Git 仓库内: {detected_root}；禁止隐式创建嵌套治理仓库"
            )
    profile_repos = load_business_repos(root)
    nested = sorted(
        set(detect_nested_repos(root)) | set(args.business_repo) | profile_repos
    )
    print(f"工作区: {root}")
    print(f"独立业务仓库: {', '.join(nested) if nested else '未检测到'}")
    print(f"requirements: {'纳管' if args.include_requirements else '本地'}")
    print(f"openspec/changes: {'纳管' if args.include_changes else '本地'}")
    violations = audit_tracked_scope(
        root, nested, args.include_requirements, args.include_changes
    )
    for violation in violations:
        print(f"阻断: {violation}")
    if not args.apply:
        print("预览完成；传入 --apply 才会初始化、更新 .gitignore 并暂存治理资产。")
        return 2 if violations else 0
    if violations:
        raise GovernanceError("现有跟踪范围不合规；先移出 Git 索引再执行初始化")
    if not (root / ".git").exists():
        run(("git", "init", "-b", "main"), cwd=root, capture=False)
    update_gitignore(root, nested, args.include_requirements, args.include_changes)
    excluded = {".git", *nested}
    managed = []
    for path in root.iterdir():
        if path.name in excluded:
            continue
        ignored = run(
            ("git", "check-ignore", "--quiet", "--", path.name),
            cwd=root,
            check=False,
        )
        if ignored.returncode != 0:
            managed.append(path.name)
    if managed:
        run(("git", "add", "--", *sorted(managed)), cwd=root, capture=False)
    links = git(root, "ls-files", "--stage")
    bad = [line for line in links.splitlines() if line.startswith("160000 ")]
    if bad:
        raise GovernanceError("初始暂存区包含 gitlink:\n" + "\n".join(bad))
    print("已更新 .gitignore 并暂存治理资产；请人工检查 git status 后提交。")
    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    require_clean(root)
    branch = current_branch(root)
    if args.check_only:
        fetch_remote(root, args.remote)
        local = git(root, "rev-parse", args.main)
        remote = git(root, "rev-parse", f"{args.remote}/{args.main}")
        print(f"当前分支: {branch}")
        print(f"本地 {args.main}: {local}")
        print(f"远端 {args.remote}/{args.main}: {remote}")
        return 0 if local == remote and branch == args.main else 1
    if branch != args.main:
        run(("git", "switch", args.main), cwd=root, capture=False)
    run(("git", "pull", "--ff-only", args.remote, args.main), cwd=root, capture=False)
    print(f"同步完成: {git(root, 'rev-parse', 'HEAD')}")
    return 0


def valid_topic(topic: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9._-]*", topic))


def cmd_branch(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    require_clean(root)
    if not valid_topic(args.topic):
        raise GovernanceError("topic 只允许小写字母、数字、点、下划线和连字符")
    if current_branch(root) != args.main:
        raise GovernanceError(f"创建分支前必须位于 {args.main}")
    fetch_remote(root, args.remote)
    if args.sync:
        run(("git", "pull", "--ff-only", args.remote, args.main), cwd=root, capture=False)
    else:
        local = git(root, "rev-parse", args.main)
        remote = git(root, "rev-parse", f"{args.remote}/{args.main}")
        if local != remote:
            raise GovernanceError(f"本地 {args.main} 不是最新版本；使用 --sync 后重试")
    name = f"{args.type}/{args.topic}"
    check_name = run(
        ("git", "check-ref-format", "--branch", name), cwd=root, check=False
    )
    if check_name.returncode != 0:
        raise GovernanceError(f"分支名不符合 Git 规范: {name}")
    run(("git", "switch", "-c", name), cwd=root, capture=False)
    print(f"已创建分支: {name}")
    return 0


def cmd_scope(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    if args.fetch:
        fetch_remote(root, args.remote)
    branch = args.branch or current_branch(root)
    report = scope_report(root, args.base, args.target, branch)
    print_report(report, args.json)
    return 0 if report.ok else 2


def pr_material(report: ScopeReport, title: str | None = None) -> tuple[str, str]:
    topic = report.branch.split("/", 1)[-1].replace("-", " ")
    kind = report.kind or "sdd"
    prefixes = {"sdd": "docs", "openspec": "docs", "config": "chore", "skills": "feat"}
    pr_title = title or f"{prefixes[kind]}: {topic}"
    files = "\n".join(f"- `{path}` ({status})" for status, path in report.changes) or "- 无"
    optional = [p.rstrip("/") for _, path in report.changes for p in OPTIONAL_PATHS if has_prefix(path, (p,))]
    optional_text = "、".join(sorted(set(optional))) or "无"
    body = f"""## 变更类型
- 分支：`{report.branch}`
- 类型：`{kind}`
- 可选纳管目录：{optional_text}

## 变更范围
{files}

## 自检结果
- `git-sdd-scope-check`：{'通过' if report.ok else '未通过'}
- 未包含业务代码仓库或 gitlink
- 分支前缀与变更路径匹配

## 回滚方式
- 合并后使用 `git revert -m 1 <merge-commit>`，通过 `{kind}/rollback-<topic>` PR 回滚。
"""
    return pr_title, body


def cmd_pr_pack(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    require_clean(root)
    branch = current_branch(root)
    if branch == args.main:
        raise GovernanceError(f"不能从稳定分支 {args.main} 创建 PR")
    fetch_remote(root, args.remote)
    report = scope_report(root, args.base, "HEAD", branch)
    print_report(report)
    if not report.ok:
        return 2
    title, body = pr_material(report, args.title)
    print(f"\nPR 标题:\n{title}\n\nPR 正文:\n{body}")
    if args.output:
        Path(args.output).write_text(body, encoding="utf-8")
        print(f"已写入: {args.output}")
    if args.create:
        if not shutil.which("gh"):
            raise GovernanceError("未安装 GitHub CLI (gh)")
        upstream = run(
            ("git", "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"),
            cwd=root,
            check=False,
        )
        if upstream.returncode != 0:
            raise GovernanceError("当前分支没有 upstream；先执行 git push -u origin <branch>")
        expected_upstream = f"{args.remote}/{branch}"
        if upstream.stdout.strip() != expected_upstream:
            raise GovernanceError(
                f"当前 upstream 为 {upstream.stdout.strip()}，预期为 {expected_upstream}"
            )
        if git(root, "rev-parse", "HEAD") != git(root, "rev-parse", "@{u}"):
            raise GovernanceError("当前分支尚未完整 push；先同步 upstream 后再创建 PR")
        run(
            ("gh", "pr", "create", "--base", args.main, "--head", branch, "--title", title, "--body", body),
            cwd=root,
            capture=False,
        )
    return 0


def gh_pr(repo: Path, number: int) -> dict[str, object]:
    if not shutil.which("gh"):
        raise GovernanceError("未安装 GitHub CLI (gh)")
    output = run(
        (
            "gh", "pr", "view", str(number), "--json",
            "number,title,state,mergeable,headRefName,baseRefName,headRefOid,reviewDecision,author,url",
        ),
        cwd=repo,
    ).stdout
    return json.loads(output)


def require_admin_permission(repo: Path) -> None:
    if not shutil.which("gh"):
        raise GovernanceError("未安装 GitHub CLI (gh)")
    permission = run(
        ("gh", "repo", "view", "--json", "viewerPermission", "--jq", ".viewerPermission"),
        cwd=repo,
    ).stdout.strip()
    if permission != "ADMIN":
        raise GovernanceError(
            f"当前 GitHub 身份权限为 {permission or 'UNKNOWN'}；只有 ADMIN 可以审核或合并"
        )


def validate_pr_scope(
    repo: Path,
    data: dict[str, object],
    remote: str,
    expected_base: str,
) -> ScopeReport:
    head = str(data["headRefName"])
    base = str(data["baseRefName"])
    if base != expected_base:
        raise GovernanceError(f"PR base 必须是 {expected_base}，当前为 {base}")
    fetch_remote(repo, remote)
    fetched_head = git(repo, "rev-parse", f"{remote}/{head}")
    expected_head = str(data["headRefOid"])
    if fetched_head != expected_head:
        raise GovernanceError(
            f"远端主题分支 HEAD 与 PR 元数据不一致: {fetched_head} != {expected_head}"
        )
    return scope_report(repo, f"{remote}/{base}", f"{remote}/{head}", head)


def cmd_review(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    require_admin_permission(root)
    data = gh_pr(root, args.number)
    report = validate_pr_scope(root, data, args.remote, args.main)
    print_report(report)
    print(f"PR: {data['url']}")
    print(f"GitHub 状态: {data['state']} / {data['mergeable']}")
    mergeable = data["state"] == "OPEN" and data["mergeable"] == "MERGEABLE"
    decision = report.ok and mergeable
    print(f"治理范围结论: {'通过，仍需人工内容审核' if decision else '需退回或等待'}")
    if args.comment:
        message = (
            "Automated SDD governance scope check passed; administrator content review is still required."
            if decision
            else "SDD governance scope check blocked; please address the reported issues."
        )
        run(("gh", "pr", "comment", str(args.number), "--body", message), cwd=root, capture=False)
    return 0 if decision else 2


def cmd_merge(args: argparse.Namespace) -> int:
    if not args.confirm:
        raise GovernanceError("合并会修改远端；确认审核通过后传入 --confirm")
    root = repo_root(args.repo)
    require_clean(root)
    require_admin_permission(root)
    data = gh_pr(root, args.number)
    if data["state"] != "OPEN" or data["mergeable"] != "MERGEABLE":
        raise GovernanceError(f"PR 当前不可合并: {data['state']} / {data['mergeable']}")
    if data.get("reviewDecision") != "APPROVED" and not args.allow_unapproved:
        raise GovernanceError(
            "PR 尚未获得 APPROVED 审核；单账号测试必须显式传入 --allow-unapproved"
        )
    report = validate_pr_scope(root, data, args.remote, args.main)
    print_report(report)
    if not report.ok:
        raise GovernanceError("PR 治理范围检查未通过，禁止合并")
    verified_head = str(data["headRefOid"])
    latest = gh_pr(root, args.number)
    if str(latest["headRefOid"]) != verified_head:
        raise GovernanceError("PR HEAD 在审核后发生变化；重新运行 review 和 merge")
    if latest["state"] != "OPEN" or latest["mergeable"] != "MERGEABLE":
        raise GovernanceError(
            f"PR 在复核后不再可合并: {latest['state']} / {latest['mergeable']}"
        )
    run(
        (
            "gh", "pr", "merge", str(args.number), "--merge", "--delete-branch",
            "--match-head-commit", verified_head,
        ),
        cwd=root,
        capture=False,
    )
    if current_branch(root) != args.main:
        run(("git", "switch", args.main), cwd=root, capture=False)
    run(("git", "pull", "--ff-only", args.remote, args.main), cwd=root, capture=False)
    print(f"合并并同步完成: {git(root, 'rev-parse', 'HEAD')}")
    return 0


def infer_change_type(repo: Path, commit: str) -> str:
    commit_info = git(repo, "rev-list", "--parents", "-n", "1", commit).split()
    if not commit_info:
        raise GovernanceError(f"提交不存在: {commit}")
    if len(commit_info) == 1:
        raise GovernanceError("禁止通过治理 Skill 回滚仓库根提交")
    diff_base = f"{commit}^1" if len(commit_info) > 2 else f"{commit}^"
    paths = git(repo, "diff", "--name-only", diff_base, commit).splitlines()
    kinds = set()
    for path in paths:
        if has_prefix(path, SKILL_PREFIXES):
            kinds.add("skills")
        elif has_prefix(path, ("openspec/",)):
            kinds.add("openspec")
        elif has_prefix(path, (".ai-sdd/",)):
            kinds.add("sdd")
        else:
            kinds.add("config")
    if len(kinds) == 1:
        return next(iter(kinds))
    if kinds == {"openspec", "sdd"}:
        return "openspec"
    raise GovernanceError(
        f"提交包含多种治理资产类型: {', '.join(sorted(kinds))}；请显式传入 --type"
    )


def cmd_rollback(args: argparse.Namespace) -> int:
    root = repo_root(args.repo)
    kind = args.type or infer_change_type(root, args.commit)
    topic = args.topic or f"revert-{args.commit[:8]}"
    if not valid_topic(topic):
        raise GovernanceError("topic 格式无效")
    branch = f"{kind}/rollback-{topic}"
    print(f"回滚对象: {args.commit}")
    print(f"回滚分支: {branch}")
    if not args.apply:
        print("预览完成；传入 --apply 才会创建分支并执行 git revert。")
        return 0
    require_clean(root)
    if current_branch(root) != args.main:
        raise GovernanceError(f"执行回滚前必须位于 {args.main}")
    fetch_remote(root, args.remote)
    run(("git", "pull", "--ff-only", args.remote, args.main), cwd=root, capture=False)
    run(("git", "switch", "-c", branch), cwd=root, capture=False)
    parents = git(root, "rev-list", "--parents", "-n", "1", args.commit).split()
    revert = ["git", "revert", "--no-edit"]
    if len(parents) > 2:
        revert.extend(("-m", "1"))
    revert.append(args.commit)
    run(tuple(revert), cwd=root, capture=False)
    print("已生成回滚提交；运行 scope-check 后再 push 并创建 PR。")
    return 0


def verify_guest(root: Path) -> list[str]:
    required = (
        "project-profile.yaml", "AGENTS.md", "CLAUDE.md", ".mcp.json",
        ".ai-sdd", "openspec", ".github/skills"
    )
    errors = [f"缺少治理资产: {path}" for path in required if not (root / path).exists()]
    business = load_business_repos(root)
    tracked = run(("git", "ls-files", "-z"), cwd=root).stdout.split("\0")
    for path in (normalize_path(p) for p in tracked if p):
        if any(has_prefix(path, (f"{repo}/",)) for repo in business):
            errors.append(f"维护者 clone 跟踪了业务代码仓库: {path}")
        if has_prefix(path, FIXED_EXCLUDES):
            errors.append(f"维护者 clone 跟踪了固定排除目录: {path}")
    staged = git(root, "ls-files", "--stage")
    errors.extend(
        f"维护者 clone 包含 gitlink: {line}"
        for line in staged.splitlines()
        if line.startswith("160000 ")
    )
    if not clean_worktree(root):
        errors.append("维护者 clone 完成后工作区不干净")
    return errors


def cmd_guest_clone(args: argparse.Namespace) -> int:
    destination = Path(args.destination).expanduser().resolve()
    if not args.apply:
        print(f"将克隆 {args.url} 到 {destination}")
        print("预览完成；传入 --apply 才会执行 clone。")
        return 0
    if destination.exists():
        if not destination.is_dir():
            raise GovernanceError(f"目标路径不是目录: {destination}")
        if any(destination.iterdir()):
            raise GovernanceError(f"目标目录非空: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    run(("git", "clone", args.url, str(destination)), cwd=destination.parent, capture=False)
    errors = verify_guest(destination)
    if errors:
        raise GovernanceError("\n".join(errors))
    print(f"维护者工作区验证通过: {destination}")
    return 0


def add_repo_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--repo", default=".", help="Git 工作区路径，默认当前目录")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI-SDD Git governance helper")
    subs = parser.add_subparsers(dest="command", required=True)

    p = subs.add_parser("init-repo", help="初始化或审计 SDD 治理仓库")
    p.add_argument("--repo", default=".")
    p.add_argument("--business-repo", action="append", default=[])
    p.add_argument("--include-requirements", action="store_true")
    p.add_argument("--include-changes", action="store_true")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_init)

    p = subs.add_parser("sync", help="同步稳定 main")
    add_repo_argument(p)
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--check-only", action="store_true")
    p.set_defaults(func=cmd_sync)

    p = subs.add_parser("branch", help="创建规范分支")
    add_repo_argument(p)
    p.add_argument("type", choices=BRANCH_TYPES)
    p.add_argument("topic")
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--sync", action="store_true")
    p.set_defaults(func=cmd_branch)

    p = subs.add_parser("scope-check", help="检查分支治理范围")
    add_repo_argument(p)
    p.add_argument("--base", default="origin/main")
    p.add_argument("--target", default="HEAD")
    p.add_argument("--branch")
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--fetch", action="store_true")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_scope)

    p = subs.add_parser("pr-pack", help="生成或创建 PR")
    add_repo_argument(p)
    p.add_argument("--base", default="origin/main")
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--title")
    p.add_argument("--output")
    p.add_argument("--create", action="store_true")
    p.set_defaults(func=cmd_pr_pack)

    p = subs.add_parser("review", help="审核 GitHub PR")
    add_repo_argument(p)
    p.add_argument("number", type=int)
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--comment", action="store_true")
    p.set_defaults(func=cmd_review)

    p = subs.add_parser("merge", help="合并已审核 GitHub PR")
    add_repo_argument(p)
    p.add_argument("number", type=int)
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--confirm", action="store_true")
    p.add_argument(
        "--allow-unapproved",
        action="store_true",
        help="仅用于 GitHub 不允许自审的单账号流程测试",
    )
    p.set_defaults(func=cmd_merge)

    p = subs.add_parser("rollback", help="创建回滚分支")
    add_repo_argument(p)
    p.add_argument("commit")
    p.add_argument("--type", choices=BRANCH_TYPES)
    p.add_argument("--topic")
    p.add_argument("--remote", default="origin")
    p.add_argument("--main", default="main")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_rollback)

    p = subs.add_parser("guest-clone", help="克隆维护者工作区")
    p.add_argument("url")
    p.add_argument("destination")
    p.add_argument("--apply", action="store_true")
    p.set_defaults(func=cmd_guest_clone)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except GovernanceError as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
