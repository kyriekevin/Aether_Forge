"""Offline guardrail and installer tests for Aether Forge."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
VALIDATOR = REPO_ROOT / "scripts" / "validate_repo.py"
INSTALL = REPO_ROOT / "scripts" / "install.sh"
SYNC = REPO_ROOT / "scripts" / "sync-upstream.sh"

IGNORE = shutil.ignore_patterns(
    ".git", "__pycache__", "*.pyc", ".scratch", ".cache", ".DS_Store", ".enabled-heavy", ".last-profile"
)


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, env=env)


def snapshot(root: Path) -> list[tuple[str, str, str]]:
    items: list[tuple[str, str, str]] = []
    if not root.exists():
        return items
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if path.is_symlink():
            items.append((rel, "link", os.readlink(path)))
        elif path.is_dir():
            items.append((rel, "dir", ""))
        else:
            items.append((rel, "file", str(path.stat().st_size)))
    return items


class RepoStateTest(unittest.TestCase):
    """Preserve repo-root state files that install.sh may write during tests."""

    def setUp(self) -> None:
        self._saved: dict[str, bytes | None] = {}
        for name in (".last-profile", ".enabled-heavy"):
            path = REPO_ROOT / name
            self._saved[name] = path.read_bytes() if path.exists() else None

    def tearDown(self) -> None:
        for name, content in self._saved.items():
            path = REPO_ROOT / name
            if content is None:
                if path.exists():
                    path.unlink()
            else:
                path.write_bytes(content)


class ValidateRepoTest(RepoStateTest):
    def copy_repo(self, target: Path) -> Path:
        dest = target / "repo"
        shutil.copytree(REPO_ROOT, dest, ignore=IGNORE)
        return dest

    def assert_rejected(self, mutate, expected: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.copy_repo(Path(tmp))
            mutate(repo)
            result = run([PYTHON, "-B", str(repo / "scripts" / "validate_repo.py")])
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn(expected, output)

    def test_validate_repo_passes(self) -> None:
        result = run([PYTHON, "-B", str(VALIDATOR)])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("8/8 checks passed", result.stdout)

    def test_rejects_missing_frontmatter(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "core" / "bro" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("---\n", "", 1), encoding="utf-8")

        self.assert_rejected(mutate, "missing YAML frontmatter")

    def test_rejects_name_directory_mismatch(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "core" / "bro" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("name: bro", "name: not-bro", 1), encoding="utf-8")

        self.assert_rejected(mutate, "!= directory")

    def test_rejects_core_missing_disable_invocation(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "core" / "tdd" / "SKILL.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace("disable-model-invocation: true\n", "", 1), encoding="utf-8"
            )

        self.assert_rejected(mutate, "user-invoked only")

    def test_rejects_core_openai_without_implicit_lock(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "core" / "review" / "agents" / "openai.yaml"
            path.write_text('interface:\n  display_name: "Review"\n  short_description: "x"\n', encoding="utf-8")

        self.assert_rejected(mutate, "must not be implicitly invocable")

    def test_rejects_base_over_45_lines(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "base" / "ai-principles" / "SKILL.md"
            padding = "\n".join(f"line {index}" for index in range(20))
            path.write_text(path.read_text(encoding="utf-8") + "\n" + padding + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "cap 45")

    def test_rejects_base_disable_invocation(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "base" / "eng-principles" / "SKILL.md"
            path.write_text(
                path.read_text(encoding="utf-8").replace(
                    "name: eng-principles\n", "name: eng-principles\ndisable-model-invocation: true\n", 1
                ),
                encoding="utf-8",
            )

        self.assert_rejected(mutate, "must stay model-invocable")

    def test_rejects_broken_relative_link(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "README.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n[missing](docs/does-not-exist.md)\n", encoding="utf-8")

        self.assert_rejected(mutate, "broken relative link")

    def test_rejects_privacy_leak(self) -> None:
        def mutate(repo: Path) -> None:
            leak = "/" + "Us" + "ers/" + "alice/secret"
            path = repo / "GLOSSARY.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + leak + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "personal or machine-specific value")

    def test_rejects_invalid_upstream_id(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "upstream" / "sources.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data[0]["id"] = "../" + "bad"
            path.write_text(json.dumps(data), encoding="utf-8")

        self.assert_rejected(mutate, "invalid source id")

    def test_rejects_flow_style_frontmatter(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "core" / "bro" / "SKILL.md"
            text = path.read_text(encoding="utf-8").replace("name: bro\n", "name: bro\ntags: [a, b]\n", 1)
            path.write_text(text, encoding="utf-8")

        self.assert_rejected(mutate, "flow-style")

    def test_rejects_local_username_leak(self) -> None:
        spec = importlib.util.spec_from_file_location("validate_repo_probe", REPO_ROOT / "scripts" / "validate_repo.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        tokens = module.identity_tokens()
        if not tokens:
            self.skipTest("local identity is a generic CI account")
        leak = tokens[0]

        def mutate(repo: Path) -> None:
            path = repo / "GLOSSARY.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + leak + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "personal or machine-specific value")

    def test_rejects_upstream_lock_in(self) -> None:
        def mutate(repo: Path) -> None:
            token = "setup-matt-pocock-" + "skills"
            path = repo / "skills" / "core" / "reframe" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + token + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "harness-coupled upstream token")

    def test_rejects_ai_slop(self) -> None:
        def mutate(repo: Path) -> None:
            phrase = "赋" + "能业务"
            path = repo / "upstream" / "README.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + phrase + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "AI slop phrase")

    def test_rejects_non_noreply_commit_email(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.copy_repo(Path(tmp))
            bad_email = "notnoreply" + "@" + "example.com"
            run(["git", "init", "-b", "main"], cwd=repo)
            run(["git", "config", "user.name", "Tester"], cwd=repo)
            run(["git", "config", "user.email", bad_email], cwd=repo)
            run(["git", "add", "-A"], cwd=repo)
            commit = run(["git", "commit", "-m", "test: seed"], cwd=repo)
            self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)
            result = run([PYTHON, "-B", str(repo / "scripts" / "validate_repo.py")])
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("no-reply", output)
            self.assertIn("***@example.com", output)
            self.assertNotIn(bad_email, output)


class InstallerTest(RepoStateTest):
    def make_home(self, tmp: Path) -> Path:
        home = tmp / "home"
        home.mkdir()
        return home

    def install(self, home: Path, *args: str, state_dir: Path | None = None) -> subprocess.CompletedProcess[str]:
        env = dict(os.environ)
        env["AETHER_FORGE_STATE_DIR"] = str(state_dir or home / ".forge-state")
        return run(["bash", str(INSTALL), "--target-home", str(home), *args], env=env)

    def skill_names(self, harness: Path) -> list[str]:
        if not harness.is_dir():
            return []
        return sorted(child.name for child in harness.iterdir())

    def test_work_profile_mounts_full_kit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for harness in (
                home / ".claude" / "skills",
                home / ".agents" / "skills",
                home / ".codex" / "skills",
                home / ".gemini" / "antigravity-cli" / "skills",
            ):
                names = self.skill_names(harness)
                self.assertEqual(len(names), 12, f"{harness}: {names}")
                self.assertIn("ai-principles", names)
                self.assertIn("eng-principles", names)
                self.assertIn("forge", names)
                target = os.readlink(harness / "ai-principles")
                self.assertTrue(str(REPO_ROOT) in target, target)
            self.assertFalse((home / ".cursor" / "skills").exists())

    def test_studio_profile_keeps_companions_lean_and_migrates_legacy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            (home / ".codex").mkdir()
            (home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            legacy = tmp_path / "legacy" / ".persona" / "skills" / "ai-principles"
            legacy.mkdir(parents=True)
            agents = home / ".agents" / "skills"
            agents.mkdir(parents=True)
            (agents / "ai-principles").symlink_to(legacy)

            result = self.install(home, "--profile", "studio")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("MIGRATE", result.stdout)
            for harness in (home / ".claude" / "skills", home / ".codex" / "skills"):
                self.assertEqual(len(self.skill_names(harness)), 12, harness)
            for harness in (home / ".agents" / "skills", home / ".gemini" / "antigravity-cli" / "skills"):
                self.assertEqual(self.skill_names(harness), ["ai-principles"], harness)
                target = Path(os.readlink(harness / "ai-principles")).resolve()
                self.assertEqual(target, (REPO_ROOT / "skills" / "base" / "ai-principles").resolve())

    def test_studio_mounts_antigravity_ide_companion_lean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            result = self.install(home, "--profile", "studio")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            harness = home / ".gemini" / "antigravity" / "skills"
            self.assertEqual(self.skill_names(harness), ["ai-principles"])

    def test_dry_run_previews_hook_activation_when_target_is_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            env = dict(os.environ)
            env["HOME"] = str(home)
            env["AETHER_FORGE_STATE_DIR"] = str(home / ".forge-state")
            result = run(
                ["bash", str(INSTALL), "--target-home", str(home), "--profile", "studio", "--dry-run"],
                env=env,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("WOULD ACTIVATE HOOKS", result.stdout)

    def test_non_dry_run_activates_hooks_for_real_home(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            shutil.copytree(REPO_ROOT, repo, ignore=IGNORE)
            self.assertEqual(run(["git", "init", "-b", "main"], cwd=repo).returncode, 0)
            home = tmp_path / "home"
            home.mkdir()
            env = dict(os.environ)
            env["HOME"] = str(home)
            env["AETHER_FORGE_STATE_DIR"] = str(home / ".forge-state")
            result = run(
                ["bash", str(repo / "scripts" / "install.sh"), "--target-home", str(home), "--profile", "studio"],
                env=env,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            hooks = run(["git", "-C", str(repo), "config", "--get", "core.hooksPath"])
            self.assertEqual(hooks.stdout.strip(), ".githooks")

    def test_third_party_skills_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            harness = home / ".claude" / "skills"
            harness.mkdir(parents=True)
            ego_target = tmp_path / "ego-skills"
            ego_target.mkdir()
            (harness / "ego-browser").symlink_to(ego_target)
            (harness / "agy-subagent").mkdir()
            (harness / "agy-subagent" / "SKILL.md").write_text("third party\n", encoding="utf-8")

            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((harness / "ego-browser").is_symlink())
            self.assertEqual(Path(os.readlink(harness / "ego-browser")), ego_target)
            self.assertTrue((harness / "agy-subagent" / "SKILL.md").exists())
            self.assertIn("KEEP", result.stdout)

    def test_conflict_with_real_directory_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            harness = home / ".claude" / "skills"
            harness.mkdir(parents=True)
            (harness / "reframe").mkdir()
            (harness / "reframe" / "keep.txt").write_text("user data\n", encoding="utf-8")

            result = self.install(home, "--profile", "work")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("conflict", result.stderr)
            self.assertIn("preflight aborted", result.stderr)
            self.assertTrue((harness / "reframe" / "keep.txt").exists())
            self.assertFalse((harness / "ai-principles").exists())
            self.assertFalse((home / ".agents" / "skills").exists())

    def test_enable_disable_heavy_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            self.assertEqual(self.install(home, "--profile", "work").returncode, 0)
            harness = home / ".claude" / "skills"
            self.assertFalse((harness / "blast-radius").exists())

            state_file = home / ".forge-state" / ".enabled-heavy"
            first = self.install(home, "--enable", "blast-radius")
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            self.assertTrue((harness / "blast-radius").is_symlink())
            enabled = state_file.read_text(encoding="utf-8").split()
            self.assertEqual(enabled.count("blast-radius"), 1)

            second = self.install(home, "--enable", "blast-radius")
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            enabled = state_file.read_text(encoding="utf-8").split()
            self.assertEqual(enabled.count("blast-radius"), 1)

            disabled = self.install(home, "--disable", "blast-radius")
            self.assertEqual(disabled.returncode, 0, disabled.stdout + disabled.stderr)
            self.assertFalse((harness / "blast-radius").exists())
            self.assertNotIn("blast-radius", state_file.read_text(encoding="utf-8").split())

    def test_disable_refuses_base_and_core_skills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            self.assertEqual(self.install(home, "--profile", "work").returncode, 0)
            harness = home / ".claude" / "skills"
            for name in ("ai-principles", "reframe"):
                result = self.install(home, "--disable", name)
                self.assertNotEqual(result.returncode, 0, name)
                self.assertIn("only accepts heavy skills", result.stderr)
                self.assertTrue((harness / name).is_symlink(), name)

    def test_enable_dry_run_predicts_link_without_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            self.assertEqual(self.install(home, "--profile", "work").returncode, 0)
            harness = home / ".claude" / "skills"
            state_file = home / ".forge-state" / ".enabled-heavy"
            before = state_file.read_text(encoding="utf-8") if state_file.exists() else None

            result = self.install(home, "--profile", "work", "--enable", "blast-radius", "--dry-run")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("WOULD LINK", result.stdout)
            self.assertRegex(result.stdout, r"blast-radius")
            self.assertFalse((harness / "blast-radius").exists())
            after = state_file.read_text(encoding="utf-8") if state_file.exists() else None
            self.assertEqual(after, before)

    def test_state_dir_isolation_keeps_repo_root_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            before = (REPO_ROOT / ".last-profile").exists()
            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((home / ".forge-state" / ".last-profile").exists())
            self.assertEqual((REPO_ROOT / ".last-profile").exists(), before)

    def test_dry_run_makes_zero_modifications(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            harness = home / ".claude" / "skills"
            harness.mkdir(parents=True)
            legacy = tmp_path / "legacy" / ".persona" / "skills" / "ai-principles"
            legacy.mkdir(parents=True)
            (harness / "ai-principles").symlink_to(legacy)
            (harness / "ego-browser").symlink_to(tmp_path / "ego-target")
            before = snapshot(home)

            result = self.install(home, "--profile", "studio", "--dry-run")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("WOULD LINK", result.stdout)
            self.assertIn("WOULD MIGRATE", result.stdout)
            self.assertEqual(snapshot(home), before)
            self.assertFalse((home / ".forge-state").exists())


class SyncUpstreamTest(unittest.TestCase):
    def test_check_passes_offline(self) -> None:
        result = run(["bash", str(SYNC), "--check"])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("valid", result.stdout)

    def test_rejects_extra_arguments(self) -> None:
        result = run(["bash", str(SYNC), "--list", "extra"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("too many arguments", result.stderr)

    def test_rejects_symlink_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            shutil.copytree(REPO_ROOT, repo, ignore=IGNORE)
            path = repo / "upstream" / "sources.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data[0].update({"id": "probe", "repo": "https://example.invalid/x.git", "sparse_path": "."})
            path.write_text(json.dumps(data), encoding="utf-8")
            cache = repo / "upstream" / ".cache"
            cache.mkdir()
            (cache / "probe").symlink_to(tmp_path)
            result = run(["bash", str(repo / "scripts" / "sync-upstream.sh"), "probe"])
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("symlink", output)

    def test_check_rejects_invalid_id_in_copy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            shutil.copytree(REPO_ROOT, repo, ignore=IGNORE)
            path = repo / "upstream" / "sources.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data[0]["id"] = "../" + "bad"
            path.write_text(json.dumps(data), encoding="utf-8")
            result = run(["bash", str(repo / "scripts" / "sync-upstream.sh"), "--check"])
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("invalid id", output)


if __name__ == "__main__":
    unittest.main()
