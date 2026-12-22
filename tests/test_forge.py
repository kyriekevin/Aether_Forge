"""Offline guardrail, adapter, sync and installer tests for Aether Forge."""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
VALIDATOR = REPO_ROOT / "scripts" / "validate_repo.py"
ADAPT = REPO_ROOT / "scripts" / "adapt_upstreams.py"
INSTALL = REPO_ROOT / "scripts" / "install.sh"
SYNC = REPO_ROOT / "scripts" / "sync-upstream.sh"

DEFAULT_SKILLS = [
    "poteto-mode",
    "poteto-help",
    "sharpen",
    "bro",
    "create-verification-skill",
    "maintain-verification-skill",
    "grill-with-docs",
    "research",
    "improve-codebase-architecture",
    "to-spec",
    "to-tickets",
]
MATTPOCOCK_AUTO = {
    "tdd",
    "diagnosing-bugs",
    "code-review",
    "domain-modeling",
    "codebase-design",
    "grilling",
    "pr",
    "prototype",
    "research",
    "wizard",
    "writing-for-agents",
}
PATH_COMPAT_SENTENCE = (
    "All relative paths in this skill are relative to this file's real location: "
    "resolve symlinks first (realpath/readlink -f) before following `../`."
)
RULE_MARKER = "<!-- managed by Aether_Forge; remove with scripts/install.sh --uninstall-rules -->"
LEGACY_LINK_NAMES = (
    "forge",
    "ai-principles",
    "eng-principles",
    "tdd",
    "diagnosing-bugs",
    "code-review",
    "grilling",
    "grill-me",
    "grill",
    "review",
    "verify-skill",
)

IGNORE = shutil.ignore_patterns(
    ".git",
    "__pycache__",
    "*.pyc",
    ".scratch",
    ".cache",
    ".DS_Store",
    ".enabled-heavy",
    ".last-profile",
    ".enabled-skills",
    ".disabled-skills",
    ".all-skills",
)


def clean_env(env: dict[str, str] | None = None) -> dict[str, str]:
    """Drop inherited git hook context (GIT_DIR and friends) so temp repos stay isolated."""
    merged = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    if env:
        merged.update(env)
    return {key: value for key, value in merged.items() if not key.startswith("GIT_")}


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        env=clean_env(env),
    )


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


def file_snapshot(root: Path) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    if not root.exists():
        return result
    for path in sorted(root.rglob("*")):
        if path.is_file() and not path.is_symlink():
            result[path.relative_to(root).as_posix()] = path.read_bytes()
    return result


def write(path: Path, text: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    if executable:
        path.chmod(0o755)


def desired_skill_names() -> list[str]:
    names: list[str] = []
    for source in ("mattpocock", "pstack"):
        source_dir = REPO_ROOT / "skills" / source
        for child in sorted(source_dir.iterdir()):
            if child.is_dir() and (child / "SKILL.md").is_file():
                names.append(child.name)
    return sorted(names)


def rule_content() -> str:
    return (
        RULE_MARKER
        + "\n# Aether Forge rule\n"
        + "For engineering work in a git repo (code changes, debugging, experiments, PRs), "
        + "read the `poteto-mode` skill first and follow it.\n"
        + "Skip this for quick questions.\n"
    )


class RepoStateTest(unittest.TestCase):
    """Preserve repo-root state files that install.sh may write during tests."""

    def setUp(self) -> None:
        self._saved: dict[str, bytes | None] = {}
        for name in (".last-profile", ".enabled-heavy", ".enabled-skills", ".disabled-skills", ".all-skills"):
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
        self.assertIn("78 skills", result.stdout)

    def test_adapt_check_passes_offline_without_cache(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.copy_repo(Path(tmp))
            self.assertFalse((repo / "upstream" / ".cache").exists())
            result = run(
                [
                    PYTHON,
                    "-B",
                    str(repo / "scripts" / "adapt_upstreams.py"),
                    "--check",
                    "--repo-root",
                    str(repo),
                    "--cache-root",
                    str(repo / "upstream" / ".cache"),
                ]
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("lock hashes match", result.stdout)

    def test_no_legacy_trees_and_principles_restored(self) -> None:
        for tree in ("local", "base", "core", "heavy"):
            self.assertFalse((REPO_ROOT / "skills" / tree).exists(), tree)
        principles = sorted((REPO_ROOT / "skills" / "pstack").glob("principle-*"))
        self.assertEqual(len(principles), 24)
        for directory in principles:
            text = (directory / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("disable-model-invocation: true", text, directory.name)
            self.assertTrue((directory / "agents" / "openai.yaml").is_file(), directory.name)

    def test_trigger_flags_and_openai_match_upstream_manifest(self) -> None:
        manifest = json.loads((REPO_ROOT / "upstream" / "manifest.json").read_text(encoding="utf-8"))
        required_auto = set(manifest["sources"][0]["required_auto"])
        self.assertEqual(required_auto, MATTPOCOCK_AUTO)
        for source in ("mattpocock", "pstack"):
            for directory in sorted((REPO_ROOT / "skills" / source).iterdir()):
                if not (directory / "SKILL.md").is_file():
                    continue
                text = (directory / "SKILL.md").read_text(encoding="utf-8")
                disabled = "disable-model-invocation: true" in text
                if source == "mattpocock":
                    self.assertEqual(disabled, directory.name not in MATTPOCOCK_AUTO, directory.name)
                else:
                    self.assertTrue(disabled, directory.name)
                openai = (directory / "agents" / "openai.yaml").read_text(encoding="utf-8")
                if disabled:
                    self.assertIn("allow_implicit_invocation: false", openai, directory.name)
                else:
                    self.assertNotIn("allow_implicit_invocation: false", openai, directory.name)
        research = (REPO_ROOT / "skills" / "mattpocock" / "research" / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("disable-model-invocation", research)

    def test_relative_refs_resolve_and_have_compat_footer(self) -> None:
        checked = 0
        for path in sorted((REPO_ROOT / "skills").rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            if "../" not in text:
                continue
            checked += 1
            if path.name == "SKILL.md":
                self.assertIn(PATH_COMPAT_SENTENCE, text, f"missing compat footer: {path}")
            masked = re.sub(r"<[^>]+>", "PLACEHOLDER", text)
            for token in re.findall(r"\.\./[A-Za-z0-9_.*/-]+", masked):
                token = token.rstrip(".,;:)")
                if "PLACEHOLDER" in token or "*" in token:
                    continue
                clean = token.split("#", 1)[0]
                target = path.resolve().parent / clean
                self.assertTrue(target.exists(), f"{path}: unresolved ../ target {token} -> {target}")
        self.assertGreaterEqual(checked, 15)

    def test_rejects_missing_frontmatter(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("---\n", "", 1), encoding="utf-8")

        self.assert_rejected(mutate, "missing YAML frontmatter")

    def test_rejects_name_directory_mismatch(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("name: reframe", "name: not-reframe", 1), encoding="utf-8")

        self.assert_rejected(mutate, "!= directory")

    def test_rejects_pstack_trigger_policy_drift(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("disable-model-invocation: true\n", "", 1), encoding="utf-8")

        self.assert_rejected(mutate, "must stay user-invoked")

    def test_rejects_matt_trigger_policy_drift(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "mattpocock" / "grill-with-docs" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("disable-model-invocation: true\n", "", 1), encoding="utf-8")

        self.assert_rejected(mutate, "must keep its upstream trigger policy")

    def test_rejects_user_invoked_without_openai_lock(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "reframe" / "agents" / "openai.yaml"
            path.write_text('interface:\n  display_name: "Reframe"\n  short_description: "x"\n', encoding="utf-8")

        self.assert_rejected(mutate, "user-invoked skill must not be implicitly invocable")

    def test_rejects_auto_skill_with_implicit_lock(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "mattpocock" / "research" / "agents" / "openai.yaml"
            path.write_text(path.read_text(encoding="utf-8") + "policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")

        self.assert_rejected(mutate, "model-invocable skill must not disable implicit invocation")

    def test_rejects_required_auto_skill_disabled(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "mattpocock" / "tdd" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace("name: tdd\n", "name: tdd\ndisable-model-invocation: true\n", 1), encoding="utf-8")

        self.assert_rejected(mutate, "must stay model-invocable")

    def test_rejects_local_tree(self) -> None:
        def mutate(repo: Path) -> None:
            directory = repo / "skills" / "local" / "forge"
            directory.mkdir(parents=True)
            (directory / "SKILL.md").write_text("---\nname: forge\ndescription: Nope.\n---\n", encoding="utf-8")

        self.assert_rejected(mutate, "must not exist")

    def test_rejects_missing_realpath_footer(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "poteto-mode" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8").replace(PATH_COMPAT_SENTENCE, ""), encoding="utf-8")

        self.assert_rejected(mutate, "lacks the realpath compatibility footer")

    def test_rejects_unresolved_relative_reference(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "poteto-mode" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8") + "\nSee `../does-not-exist/SKILL.md`.\n", encoding="utf-8")

        self.assert_rejected(mutate, "unresolved relative reference")

    def test_rejects_missing_overlay_file(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "upstream" / "overlays" / "poteto-mode.append.md"
            path.unlink()

        self.assert_rejected(mutate, "overlay file")

    def test_supports_multiline_description(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self.copy_repo(Path(tmp))
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
            for index, line in enumerate(lines):
                if line.startswith("description:"):
                    lines[index] = "description: >-\n  Multiline description one.\n  Multiline description two.\n"
                    break
            path.write_text("".join(lines), encoding="utf-8")
            result = run([PYTHON, "-B", str(repo / "scripts" / "validate_repo.py")])
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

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

    def test_rejects_invalid_manifest_policy(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "upstream" / "manifest.json"
            data = json.loads(path.read_text(encoding="utf-8"))
            data["sources"][0]["policy"] = "surprise"
            path.write_text(json.dumps(data), encoding="utf-8")

        self.assert_rejected(mutate, "unknown adaptation policy")

    def test_rejects_flow_style_frontmatter(self) -> None:
        def mutate(repo: Path) -> None:
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            text = path.read_text(encoding="utf-8").replace("name: reframe\n", "name: reframe\ntags: [a, b]\n", 1)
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
            token = "pstack-models." + "mdc"
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
            path.write_text(path.read_text(encoding="utf-8") + "\n" + token + "\n", encoding="utf-8")

        self.assert_rejected(mutate, "harness-coupled upstream token")

    def test_rejects_cursor_model_lock(self) -> None:
        def mutate(repo: Path) -> None:
            token = "claude-opus-5-" + "5"
            path = repo / "skills" / "pstack" / "reframe" / "SKILL.md"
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
            commit = run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-m", "test: seed"], cwd=repo)
            self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)
            result = run([PYTHON, "-B", str(repo / "scripts" / "validate_repo.py")])
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("no-reply", output)
            self.assertIn("***@example.com", output)
            self.assertNotIn(bad_email, output)


class AdaptUpstreamsFixtureTest(unittest.TestCase):
    """Exercise adapt_upstreams.py deterministically against a small temp fixture."""

    def make_fixture(self, tmp: Path) -> tuple[Path, Path]:
        repo = tmp / "fixture-repo"
        cache = tmp / "fixture-cache"
        manifest = {
            "version": 1,
            "generated_roots": ["skills/mattpocock", "skills/pstack"],
            "overlays": {
                "poteto-mode": "upstream/overlays/poteto-mode.append.md",
                "to-spec": "upstream/overlays/to-spec-append.md",
            },
            "sources": [
                {
                    "id": "mattpocock",
                    "root": "skills",
                    "from_dirs": ["engineering"],
                    "skip": ["ask-matt"],
                    "rename": {"teach": "teach-me"},
                    "required_auto": ["tdd", "helper"],
                    "policy": "lossless",
                },
                {
                    "id": "pstack",
                    "root": "pstack/skills",
                    "from_dirs": ["."],
                    "skip": ["skip-me"],
                    "rename": {"tdd": "tdd-bugfix"},
                    "principle_prefix": "principle-",
                    "principles": ["principle-a", "principle-b"],
                    "drop_paths": ["scripts/watch-pr"],
                    "file_renames": {"references/bugbot-triage.md": "references/review-bot-triage.md"},
                    "openai_display_names": {"tdd-bugfix": "TDD Bugfix"},
                    "policy": "neutralize",
                },
            ],
        }
        write(repo / "upstream" / "manifest.json", json.dumps(manifest))
        write(
            repo / "upstream" / "overlays" / "poteto-mode.append.md",
            "## Matt additions (fixture)\n- Read `../principle-a/SKILL.md` before picking a playbook. Use `research`.\n",
        )
        write(
            repo / "upstream" / "overlays" / "to-spec-append.md",
            "If no tracker is configured, use local files under `.scratch/<feature-slug>/`.\n",
        )
        mroot = cache / "mattpocock" / "skills" / "engineering"
        write(mroot / "tdd" / "SKILL.md", "---\nname: tdd\ndescription: Drive tests.\n---\n\nCall the Skill tool with \"helper\".\n")
        write(
            mroot / "tdd" / "agents" / "openai.yaml",
            'interface:\n  display_name: "TDD"\n  short_description: "Red green"\n',
        )
        write(mroot / "tdd" / "tests.md", "Tests notes\n")
        write(mroot / "helper" / "SKILL.md", "---\nname: helper\ndescription: Helper skill.\n---\n\nHelper body.\n")
        write(
            mroot / "teach" / "SKILL.md",
            "---\nname: teach\ndescription: Teach user.\ndisable-model-invocation: true\n---\n\nRun /teach here.\n",
        )
        write(
            mroot / "teach" / "agents" / "openai.yaml",
            'interface:\n  display_name: "Teach"\n  short_description: "Teach"\npolicy:\n  allow_implicit_invocation: false\n',
        )
        write(
            mroot / "to-spec" / "SKILL.md",
            "---\nname: to-spec\ndescription: Spec it.\ndisable-model-invocation: true\n---\n\nSpec body.\n",
        )
        write(mroot / "ask-matt" / "SKILL.md", "---\nname: ask-matt\ndescription: Skip me.\n---\n")
        proot = cache / "pstack" / "pstack" / "skills"
        coupled = (
            "Use `claude-opus-5-5-xhigh-fast` from `~/.cursor/rules/pstack-models.mdc`.\n"
            "Triage Bugbot via `cursor-team-kit` with `poteto-agent` in `.cursor/skills/x`.\n"
            "See [skipped](../skip-me/SKILL.md) and [docs](../../docs/missing.md).\n"
        )
        write(
            proot / "tdd" / "SKILL.md",
            "---\nname: tdd\ndescription: Fix bugs test first.\nicon: crown\ndisable-model-invocation: true\n---\n\n" + coupled,
        )
        write(
            proot / "poteto-mode" / "SKILL.md",
            "---\nname: poteto-mode\ndescription: Mode.\ndisable-model-invocation: true\n---\n\n"
            "Mode body. Read the leaf skill in full for any principle you apply. Each entry names when it applies. "
            "Each leaf is the **principle-<title>** skill, with the title in kebab case, hyphens kept and "
            "other punctuation dropped, unless the entry gives its name.\n",
        )
        write(proot / "poteto-mode" / "worker.md", "Worker rules.\n")
        write(
            proot / "poteto-mode" / "playbooks" / "bug-fix.md",
            "See the **tdd** skill. Triage via ../references/bugbot-triage.md and scripts/watch-pr/watch-pr.\n",
        )
        write(proot / "poteto-mode" / "references" / "bugbot-triage.md", "# Bugbot triage\n\nBugbot thread.\n")
        write(proot / "poteto-mode" / "scripts" / "watch-pr" / "watcher.ts", "Bugbot cursor-team-kit\n")
        write(
            proot / "principle-a" / "SKILL.md",
            "---\nname: principle-a\ndescription: A.\ndisable-model-invocation: true\n---\n\nPrinciple A.\n",
        )
        write(
            proot / "principle-b" / "SKILL.md",
            "---\nname: principle-b\ndescription: B.\ndisable-model-invocation: true\n---\n\nPrinciple B.\n",
        )
        write(proot / "skip-me" / "SKILL.md", "---\nname: skip-me\ndescription: Skip.\ndisable-model-invocation: true\n---\n")
        return repo, cache

    def invoke(self, repo: Path, cache: Path, *extra: str) -> subprocess.CompletedProcess[str]:
        return run(
            [
                PYTHON,
                "-B",
                str(ADAPT),
                "--repo-root",
                str(repo),
                "--cache-root",
                str(cache),
                "--manifest",
                str(repo / "upstream" / "manifest.json"),
                *extra,
            ]
        )

    def test_fixture_generation_is_idempotent_and_neutral(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo, cache = self.make_fixture(Path(tmp))
            first = self.invoke(repo, cache)
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            first_snapshot = file_snapshot(repo / "skills")
            lock_first = (repo / "upstream" / "adapt.lock.json").read_bytes()

            second = self.invoke(repo, cache)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertEqual(file_snapshot(repo / "skills"), first_snapshot)
            self.assertEqual((repo / "upstream" / "adapt.lock.json").read_bytes(), lock_first)

            matt_tdd = (repo / "skills" / "mattpocock" / "tdd" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn('Call the Skill tool with "helper".', matt_tdd)
            self.assertIn("../helper/SKILL.md", matt_tdd)
            self.assertIn(PATH_COMPAT_SENTENCE, matt_tdd)
            self.assertTrue((repo / "skills" / "mattpocock" / "tdd" / "tests.md").exists())
            tdd_yaml = (repo / "skills" / "mattpocock" / "tdd" / "agents" / "openai.yaml").read_text(encoding="utf-8")
            self.assertNotIn("allow_implicit_invocation: false", tdd_yaml)
            self.assertFalse((repo / "skills" / "mattpocock" / "ask-matt").exists())

            teach = (repo / "skills" / "mattpocock" / "teach-me" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("name: teach-me", teach)
            self.assertIn("/teach-me", teach)
            teach_yaml = (repo / "skills" / "mattpocock" / "teach-me" / "agents" / "openai.yaml").read_text(encoding="utf-8")
            self.assertIn('display_name: "Teach Me"', teach_yaml)
            self.assertIn("allow_implicit_invocation: false", teach_yaml)

            to_spec = (repo / "skills" / "mattpocock" / "to-spec" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("use local files under `.scratch/<feature-slug>/`", to_spec)
            self.assertIn("disable-model-invocation: true", to_spec)

            pstack_files = {
                path.relative_to(repo).as_posix(): path.read_text(encoding="utf-8")
                for path in (repo / "skills" / "pstack").rglob("*")
                if path.is_file()
            }
            joined = "\n".join(pstack_files.values())
            for banned in (
                "claude-opus-5-5",
                "pstack-models.mdc",
                "Bugbot",
                "bugbot",
                "cursor-team-kit",
                "poteto-agent",
                ".cursor/",
                "icon:",
            ):
                self.assertNotIn(banned, joined, banned)
            self.assertIn("tdd-bugfix", pstack_files["skills/pstack/tdd-bugfix/SKILL.md"])
            self.assertIn("the configured strong model for this role", joined)
            self.assertIn("**tdd-bugfix** skill", joined)
            self.assertIn("review-bot-triage.md", joined)
            self.assertIn("See skipped and docs.", pstack_files["skills/pstack/tdd-bugfix/SKILL.md"])
            self.assertTrue((repo / "skills" / "pstack" / "poteto-mode" / "references" / "review-bot-triage.md").exists())
            self.assertFalse((repo / "skills" / "pstack" / "poteto-mode" / "references" / "bugbot-triage.md").exists())
            self.assertFalse((repo / "skills" / "pstack" / "poteto-mode" / "scripts" / "watch-pr").exists())
            self.assertFalse((repo / "skills" / "pstack" / "skip-me").exists())
            bugfix_yaml = (repo / "skills" / "pstack" / "tdd-bugfix" / "agents" / "openai.yaml").read_text(encoding="utf-8")
            self.assertIn("allow_implicit_invocation: false", bugfix_yaml)
            self.assertIn('display_name: "TDD Bugfix"', bugfix_yaml)

            mode = (repo / "skills" / "pstack" / "poteto-mode" / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("`../principle-<title>/SKILL.md`", mode)
            self.assertIn("## Matt additions (fixture)", mode)
            self.assertIn("../principle-a/SKILL.md", mode)
            self.assertIn(PATH_COMPAT_SENTENCE, mode)
            self.assertLess(mode.index("## Matt additions (fixture)"), mode.index(PATH_COMPAT_SENTENCE))

            principle_a = (repo / "skills" / "pstack" / "principle-a" / "SKILL.md").read_text(encoding="utf-8")
            self.assertEqual(
                principle_a,
                "---\nname: principle-a\ndescription: A.\ndisable-model-invocation: true\n---\n\nPrinciple A.\n",
            )
            principle_yaml = (repo / "skills" / "pstack" / "principle-a" / "agents" / "openai.yaml").read_text(encoding="utf-8")
            self.assertIn("allow_implicit_invocation: false", principle_yaml)
            self.assertTrue((repo / "skills" / "pstack" / "principle-b" / "SKILL.md").exists())
            self.assertFalse((repo / "skills" / "local").exists())

            check = self.invoke(repo, cache, "--check")
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            target = repo / "skills" / "pstack" / "tdd-bugfix" / "SKILL.md"
            target.write_text(target.read_text(encoding="utf-8") + "\ndrift\n", encoding="utf-8")
            drift = self.invoke(repo, cache, "--check")
            output = drift.stdout + drift.stderr
            self.assertNotEqual(drift.returncode, 0, output)
            self.assertIn("drift detected", output)

            repaired = self.invoke(repo, cache)
            self.assertEqual(repaired.returncode, 0, repaired.stdout + repaired.stderr)
            offline_cache = Path(tmp) / "missing-cache"
            offline = self.invoke(repo, offline_cache, "--check")
            self.assertEqual(offline.returncode, 0, offline.stdout + offline.stderr)
            self.assertIn("offline cache absent", offline.stdout)
            target.write_text(target.read_text(encoding="utf-8") + "\ndrift\n", encoding="utf-8")
            offline_drift = self.invoke(repo, offline_cache, "--check")
            self.assertNotEqual(offline_drift.returncode, 0, offline_drift.stdout + offline_drift.stderr)
            self.assertIn("drifted from lock", offline_drift.stdout + offline_drift.stderr)

            repaired = self.invoke(repo, cache)
            self.assertEqual(repaired.returncode, 0, repaired.stdout + repaired.stderr)
            overlay = repo / "upstream" / "overlays" / "poteto-mode.append.md"
            original_overlay = overlay.read_text(encoding="utf-8")
            overlay.write_text(original_overlay + "extra line\n", encoding="utf-8")
            input_drift = self.invoke(repo, offline_cache, "--check")
            output = input_drift.stdout + input_drift.stderr
            self.assertNotEqual(input_drift.returncode, 0, output)
            self.assertIn("adapter input drifted from lock", output)
            overlay.write_text(original_overlay, encoding="utf-8")
            clean_again = self.invoke(repo, offline_cache, "--check")
            self.assertEqual(clean_again.returncode, 0, clean_again.stdout + clean_again.stderr)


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

    def harnesses(self, home: Path) -> tuple[Path, ...]:
        return (
            home / ".claude" / "skills",
            home / ".codex" / "skills",
            home / ".cursor" / "skills",
            home / ".agents" / "skills",
            home / ".gemini" / "antigravity-cli" / "skills",
            home / ".gemini" / "antigravity" / "skills",
            home / ".gemini" / "config" / "skills",
            home / ".gemini" / "skills",
        )

    def test_default_mounts_eleven_everywhere(self) -> None:
        expected = sorted(DEFAULT_SKILLS)
        self.assertEqual(len(expected), 11)
        self.assertEqual(len(desired_skill_names()), 78)
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            (home / ".codex").mkdir()
            (home / ".cursor").mkdir()
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            (home / ".gemini" / "config").mkdir(parents=True)
            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for harness in self.harnesses(home):
                names = self.skill_names(harness)
                self.assertEqual(names, expected, f"{harness}: {names}")
                target = Path(os.readlink(harness / "poteto-mode")).resolve()
                self.assertEqual(target, (REPO_ROOT / "skills" / "pstack" / "poteto-mode").resolve())
            names = self.skill_names(home / ".claude" / "skills")
            self.assertNotIn("forge", names)
            self.assertNotIn("ai-principles", names)
            self.assertNotIn("tdd", names)
            self.assertNotIn("principle-attack-the-premise", names)
            self.assertIn("research", names)
            self.assertIn("poteto-help", names)

    def test_default_without_profile_mounts_on_all_discovered(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            result = self.install(home)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            expected = sorted(DEFAULT_SKILLS)
            for harness in (
                home / ".claude" / "skills",
                home / ".codex" / "skills",
                home / ".agents" / "skills",
                home / ".gemini" / "antigravity-cli" / "skills",
                home / ".gemini" / "skills",
            ):
                self.assertEqual(self.skill_names(harness), expected, str(harness))

    def test_default_studio_profile_also_mounts_on_antigravity(self) -> None:
        expected = sorted(DEFAULT_SKILLS)
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            (home / ".codex").mkdir()
            (home / ".cursor").mkdir()
            (home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            (home / ".gemini" / "config").mkdir(parents=True)
            result = self.install(home, "--profile", "studio")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for harness in self.harnesses(home):
                self.assertEqual(self.skill_names(harness), expected, str(harness))

    def test_antigravity_three_gemini_directories_are_mounted(self) -> None:
        expected = sorted(DEFAULT_SKILLS)
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            (home / ".gemini" / "antigravity-cli").mkdir(parents=True)
            (home / ".gemini" / "antigravity").mkdir(parents=True)
            (home / ".gemini" / "config").mkdir(parents=True)
            result = self.install(home, "--profile", "studio")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for path in (
                home / ".gemini" / "antigravity-cli" / "skills",
                home / ".gemini" / "antigravity" / "skills",
                home / ".gemini" / "config" / "skills",
            ):
                self.assertEqual(self.skill_names(path), expected, str(path))

    def test_rule_file_install_and_uninstall_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            rule = home / ".claude" / "rules" / "aether-forge.md"
            result = self.install(home)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(rule.is_file())
            self.assertEqual(rule.read_text(encoding="utf-8"), rule_content())
            self.assertLessEqual(len(rule.read_text(encoding="utf-8").splitlines()), 6)
            first = snapshot(home)
            second = self.install(home)
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertEqual(snapshot(home), first)
            for line in second.stdout.splitlines():
                self.assertFalse(line.startswith(("LINK ", "MIGRATE ", "PRUNE ", "WRITE ")), line)

            dry = self.install(home, "--uninstall-rules", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("WOULD REMOVE", dry.stdout)
            self.assertEqual(snapshot(home), first)

            removed = self.install(home, "--uninstall-rules")
            self.assertEqual(removed.returncode, 0, removed.stdout + removed.stderr)
            self.assertFalse(rule.exists())
            again = self.install(home, "--uninstall-rules")
            self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
            self.assertIn("absent", again.stdout)
            self.assertFalse(rule.exists())

    def test_unmanaged_rule_file_is_a_preflight_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            rule = home / ".claude" / "rules" / "aether-forge.md"
            write(rule, "user rules\n")
            result = self.install(home)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("preflight aborted", result.stderr)
            self.assertIn("unmanaged rule file", result.stderr)
            self.assertEqual(rule.read_text(encoding="utf-8"), "user rules\n")
            self.assertFalse((home / ".claude" / "skills").exists())
            uninstall = self.install(home, "--uninstall-rules")
            self.assertNotEqual(uninstall.returncode, 0)
            self.assertIn("refusing to remove unmanaged file", uninstall.stderr)
            self.assertTrue(rule.exists())

    def test_enable_disable_persist_and_are_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            state = home / ".forge-state"
            harness = home / ".claude" / "skills"
            self.assertEqual(self.install(home, "--profile", "work").returncode, 0)
            self.assertEqual(len(self.skill_names(harness)), 11)

            enabled = self.install(home, "--profile", "work", "--enable", "arena")
            self.assertEqual(enabled.returncode, 0, enabled.stdout + enabled.stderr)
            self.assertEqual(len(self.skill_names(harness)), 12)
            self.assertEqual(
                Path(os.readlink(harness / "arena")).resolve(),
                (REPO_ROOT / "skills" / "pstack" / "arena").resolve(),
            )
            self.assertIn("arena", (state / ".enabled-skills").read_text(encoding="utf-8").split())
            after_enable = snapshot(home)
            again = self.install(home, "--profile", "work", "--enable", "arena")
            self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
            self.assertEqual(snapshot(home), after_enable)
            for line in again.stdout.splitlines():
                self.assertFalse(line.startswith(("LINK ", "MIGRATE ", "PRUNE ", "WRITE ")), line)

            disabled = self.install(home, "--profile", "work", "--disable", "arena")
            self.assertEqual(disabled.returncode, 0, disabled.stdout + disabled.stderr)
            self.assertEqual(len(self.skill_names(harness)), 11)
            self.assertFalse(os.path.lexists(harness / "arena"))
            self.assertNotIn("arena", (state / ".enabled-skills").read_text(encoding="utf-8").split())
            after_disable = snapshot(home)
            again_disabled = self.install(home, "--profile", "work", "--disable", "arena")
            self.assertEqual(again_disabled.returncode, 0, again_disabled.stdout + again_disabled.stderr)
            self.assertEqual(snapshot(home), after_disable)

            drop_default = self.install(home, "--profile", "work", "--disable", "sharpen")
            self.assertEqual(drop_default.returncode, 0, drop_default.stdout + drop_default.stderr)
            self.assertEqual(len(self.skill_names(harness)), 10)
            self.assertFalse(os.path.lexists(harness / "sharpen"))
            self.assertIn("sharpen", (state / ".disabled-skills").read_text(encoding="utf-8").split())
            restore = self.install(home, "--profile", "work", "--enable", "sharpen")
            self.assertEqual(restore.returncode, 0, restore.stdout + restore.stderr)
            self.assertEqual(len(self.skill_names(harness)), 11)
            self.assertTrue((harness / "sharpen").is_symlink())

            before_dry = snapshot(home)
            dry = self.install(home, "--profile", "work", "--enable", "arena", "--dry-run")
            self.assertEqual(dry.returncode, 0, dry.stdout + dry.stderr)
            self.assertIn("WOULD LINK", dry.stdout)
            self.assertIn("arena", dry.stdout)
            self.assertIn("WOULD WRITE", dry.stdout)
            self.assertEqual(snapshot(home), before_dry)

            unknown = self.install(home, "--profile", "work", "--enable", "no-such-skill")
            self.assertNotEqual(unknown.returncode, 0)
            self.assertIn("no such skill", unknown.stderr)

    def test_all_mounts_every_skill_and_persists(self) -> None:
        all_names = desired_skill_names()
        self.assertEqual(len(all_names), 78)
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            state = home / ".forge-state"
            harness = home / ".claude" / "skills"
            result = self.install(home, "--profile", "work", "--all")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(self.skill_names(harness), all_names)
            self.assertTrue((state / ".all-skills").exists())
            after_all = snapshot(home)
            persisted = self.install(home, "--profile", "work")
            self.assertEqual(persisted.returncode, 0, persisted.stdout + persisted.stderr)
            self.assertEqual(self.skill_names(harness), all_names)
            self.assertEqual(snapshot(home), after_all)
            for line in persisted.stdout.splitlines():
                self.assertFalse(line.startswith(("LINK ", "MIGRATE ", "PRUNE ", "WRITE ")), line)

            removed = self.install(home, "--profile", "work", "--disable", "arena")
            self.assertEqual(removed.returncode, 0, removed.stdout + removed.stderr)
            self.assertNotIn("arena", self.skill_names(harness))
            self.assertEqual(len(self.skill_names(harness)), len(all_names) - 1)
            restored = self.install(home, "--profile", "work", "--enable", "arena")
            self.assertEqual(restored.returncode, 0, restored.stdout + restored.stderr)
            self.assertEqual(self.skill_names(harness), all_names)

    def test_prunes_legacy_and_stale_links_and_preserves_third_party(self) -> None:
        expected = sorted(DEFAULT_SKILLS)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            harness = home / ".claude" / "skills"
            harness.mkdir(parents=True)
            legacy_ai = tmp_path / "legacy" / ".persona" / "skills" / "ai-principles"
            legacy_eng = tmp_path / "legacy" / ".persona" / "skills" / "eng-principles"
            legacy_ai.mkdir(parents=True)
            legacy_eng.mkdir(parents=True)
            (harness / "ai-principles").symlink_to(legacy_ai)
            (harness / "eng-principles").symlink_to(legacy_eng)
            (harness / "forge").symlink_to(REPO_ROOT / "skills" / "local" / "forge")
            (harness / "sharpen").symlink_to(REPO_ROOT / "skills" / "heavy" / "sharpen")
            (harness / "grill").symlink_to(REPO_ROOT / "skills" / "core" / "grill")
            (harness / "review").symlink_to(REPO_ROOT / "skills" / "core" / "review")
            (harness / "verify-skill").symlink_to(REPO_ROOT / "skills" / "heavy" / "verify-skill")
            for name in ("tdd", "diagnosing-bugs", "code-review", "grilling", "grill-me"):
                repo_source = "local" if name == "forge" else "mattpocock"
                if name == "tdd":
                    repo_source = "core"
                elif name == "grill-me":
                    repo_source = "mattpocock"
                (harness / name).symlink_to(REPO_ROOT / "skills" / repo_source / name)
            ego_target = tmp_path / "ego-skills"
            ego_target.mkdir()
            (harness / "ego-browser").symlink_to(ego_target)
            (harness / "agy-subagent").mkdir()
            (harness / "agy-subagent" / "SKILL.md").write_text("third party\n", encoding="utf-8")
            (harness / "chronicle").mkdir()
            (harness / ".system").mkdir()

            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("LINK", result.stdout)
            self.assertIn("PRUNE", result.stdout)
            self.assertIn("KEEP", result.stdout)
            for removed in LEGACY_LINK_NAMES:
                self.assertFalse(os.path.lexists(harness / removed), removed)
            self.assertEqual(
                Path(os.readlink(harness / "sharpen")).resolve(),
                (REPO_ROOT / "skills" / "pstack" / "sharpen").resolve(),
            )
            managed_names = self.skill_names(harness)
            for name in expected:
                self.assertIn(name, managed_names)
            self.assertTrue((harness / "ego-browser").is_symlink())
            self.assertEqual(Path(os.readlink(harness / "ego-browser")), ego_target)
            self.assertTrue((harness / "agy-subagent" / "SKILL.md").exists())
            self.assertTrue((harness / "chronicle").is_dir())
            self.assertTrue((harness / ".system").is_dir())

            after_first = snapshot(home)
            second = self.install(home, "--profile", "work")
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertEqual(snapshot(home), after_first)
            for line in second.stdout.splitlines():
                self.assertFalse(
                    line.startswith(("LINK ", "MIGRATE ", "PRUNE ", "WRITE ")),
                    f"second run must be a no-op: {line}",
                )

    def test_dry_run_makes_zero_modifications(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            harness = home / ".claude" / "skills"
            harness.mkdir(parents=True)
            legacy = tmp_path / "legacy" / ".persona" / "skills" / "ai-principles"
            legacy.mkdir(parents=True)
            (harness / "ai-principles").symlink_to(legacy)
            (harness / "grill").symlink_to(REPO_ROOT / "skills" / "core" / "grill")
            (harness / "ego-browser").symlink_to(tmp_path / "ego-target")
            (harness / "agy-subagent").mkdir()
            (harness / "chronicle").mkdir()
            before = snapshot(home)
            result = self.install(home, "--profile", "work", "--dry-run")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("WOULD LINK", result.stdout)
            self.assertIn("WOULD PRUNE", result.stdout)
            self.assertIn("WOULD WRITE", result.stdout)
            self.assertEqual(snapshot(home), before)
            self.assertFalse((home / ".forge-state").exists())
            self.assertFalse((home / ".claude" / "rules").exists())

    def test_conflict_aborts_before_any_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home = self.make_home(tmp_path)
            agents = home / ".agents" / "skills"
            agents.mkdir(parents=True)
            (agents / "poteto-mode").mkdir()
            (agents / "poteto-mode" / "keep.txt").write_text("user data\n", encoding="utf-8")
            result = self.install(home, "--profile", "work")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("preflight aborted", result.stderr)
            self.assertIn("conflict", result.stderr)
            self.assertTrue((agents / "poteto-mode" / "keep.txt").exists())
            self.assertFalse((home / ".claude").exists())
            self.assertFalse((home / ".forge-state").exists())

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

    def test_state_dir_isolation_keeps_repo_root_clean(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            home = self.make_home(Path(tmp))
            before = (REPO_ROOT / ".last-profile").exists()
            result = self.install(home, "--profile", "work")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((home / ".forge-state" / ".last-profile").exists())
            self.assertEqual((REPO_ROOT / ".last-profile").exists(), before)


class GitEnvIsolationTest(unittest.TestCase):
    def test_git_fixtures_ignore_inherited_git_env_and_leave_decoy_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            decoy = tmp_path / "decoy"
            decoy.mkdir()
            write(decoy / "marker.txt", "decoy\n")
            self.assertEqual(run(["git", "init", "-b", "main"], cwd=decoy).returncode, 0)
            run(["git", "config", "user.name", "Decoy"], cwd=decoy)
            run(["git", "config", "user.email", "decoy" + "@" + "users.noreply.github.com"], cwd=decoy)
            run(["git", "add", "-A"], cwd=decoy)
            base_commit = run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-m", "decoy: base"], cwd=decoy)
            self.assertEqual(base_commit.returncode, 0, base_commit.stdout + base_commit.stderr)
            decoy_head = run(["git", "-C", str(decoy), "rev-parse", "HEAD"]).stdout.strip()
            decoy_config_before = (decoy / ".git" / "config").read_bytes()
            decoy_index_before = (decoy / ".git" / "index").read_bytes()
            decoy_refs_before = sorted(
                path.relative_to(decoy / ".git").as_posix() + ":" + path.read_text(encoding="utf-8").strip()
                for path in (decoy / ".git" / "refs").rglob("*")
                if path.is_file()
            )

            target = tmp_path / "target"
            target.mkdir()
            write(target / "a.txt", "target\n")
            saved = dict(os.environ)
            try:
                os.environ.update(
                    {
                        "GIT_DIR": str(decoy / ".git"),
                        "GIT_INDEX_FILE": str(decoy / ".git" / "index"),
                        "GIT_WORK_TREE": str(decoy),
                        "GIT_OBJECT_DIRECTORY": str(decoy / ".git" / "objects"),
                        "GIT_COMMON_DIR": str(decoy / ".git"),
                        "GIT_PREFIX": "",
                    }
                )
                self.assertEqual(run(["git", "init", "-b", "main"], cwd=target).returncode, 0)
                run(["git", "config", "user.name", "Target"], cwd=target)
                run(["git", "config", "user.email", "target" + "@" + "users.noreply.github.com"], cwd=target)
                run(["git", "add", "-A"], cwd=target)
                commit = run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-m", "test: target"], cwd=target)
                self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)
                target_head = run(["git", "-C", str(target), "rev-parse", "HEAD"]).stdout.strip()
                self.assertNotEqual(target_head, decoy_head)
                self.assertEqual(
                    run(["git", "-C", str(target), "log", "--format=%s"]).stdout.strip(),
                    "test: target",
                )
                self.assertIn(run(["git", "-C", str(decoy), "config", "--get", "core.bare"]).stdout.strip(), ("", "false"))
                self.assertEqual(run(["git", "-C", str(decoy), "config", "--get", "user.name"]).stdout.strip(), "Decoy")
                self.assertEqual(
                    run(["git", "-C", str(decoy), "config", "--get", "user.email"]).stdout.strip(),
                    "decoy" + "@" + "users.noreply.github.com",
                )

                home = tmp_path / "home"
                home.mkdir()
                env = dict(os.environ)
                env["AETHER_FORGE_STATE_DIR"] = str(home / ".forge-state")
                result = run(
                    ["bash", str(INSTALL), "--target-home", str(home), "--profile", "work"],
                    env=env,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((home / ".claude" / "skills" / "poteto-mode").is_symlink())
            finally:
                os.environ.clear()
                os.environ.update(saved)

            self.assertEqual(run(["git", "-C", str(decoy), "rev-parse", "HEAD"]).stdout.strip(), decoy_head)
            self.assertEqual(run(["git", "-C", str(decoy), "log", "--format=%s"]).stdout.strip(), "decoy: base")
            self.assertEqual(run(["git", "-C", str(decoy), "status", "--porcelain"]).stdout, "")
            self.assertTrue((decoy / "marker.txt").exists())
            self.assertEqual((decoy / ".git" / "config").read_bytes(), decoy_config_before)
            self.assertEqual((decoy / ".git" / "index").read_bytes(), decoy_index_before)
            decoy_refs_after = sorted(
                path.relative_to(decoy / ".git").as_posix() + ":" + path.read_text(encoding="utf-8").strip()
                for path in (decoy / ".git" / "refs").rglob("*")
                if path.is_file()
            )
            self.assertEqual(decoy_refs_after, decoy_refs_before)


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

    def test_sparse_root_fetches_complete_tree(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            origin = tmp_path / "origin"
            write(origin / "README.md", "origin\n")
            write(origin / "skills" / "demo" / "SKILL.md", "demo skill\n")
            self.assertEqual(run(["git", "init", "-b", "main"], cwd=origin).returncode, 0)
            run(["git", "config", "user.name", "Tester"], cwd=origin)
            no_reply = "tester" + "@" + "users.noreply.github.com"
            run(["git", "config", "user.email", no_reply], cwd=origin)
            run(["git", "add", "-A"], cwd=origin)
            commit = run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-m", "test: seed"], cwd=origin)
            self.assertEqual(commit.returncode, 0, commit.stdout + commit.stderr)

            repo = tmp_path / "repo"
            (repo / "scripts").mkdir(parents=True)
            (repo / "upstream").mkdir(parents=True)
            shutil.copy(SYNC, repo / "scripts" / "sync-upstream.sh")
            sources = [
                {
                    "id": "fixture",
                    "repo": "file://" + str(origin),
                    "branch": "main",
                    "sparse_path": ".",
                    "description": "fixture repo",
                }
            ]
            (repo / "upstream" / "sources.json").write_text(json.dumps(sources), encoding="utf-8")
            for attempt in (1, 2):
                result = run(["bash", str(repo / "scripts" / "sync-upstream.sh"), "fixture"])
                self.assertEqual(result.returncode, 0, f"run {attempt}: {result.stdout}{result.stderr}")
                self.assertIn("sparse_path: .", result.stdout)
                self.assertIn("full_head:", result.stdout)
                cached = repo / "upstream" / ".cache" / "fixture" / "skills" / "demo" / "SKILL.md"
                self.assertTrue(cached.exists(), f"run {attempt}: {cached}")


if __name__ == "__main__":
    unittest.main()
