from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import audit_sdd_repo_addition as audit


SCRIPT = Path(audit.__file__).resolve()


def run_cli(workspace: Path, repo_path: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            repo_path,
            "--workspace",
            str(workspace),
            *args,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def write_yaml_files(
    workspace: Path,
    profile: str,
    openspec: str = "rules: {}\n",
    context_index: str = "entries: []\n",
) -> None:
    (workspace / "project-profile.yaml").write_text(profile, encoding="utf-8")
    (workspace / "openspec").mkdir(exist_ok=True)
    (workspace / "openspec" / "config.yaml").write_text(openspec, encoding="utf-8")
    (workspace / ".ai-sdd" / "context").mkdir(parents=True, exist_ok=True)
    (workspace / ".ai-sdd" / "context" / "context-index.yaml").write_text(
        context_index,
        encoding="utf-8",
    )


def initialize_repo(repo: Path) -> None:
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    gitnexus = repo / ".gitnexus"
    gitnexus.mkdir()
    (gitnexus / "index.marker").write_text("indexed\n", encoding="utf-8")


def complete_workspace(tmp_path: Path, repo_entry: str) -> Path:
    repo = tmp_path / "repo-a"
    repo.mkdir()
    initialize_repo(repo)
    write_yaml_files(tmp_path, f"repositories:\n{repo_entry}")
    return repo


def test_normalize_repo_rejects_directory_outside_workspace(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()

    with pytest.raises(SystemExit) as exc:
        audit.normalize_repo(workspace, str(outside))

    assert exc.value.code == 2


def test_load_yaml_rejects_invalid_yaml(tmp_path: Path) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text("rules: [\n", encoding="utf-8")

    with pytest.raises(audit.YamlFileError, match="YAML 语法错误"):
        audit.load_yaml(path)


@pytest.mark.parametrize("content", ["", "# comment only\n", "[]\n", "plain text\n"])
def test_load_yaml_mapping_rejects_non_mapping_root(tmp_path: Path, content: str) -> None:
    path = tmp_path / "invalid-root.yaml"
    path.write_text(content, encoding="utf-8")

    with pytest.raises(audit.YamlFileError, match="根节点必须是映射"):
        audit.load_yaml_mapping(path)


def test_validate_target_repo_accepts_supported_types() -> None:
    valid_entries = [
        {
            "name": "repo-a",
            "path": "repo-a",
            "type": "frontend-pc",
            "language": "javascript",
            "framework": "Vue",
        },
        {
            "name": "repo-a",
            "path": "repo-a",
            "type": "frontend-h5",
            "language": "javascript",
            "framework": "Vue",
        },
        {
            "name": "repo-a",
            "path": "repo-a",
            "type": "backend",
            "language": "java",
            "framework": "Spring Boot",
        },
        {
            "name": "repo-a",
            "path": "repo-a",
            "type": "fullstack",
            "language": "java",
            "framework": "Spring Boot",
            "frontend_type": "h5",
            "center_types": [{"type": "PSV", "role": "page service"}],
        },
        {
            "name": "repo-a",
            "path": "repo-a",
            "type": "components",
            "language": "javascript",
            "framework": "Vue",
        },
    ]

    for entry in valid_entries:
        assert audit.validate_target_repo(entry, "") == []


@pytest.mark.parametrize(
    ("entry", "expected"),
    [
        ({"name": "repo-a", "path": "repo-a"}, "type"),
        ({"name": "repo-a", "path": "repo-a", "type": "other"}, "type"),
        ({"name": "repo-a", "path": "repo-a", "type": []}, "type"),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "backend",
                "language": "java",
                "framework": "Spring Boot",
                "center_type": "OTHER",
            },
            "center_type",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "backend",
                "language": "java",
                "framework": "Spring Boot",
                "center_type": [],
            },
            "center_type",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "backend",
                "language": "java",
                "framework": "Spring Boot",
                "role": ["service"],
            },
            "role",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "fullstack",
                "language": "java",
                "framework": "Spring Boot",
                "frontend_type": "h5",
                "center_types": [],
            },
            "至少包含 2 种",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "fullstack",
                "language": "java",
                "framework": "Spring Boot",
                "frontend_type": [],
                "center_types": [{"type": "PSV", "role": "page service"}],
            },
            "frontend_type",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "fullstack",
                "language": "java",
                "framework": "Spring Boot",
                "center_types": [
                    {"type": [], "role": "page service"},
                    {"type": "BSV", "role": "business service"},
                ],
            },
            ".type",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "components",
                "language": "javascript",
                "framework": "Vue",
                "center_type": "BSV",
            },
            "不得包含",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "components",
                "language": "javascript",
                "framework": "Vue",
                "role": ["shared UI"],
            },
            "role",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "frontend-h5",
                "language": "javascript",
                "framework": "Vue",
                "gitnexus_index": "",
            },
            "gitnexus_index",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "frontend-h5",
                "language": "javascript",
                "framework": "Vue",
                "gitnexus_index": ["repo-a"],
            },
            "gitnexus_index",
        ),
        (
            {"name": "repo-a", "path": "repo-a", "type": "frontend-h5"},
            "language",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "frontend-h5",
                "language": "javascript",
                "framework": "Vue",
                "center_type": "BSV",
            },
            "不得包含",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "backend",
                "language": "java",
                "framework": "Spring Boot",
                "center_type": "BSV",
                "role": "service",
                "frontend_type": "h5",
            },
            "不得包含",
        ),
        (
            {
                "name": "repo-a",
                "path": "repo-a",
                "type": "fullstack",
                "language": "java",
                "framework": "Spring Boot",
                "frontend_type": "h5",
                "center_types": [{"type": "PSV", "role": "page service"}],
                "center_type": "BSV",
            },
            "不得包含",
        ),
    ],
)
def test_validate_target_repo_rejects_invalid_type_fields(entry: dict, expected: str) -> None:
    assert expected in " ".join(audit.validate_target_repo(entry, ""))


def test_validate_target_repo_checks_expected_repo_type() -> None:
    entry = {
        "name": "repo-a",
        "path": "repo-a",
        "type": "frontend-h5",
        "language": "javascript",
        "framework": "Vue",
    }

    assert audit.validate_target_repo(entry, "frontend-h5") == []
    assert "期望类型 backend" in " ".join(audit.validate_target_repo(entry, "backend"))


def test_find_target_repo_normalizes_relative_profile_path() -> None:
    profile = {
        "repositories": [
            {
                "name": "repo-a",
                "path": "./group/../repo-a//",
                "type": "frontend-h5",
            },
        ],
    }

    target, issues = audit.find_target_repo(profile, "repo-a", "repo-a")

    assert target is profile["repositories"][0]
    assert issues == []


def test_cli_non_strict_reports_incomplete_registration_but_returns_zero(tmp_path: Path) -> None:
    repo = tmp_path / "repo-a"
    repo.mkdir()

    result = run_cli(tmp_path, "repo-a")

    assert result.returncode == 0
    assert "MISSING  独立 Git 仓库根目录" in result.stdout
    assert "MISSING  GitNexus index" in result.stdout
    assert "MISSING  project-profile.yaml" in result.stdout


def test_cli_rejects_blank_repo_name(tmp_path: Path) -> None:
    repo = tmp_path / "repo-a"
    repo.mkdir()

    result = run_cli(tmp_path, "repo-a", "--repo-name", "   ")

    assert result.returncode == 2
    assert "repository name must be a non-empty string" in result.stderr


def test_cli_strict_passes_for_complete_basic_registration(tmp_path: Path) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: backend\n"
        "    language: java\n"
        "    framework: Spring Boot\n"
        "    center_type: BSV\n"
        "    role: order service\n",
    )

    result = run_cli(tmp_path, "repo-a", "--repo-type", "backend", "--strict")

    assert result.returncode == 0
    assert "RESULT: complete" in result.stdout


def test_cli_strict_rejects_missing_or_wrong_target_repo_entry(tmp_path: Path) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: another-path\n"
        "    type: frontend-h5\n",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "target repository entry" in result.stdout


def test_cli_strict_rejects_invalid_target_repo_type_fields(tmp_path: Path) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: backend\n",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "language" in result.stdout
    assert "framework" in result.stdout


@pytest.mark.parametrize(
    ("relative_path", "content"),
    [
        ("project-profile.yaml", "repositories: [\n"),
        ("openspec/config.yaml", "rules: [\n"),
        (".ai-sdd/context/context-index.yaml", "entries: [\n"),
    ],
)
def test_cli_strict_rejects_invalid_required_yaml(
    tmp_path: Path,
    relative_path: str,
    content: str,
) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n",
    )
    (tmp_path / relative_path).write_text(content, encoding="utf-8")

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert relative_path in result.stdout
    assert "YAML 语法错误" in result.stdout


def test_cli_does_not_scan_non_yaml_files(tmp_path: Path) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n",
    )
    skill = tmp_path / ".claude" / "skills" / "example" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text('repo: "hard-coded-repo"\n', encoding="utf-8")

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 0
    assert "SKILL.md" not in result.stdout


def test_cli_strict_rejects_missing_repository_preconditions(tmp_path: Path) -> None:
    repo = tmp_path / "repo-a"
    repo.mkdir()
    write_yaml_files(
        tmp_path,
        "repositories:\n"
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "git repository" in result.stdout
    assert "GitNexus index" in result.stdout


def test_cli_strict_rejects_parent_git_repository(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    repo = tmp_path / "repo-a"
    repo.mkdir()
    gitnexus = repo / ".gitnexus"
    gitnexus.mkdir()
    (gitnexus / "index.marker").write_text("indexed\n", encoding="utf-8")
    write_yaml_files(
        tmp_path,
        "repositories:\n"
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "独立 Git 仓库根目录" in result.stdout


def test_cli_strict_rejects_empty_gitnexus_directory(tmp_path: Path) -> None:
    repo = tmp_path / "repo-a"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".gitnexus").mkdir()
    write_yaml_files(
        tmp_path,
        "repositories:\n"
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "GitNexus index" in result.stdout


@pytest.mark.parametrize(
    "extra_entry",
    [
        "  - name: repo-a\n    path: repo-a\n    type: frontend-h5\n",
        "  - name: repo-a\n    path: repo-b\n    type: frontend-h5\n",
        "  - name: repo-b\n    path: repo-a\n    type: frontend-h5\n",
    ],
)
def test_cli_strict_rejects_duplicate_or_conflicting_repo_entries(
    tmp_path: Path,
    extra_entry: str,
) -> None:
    complete_workspace(
        tmp_path,
        "  - name: repo-a\n"
        "    path: repo-a\n"
        "    type: frontend-h5\n"
        "    language: javascript\n"
        "    framework: Vue\n"
        f"{extra_entry}",
    )

    result = run_cli(tmp_path, "repo-a", "--strict")

    assert result.returncode == 1
    assert "冲突" in result.stdout or "重复" in result.stdout
