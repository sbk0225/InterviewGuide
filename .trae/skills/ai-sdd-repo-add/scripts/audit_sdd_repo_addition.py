#!/usr/bin/env python3
"""Check whether a repository has completed basic SDD registration.

The checker is read-only. It verifies repository prerequisites and parses only
the three YAML files required by the ai-sdd-repo-add workflow.
"""

from __future__ import annotations

import argparse
import posixpath
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml


REQUIRED_YAML_FILES = (
    "project-profile.yaml",
    "openspec/config.yaml",
    ".ai-sdd/context/context-index.yaml",
)
ALLOWED_REPO_TYPES = {"backend", "frontend-pc", "frontend-h5", "fullstack", "components"}
ALLOWED_CENTER_TYPES = {"BSV", "PSV"}
ALLOWED_FRONTEND_TYPES = {"h5", "pc"}


class YamlFileError(ValueError):
    """Raised when a required YAML file cannot be parsed."""


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    raise SystemExit(2)


def load_yaml(path: Path) -> Any:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise YamlFileError(f"{path.name} 必须使用有效的 UTF-8 编码") from exc
    except OSError as exc:
        raise YamlFileError(f"无法读取 {path}: {exc}") from exc

    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as exc:
        detail = getattr(exc, "problem", None) or str(exc)
        raise YamlFileError(f"{path.name} YAML 语法错误: {detail}") from exc


def load_yaml_mapping(path: Path) -> dict[str, Any]:
    loaded = load_yaml(path)
    if not isinstance(loaded, dict):
        raise YamlFileError(f"{path.name} 根节点必须是映射（mapping）")
    return loaded


def run_git(repo_dir: Path, *args: str) -> tuple[int, str]:
    try:
        result = subprocess.run(
            ["git", "-C", str(repo_dir), *args],
            check=False,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
    except OSError as exc:
        return 127, str(exc)
    return result.returncode, result.stdout.strip()


def normalize_repo(workspace: Path, repo_arg: str) -> tuple[Path, str, str]:
    raw = Path(repo_arg).expanduser()
    repo_dir = raw if raw.is_absolute() else workspace / raw
    repo_dir = repo_dir.resolve()

    try:
        repo_path = repo_dir.relative_to(workspace).as_posix()
    except ValueError:
        fail(f"repository directory must be inside workspace: {repo_dir}")

    if not repo_dir.exists():
        fail(f"repository directory does not exist: {repo_dir}")
    if not repo_dir.is_dir():
        fail(f"repository path is not a directory: {repo_dir}")

    return repo_dir, repo_path, repo_dir.name


def is_non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_allowed_string(value: Any, allowed: set[str]) -> bool:
    return isinstance(value, str) and value in allowed


def normalize_profile_path(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return posixpath.normpath(value.strip())


def find_target_repo(profile: Any, repo_name: str, repo_path: str) -> tuple[dict[str, Any] | None, list[str]]:
    if not isinstance(profile, dict):
        return None, ["project-profile.yaml 根节点必须是映射（mapping）"]

    repositories = profile.get("repositories")
    if not isinstance(repositories, list):
        return None, ["project-profile.yaml 字段 repositories 必须是列表（list）"]

    normalized_repo_path = normalize_profile_path(repo_path)
    exact_matches: list[dict[str, Any]] = []
    conflicts: list[str] = []

    for index, entry in enumerate(repositories):
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        path = normalize_profile_path(entry.get("path"))
        name_matches = name == repo_name
        path_matches = path == normalized_repo_path
        if name_matches and path_matches:
            exact_matches.append(entry)
        elif name_matches or path_matches:
            conflicts.append(
                f"project-profile.yaml repositories[{index}] 与目标仓库身份冲突: "
                f"name={name}, path={entry.get('path')}"
            )

    issues = list(conflicts)
    if len(exact_matches) > 1:
        issues.append(
            f"project-profile.yaml 存在重复的目标仓库条目: name={repo_name}, path={repo_path}"
        )
    if exact_matches:
        return exact_matches[0], issues

    issue = f"project-profile.yaml 未找到精确匹配的目标仓库条目: name={repo_name}, path={repo_path}"
    issues.append(issue)
    return None, issues


def append_forbidden_fields(
    issues: list[str],
    entry: dict[str, Any],
    repo_type: str,
    fields: tuple[str, ...],
) -> None:
    forbidden = [field for field in fields if field in entry]
    if forbidden:
        issues.append(f"{repo_type} 仓库不得包含字段: {', '.join(forbidden)}")


def validate_target_repo(entry: dict[str, Any], expected_type: str) -> list[str]:
    issues: list[str] = []
    repo_type = entry.get("type")

    if not is_allowed_string(repo_type, ALLOWED_REPO_TYPES):
        issues.append(f"目标仓库 type 必须是 {sorted(ALLOWED_REPO_TYPES)} 之一")
        return issues

    if expected_type and repo_type != expected_type:
        issues.append(f"目标仓库 type={repo_type}，期望类型 {expected_type}")

    for field in ("language", "framework"):
        if not is_non_empty_string(entry.get(field)):
            issues.append(f"目标仓库 {field} 必须是非空字符串")

    if "gitnexus_index" in entry and not is_non_empty_string(entry.get("gitnexus_index")):
        issues.append("目标仓库 gitnexus_index 若填写，必须是非空字符串")

    if repo_type in {"frontend-pc", "frontend-h5"}:
        append_forbidden_fields(
            issues,
            entry,
            repo_type,
            ("center_type", "center_types", "frontend_type", "role"),
        )

    if repo_type == "backend":
        append_forbidden_fields(issues, entry, repo_type, ("center_types", "frontend_type"))
        if "center_type" in entry and not is_allowed_string(entry.get("center_type"), ALLOWED_CENTER_TYPES):
            issues.append("backend 仓库 center_type 必须是 BSV 或 PSV")
        if "role" in entry and not isinstance(entry.get("role"), str):
            issues.append("backend 仓库 role 必须是字符串")

    if repo_type == "fullstack":
        append_forbidden_fields(issues, entry, repo_type, ("center_type", "role"))
        frontend_type = entry.get("frontend_type")
        if frontend_type is not None and not is_allowed_string(frontend_type, ALLOWED_FRONTEND_TYPES):
            issues.append("fullstack 仓库 frontend_type 必须是 h5 或 pc")

        center_types = entry.get("center_types", [])
        if not isinstance(center_types, list):
            issues.append("fullstack 仓库 center_types 必须是列表（list）")
            center_types = []

        for index, center in enumerate(center_types):
            field = f"fullstack 仓库 center_types[{index}]"
            if not isinstance(center, dict):
                issues.append(f"{field} 必须是映射（mapping）")
                continue
            if not is_allowed_string(center.get("type"), ALLOWED_CENTER_TYPES):
                issues.append(f"{field}.type 必须是 BSV 或 PSV")
            if not is_non_empty_string(center.get("role")):
                issues.append(f"{field}.role 必须是非空字符串")

        component_count = len(center_types) + (1 if is_allowed_string(frontend_type, ALLOWED_FRONTEND_TYPES) else 0)
        if component_count < 2:
            issues.append("fullstack 仓库必须至少包含 2 种逻辑角色")

    if repo_type == "components":
        append_forbidden_fields(issues, entry, repo_type, ("center_type", "center_types", "frontend_type"))
        if "role" in entry and not isinstance(entry.get("role"), str):
            issues.append("components 仓库 role 必须是字符串")

    return issues


def is_independent_git_repo(repo_dir: Path) -> tuple[bool, str]:
    code, output = run_git(repo_dir, "rev-parse", "--show-toplevel")
    if code != 0:
        return False, output

    try:
        git_root = Path(output).resolve()
    except OSError as exc:
        return False, str(exc)

    if git_root != repo_dir.resolve():
        return False, f"Git 根目录为 {git_root}"
    return True, output


def has_gitnexus_index(repo_dir: Path) -> bool:
    gitnexus_dir = repo_dir / ".gitnexus"
    if not gitnexus_dir.is_dir():
        return False
    try:
        return any(gitnexus_dir.iterdir())
    except OSError:
        return False


def print_status(status: str, item: str, detail: str = "") -> None:
    suffix = f" - {detail}" if detail else ""
    print(f"  {status:<8} {item}{suffix}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check whether a repository has completed basic SDD registration.",
    )
    parser.add_argument("repo_dir", help="Repository directory, relative to workspace or absolute under it.")
    parser.add_argument("--workspace", default=".", help="Workspace root. Defaults to current directory.")
    parser.add_argument("--repo-name", default="", help="Expected repository name. Defaults to directory name.")
    parser.add_argument(
        "--repo-type",
        choices=sorted(ALLOWED_REPO_TYPES),
        default="",
        help="Expected repository type. When provided, it must match project-profile.yaml.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return 1 when basic repository registration is incomplete.",
    )
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    if not workspace.is_dir():
        fail(f"workspace is not a directory: {workspace}")

    repo_dir, repo_path, default_repo_name = normalize_repo(workspace, args.repo_dir)
    repo_name = args.repo_name or default_repo_name
    if not is_non_empty_string(repo_name):
        fail("repository name must be a non-empty string")
    findings: list[str] = []

    print("# SDD Repository Registration Check")
    print(f"workspace: {workspace}")
    print(f"repo_path: {repo_path}")
    print(f"repo_name: {repo_name}")
    if args.repo_type:
        print(f"repo_type: {args.repo_type}")
    print()

    print("## Repository Preconditions")
    git_ok, git_detail = is_independent_git_repo(repo_dir)
    if git_ok:
        print_status("OK", "independent git repository")
    else:
        finding = "目标目录不是独立 Git 仓库根目录"
        findings.append(finding)
        print_status("MISSING", "独立 Git 仓库根目录", git_detail)

    if has_gitnexus_index(repo_dir):
        print_status("OK", "GitNexus index")
    else:
        finding = "GitNexus index 不存在或为空"
        findings.append(finding)
        print_status("MISSING", "GitNexus index")
    print()

    print("## Required YAML Files")
    loaded_yaml: dict[str, Any] = {}
    for relative_path in REQUIRED_YAML_FILES:
        path = workspace / relative_path
        if not path.is_file():
            finding = f"{relative_path} 不存在"
            findings.append(finding)
            print_status("MISSING", relative_path)
            continue
        try:
            loaded_yaml[relative_path] = load_yaml_mapping(path)
        except YamlFileError as exc:
            finding = f"{relative_path}: {exc}"
            findings.append(finding)
            print_status("INVALID", relative_path, str(exc))
            continue
        print_status("OK", relative_path)
    print()

    print("## Target Repository Entry")
    profile = loaded_yaml.get("project-profile.yaml")
    if "project-profile.yaml" not in loaded_yaml:
        print_status("BLOCKED", "target repository entry", "project-profile.yaml 不可用")
    else:
        target_repo, profile_issues = find_target_repo(profile, repo_name, repo_path)
        findings.extend(profile_issues)
        if target_repo is None:
            print_status("MISSING", "target repository entry", profile_issues[-1])
        else:
            target_issues = validate_target_repo(target_repo, args.repo_type)
            findings.extend(target_issues)
            entry_issues = profile_issues + target_issues
            if entry_issues:
                print_status("INVALID", "target repository entry")
                for issue in entry_issues:
                    print(f"    - {issue}")
            else:
                print_status("OK", "target repository entry", f"type={target_repo['type']}")
    print()

    if findings:
        print(f"RESULT: incomplete ({len(findings)} finding(s))")
        for finding in findings:
            print(f"  - {finding}")
        return 1 if args.strict else 0

    print("RESULT: complete")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
