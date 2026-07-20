from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).with_name("git_sdd.py")
SPEC = importlib.util.spec_from_file_location("git_sdd", MODULE_PATH)
assert SPEC and SPEC.loader
git_sdd = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = git_sdd
SPEC.loader.exec_module(git_sdd)


def command(cwd: Path, *args: str) -> str:
    result = subprocess.run(args, cwd=cwd, text=True, capture_output=True, check=True)
    return result.stdout.strip()


def write(path: Path, content: str = "x\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class GitSddTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.repo = Path(self.temp.name) / "repo"
        self.repo.mkdir()
        command(self.repo, "git", "init", "-b", "main")
        command(self.repo, "git", "config", "user.name", "SDD Test")
        command(self.repo, "git", "config", "user.email", "sdd@example.test")
        write(
            self.repo / "project-profile.yaml",
            "repositories:\n  - name: code-a\n    path: code-a\n    type: backend\n",
        )
        write(
            self.repo / ".gitignore",
            "code-a/\n.ai-sdd/.context-graph/\n.ai-sdd/.memory/\n"
            ".ai-sdd/artifacts/\n.ai-sdd/raw/\n.ai-sdd/requirements/\n"
            "openspec/changes/\n",
        )
        for path in (
            "AGENTS.md",
            "CLAUDE.md",
            ".mcp.json",
            ".ai-sdd/context/context-index.yaml",
            "openspec/config.yaml",
            ".github/skills/example/SKILL.md",
        ):
            write(self.repo / path)
        command(self.repo, "git", "add", ".")
        command(self.repo, "git", "commit", "-m", "initial")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def create_branch_commit(self, branch: str, path: str) -> None:
        command(self.repo, "git", "switch", "-c", branch)
        write(self.repo / path, "changed\n")
        command(self.repo, "git", "add", path)
        command(self.repo, "git", "commit", "-m", "change")

    def add_origin(self) -> Path:
        bare = Path(self.temp.name) / "origin.git"
        command(Path(self.temp.name), "git", "clone", "--bare", str(self.repo), str(bare))
        command(self.repo, "git", "remote", "add", "origin", str(bare))
        command(self.repo, "git", "fetch", "--prune", "origin")
        return bare

    def test_scope_accepts_sdd_context(self) -> None:
        self.create_branch_commit("sdd/context-update", ".ai-sdd/context/new.md")
        report = git_sdd.scope_report(self.repo, "main", "HEAD", "sdd/context-update")
        self.assertTrue(report.ok, report.errors)

    def test_scope_blocks_branch_path_mismatch(self) -> None:
        self.create_branch_commit("sdd/wrong-path", "AGENTS.md")
        report = git_sdd.scope_report(self.repo, "main", "HEAD", "sdd/wrong-path")
        self.assertFalse(report.ok)
        self.assertTrue(any("不匹配" in item for item in report.errors))

    def test_scope_blocks_cross_type_rename(self) -> None:
        command(self.repo, "git", "switch", "-c", "sdd/rename-config")
        command(
            self.repo,
            "git",
            "mv",
            "AGENTS.md",
            ".ai-sdd/context/AGENTS.md",
        )
        command(self.repo, "git", "commit", "-m", "rename")
        report = git_sdd.scope_report(
            self.repo, "main", "HEAD", "sdd/rename-config"
        )
        self.assertFalse(report.ok)
        self.assertTrue(any("AGENTS.md" in item for item in report.errors))

    def test_scope_blocks_empty_branch(self) -> None:
        command(self.repo, "git", "switch", "-c", "sdd/no-change")
        report = git_sdd.scope_report(self.repo, "main", "HEAD", "sdd/no-change")
        self.assertFalse(report.ok)
        self.assertTrue(any("没有已提交变更" in item for item in report.errors))

    def test_scope_blocks_gitlink(self) -> None:
        child = self.repo / "nested"
        child.mkdir()
        command(child, "git", "init")
        command(child, "git", "config", "user.name", "Nested")
        command(child, "git", "config", "user.email", "nested@example.test")
        write(child / "README.md")
        command(child, "git", "add", "README.md")
        command(child, "git", "commit", "-m", "nested")
        command(self.repo, "git", "switch", "-c", "config/gitlink")
        command(self.repo, "git", "add", "nested")
        command(self.repo, "git", "commit", "-m", "gitlink")
        report = git_sdd.scope_report(self.repo, "main", "HEAD", "config/gitlink")
        self.assertFalse(report.ok)
        self.assertTrue(any("gitlink" in item for item in report.errors))

    def test_scope_accepts_github_config_on_config_branch(self) -> None:
        self.create_branch_commit(
            "config/github-instructions", ".github/copilot-instructions.md"
        )
        report = git_sdd.scope_report(
            self.repo, "main", "HEAD", "config/github-instructions"
        )
        self.assertTrue(report.ok, report.errors)

    def test_guest_clone_validates_governance_assets(self) -> None:
        bare = Path(self.temp.name) / "remote.git"
        command(Path(self.temp.name), "git", "clone", "--bare", str(self.repo), str(bare))
        destination = Path(self.temp.name) / "guest"
        args = Namespace(url=str(bare), destination=str(destination), apply=True)
        self.assertEqual(git_sdd.cmd_guest_clone(args), 0)
        self.assertTrue((destination / ".github/skills").is_dir())
        self.assertFalse((destination / "code-a").exists())

    def test_init_skips_ignored_top_level_file(self) -> None:
        init_root = Path(self.temp.name) / "init"
        init_root.mkdir()
        code = init_root / "code-b"
        code.mkdir()
        command(code, "git", "init")
        write(init_root / ".DS_Store")
        write(init_root / "AGENTS.md")
        write(init_root / ".gitignore", ".DS_Store\n")
        write(
            init_root / "project-profile.yaml",
            "repositories:\n  - name: code-b\n    path: code-b\n    type: backend\n",
        )
        args = Namespace(
            repo=str(init_root),
            business_repo=[],
            include_requirements=False,
            include_changes=False,
            apply=True,
        )
        self.assertEqual(git_sdd.cmd_init(args), 0)
        staged = command(init_root, "git", "diff", "--cached", "--name-only")
        self.assertIn("AGENTS.md", staged)
        self.assertNotIn(".DS_Store", staged)
        self.assertNotIn("code-b", staged)

    def test_invalid_profile_fails_closed(self) -> None:
        write(self.repo / "project-profile.yaml", "repositories: invalid\n")
        with self.assertRaises(git_sdd.GovernanceError):
            git_sdd.load_business_repos(self.repo)

    def test_init_audit_blocks_tracked_excluded_path(self) -> None:
        write(self.repo / ".ai-sdd/raw/should-not-track.md")
        command(
            self.repo,
            "git",
            "add",
            "-f",
            ".ai-sdd/raw/should-not-track.md",
        )
        command(self.repo, "git", "commit", "-m", "force excluded path")
        violations = git_sdd.audit_tracked_scope(
            self.repo,
            git_sdd.load_business_repos(self.repo),
            include_requirements=False,
            include_changes=False,
        )
        self.assertTrue(any("固定排除目录" in item for item in violations))

    def test_pr_material_contains_scope_and_rollback(self) -> None:
        self.create_branch_commit("sdd/context-update", ".ai-sdd/context/new.md")
        report = git_sdd.scope_report(self.repo, "main", "HEAD", "sdd/context-update")
        title, body = git_sdd.pr_material(report)
        self.assertEqual(title, "docs: context update")
        self.assertIn(".ai-sdd/context/new.md", body)
        self.assertIn("git revert -m 1", body)

    def test_pr_pack_blocks_dirty_worktree(self) -> None:
        self.create_branch_commit("sdd/context-update", ".ai-sdd/context/new.md")
        write(self.repo / ".ai-sdd/context/uncommitted.md")
        args = Namespace(
            repo=str(self.repo),
            base="origin/main",
            remote="origin",
            main="main",
            title=None,
            output=None,
            create=False,
        )
        with self.assertRaises(git_sdd.GovernanceError):
            git_sdd.cmd_pr_pack(args)

    def test_pr_pack_succeeds_when_branch_is_clean_and_pushed(self) -> None:
        self.add_origin()
        self.create_branch_commit("sdd/context-update", ".ai-sdd/context/new.md")
        command(self.repo, "git", "push", "-u", "origin", "sdd/context-update")
        args = Namespace(
            repo=str(self.repo),
            base="origin/main",
            remote="origin",
            main="main",
            title=None,
            output=None,
            create=False,
        )
        self.assertEqual(git_sdd.cmd_pr_pack(args), 0)

    def test_mixed_openspec_and_sdd_commit_infers_openspec(self) -> None:
        write(self.repo / "openspec/specs/new.md")
        write(self.repo / ".ai-sdd/context/new.md")
        command(
            self.repo,
            "git",
            "add",
            "openspec/specs/new.md",
            ".ai-sdd/context/new.md",
        )
        command(self.repo, "git", "commit", "-m", "mixed change")
        commit = command(self.repo, "git", "rev-parse", "HEAD")
        self.assertEqual(git_sdd.infer_change_type(self.repo, commit), "openspec")

    @mock.patch.object(git_sdd, "require_admin_permission")
    def test_merge_requires_approved_review(self, _admin: mock.Mock) -> None:
        args = Namespace(
            repo=str(self.repo),
            number=1,
            remote="origin",
            main="main",
            confirm=True,
            allow_unapproved=False,
        )
        data = {
            "state": "OPEN",
            "mergeable": "MERGEABLE",
            "reviewDecision": "REVIEW_REQUIRED",
        }
        with mock.patch.object(git_sdd, "gh_pr", return_value=data):
            with self.assertRaises(git_sdd.GovernanceError):
                git_sdd.cmd_merge(args)

    def test_review_and_merge_require_admin_permission(self) -> None:
        completed = subprocess.CompletedProcess([], 0, "WRITE\n", "")
        with mock.patch.object(git_sdd, "run", return_value=completed):
            with self.assertRaises(git_sdd.GovernanceError):
                git_sdd.require_admin_permission(self.repo)

    @mock.patch.object(git_sdd, "require_admin_permission")
    def test_merge_blocks_failed_scope_report(self, _admin: mock.Mock) -> None:
        args = Namespace(
            repo=str(self.repo),
            number=1,
            remote="origin",
            main="main",
            confirm=True,
            allow_unapproved=False,
        )
        data = {
            "state": "OPEN",
            "mergeable": "MERGEABLE",
            "reviewDecision": "APPROVED",
            "headRefOid": "deadbeef",
        }
        report = git_sdd.ScopeReport(
            "sdd/bad", "sdd", "origin/main", "origin/sdd/bad", [], ["bad"], []
        )
        with mock.patch.object(git_sdd, "gh_pr", return_value=data):
            with mock.patch.object(git_sdd, "validate_pr_scope", return_value=report):
                with self.assertRaises(git_sdd.GovernanceError):
                    git_sdd.cmd_merge(args)

    @mock.patch.object(git_sdd, "require_admin_permission")
    def test_merge_locks_verified_head(self, _admin: mock.Mock) -> None:
        args = Namespace(
            repo=str(self.repo),
            number=1,
            remote="origin",
            main="main",
            confirm=True,
            allow_unapproved=False,
        )
        data = {
            "state": "OPEN",
            "mergeable": "MERGEABLE",
            "reviewDecision": "APPROVED",
            "headRefOid": "abc123",
        }
        report = git_sdd.ScopeReport(
            "sdd/good",
            "sdd",
            "origin/main",
            "origin/sdd/good",
            [("A", ".ai-sdd/context/new.md")],
            [],
            [],
        )
        completed = subprocess.CompletedProcess([], 0, "", "")
        with mock.patch.object(git_sdd, "require_clean"):
            with mock.patch.object(git_sdd, "gh_pr", side_effect=[data, data]):
                with mock.patch.object(git_sdd, "validate_pr_scope", return_value=report):
                    with mock.patch.object(git_sdd, "current_branch", return_value="main"):
                        with mock.patch.object(git_sdd, "git", return_value="final"):
                            with mock.patch.object(git_sdd, "run", return_value=completed) as runner:
                                self.assertEqual(git_sdd.cmd_merge(args), 0)
        merge_args = next(
            call.args[0]
            for call in runner.call_args_list
            if call.args[0][:3] == ("gh", "pr", "merge")
        )
        self.assertIn("--match-head-commit", merge_args)
        self.assertIn("abc123", merge_args)

    def test_fetch_remote_refreshes_tracking_branch(self) -> None:
        bare = self.add_origin()
        updater = Path(self.temp.name) / "updater"
        command(Path(self.temp.name), "git", "clone", str(bare), str(updater))
        command(updater, "git", "config", "user.name", "Updater")
        command(updater, "git", "config", "user.email", "updater@example.test")
        write(updater / "AGENTS.md", "remote update\n")
        command(updater, "git", "add", "AGENTS.md")
        command(updater, "git", "commit", "-m", "remote update")
        command(updater, "git", "push", "origin", "main")
        old_remote = command(self.repo, "git", "rev-parse", "origin/main")
        git_sdd.fetch_remote(self.repo, "origin")
        new_remote = command(self.repo, "git", "rev-parse", "origin/main")
        self.assertNotEqual(old_remote, new_remote)

    def test_branch_requires_current_main_to_match_remote(self) -> None:
        bare = self.add_origin()
        updater = Path(self.temp.name) / "branch-updater"
        command(Path(self.temp.name), "git", "clone", str(bare), str(updater))
        command(updater, "git", "config", "user.name", "Updater")
        command(updater, "git", "config", "user.email", "updater@example.test")
        write(updater / "AGENTS.md", "remote update\n")
        command(updater, "git", "add", "AGENTS.md")
        command(updater, "git", "commit", "-m", "remote update")
        command(updater, "git", "push", "origin", "main")
        args = Namespace(
            repo=str(self.repo),
            type="sdd",
            topic="stale-main",
            remote="origin",
            main="main",
            sync=False,
        )
        with self.assertRaises(git_sdd.GovernanceError):
            git_sdd.cmd_branch(args)

    def test_guest_clone_rejects_file_destination(self) -> None:
        destination = Path(self.temp.name) / "not-a-directory"
        write(destination)
        args = Namespace(url="unused", destination=str(destination), apply=True)
        with self.assertRaises(git_sdd.GovernanceError):
            git_sdd.cmd_guest_clone(args)

    def test_rollback_preview_does_not_change_branch(self) -> None:
        commit = command(self.repo, "git", "rev-parse", "HEAD")
        args = Namespace(
            repo=str(self.repo),
            commit=commit,
            type="config",
            topic="preview",
            main="main",
            apply=False,
        )
        self.assertEqual(git_sdd.cmd_rollback(args), 0)
        self.assertEqual(command(self.repo, "git", "branch", "--show-current"), "main")

    def test_rollback_apply_reverts_commit_on_synced_main(self) -> None:
        self.add_origin()
        write(self.repo / "AGENTS.md", "changed\n")
        command(self.repo, "git", "add", "AGENTS.md")
        command(self.repo, "git", "commit", "-m", "config change")
        commit = command(self.repo, "git", "rev-parse", "HEAD")
        command(self.repo, "git", "push", "origin", "main")
        args = Namespace(
            repo=str(self.repo),
            commit=commit,
            type="config",
            topic="config-change",
            remote="origin",
            main="main",
            apply=True,
        )
        self.assertEqual(git_sdd.cmd_rollback(args), 0)
        self.assertEqual(
            command(self.repo, "git", "branch", "--show-current"),
            "config/rollback-config-change",
        )


if __name__ == "__main__":
    unittest.main()
