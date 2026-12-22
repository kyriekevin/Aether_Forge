#!/usr/bin/env python3
"""Eight hard gates for the Aether Forge repository. Standard library only."""

from __future__ import annotations

import getpass
import json
import re
import socket
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
AGENTS_LINE_CAP = 45
SOURCES = ("mattpocock", "pstack")
LAYOUT_SOURCES = {"mattpocock", "pstack"}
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
REQUIRED_AUTO = set(MATTPOCOCK_AUTO)
DEFAULT_SKILLS = {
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
}
PRINCIPLES = {
    "principle-attack-the-premise",
    "principle-build-the-lever",
    "principle-encode-lessons-in-structure",
    "principle-exhaust-the-design-space",
    "principle-experience-first",
    "principle-explain-the-number",
    "principle-fix-root-causes",
    "principle-guard-the-context-window",
    "principle-never-block-on-the-human",
    "principle-prove-it-works",
    "principle-subtract-before-you-add",
    "principle-boundary-discipline",
    "principle-foundational-thinking",
    "principle-laziness-protocol",
    "principle-make-operations-idempotent",
    "principle-migrate-callers-then-delete-legacy-apis",
    "principle-minimize-reader-load",
    "principle-model-the-domain",
    "principle-outcome-oriented-execution",
    "principle-redesign-from-first-principles",
    "principle-separate-before-serializing-shared-state",
    "principle-sequence-verifiable-units",
    "principle-test-behavior-not-implementation",
    "principle-type-system-discipline",
}
REQUIRED_SKILLS = DEFAULT_SKILLS | MATTPOCOCK_AUTO | PRINCIPLES
REMOVED_SKILL_TREES = ("local", "base", "core", "heavy")
PATH_COMPAT_SENTENCE = (
    "All relative paths in this skill are relative to this file's real location: "
    "resolve symlinks first (realpath/readlink -f) before following `../`."
)

BANNED_TOKENS = (
    "setup-matt-pocock-" + "skills",
    "pstack-models." + "mdc",
    "pstack-models." + "md",
    "api2.cursor." + "sh",
    "cursor-team-" + "kit",
    "cursor/plugins",
    "cursor.com/",
    "claude-opus-5-" + "5",
    "claude-fable-5-" + "2",
    "fable-5-" + "2",
    "gemini-4-" + "neon",
    "poteto-" + "agent",
    "comment-" + "sicko",
    "Comment " + "Sicko",
    "~/.cursor/",
    ".cursor/",
    "Application Support/" + "Cursor",
)
BANNED_INVOCATION_REGEX = (
    re.compile(r"\b" + "Bug" + r"bot\b", re.IGNORECASE),
    re.compile(r"\b" + "Cur" + r"sor\b"),
    re.compile(r'subagent_type:\s*"' + "poteto" + r'-agent"'),
)
BANNED_SLOP_CN = (
    "赋" + "能",
    "抓" + "手",
    "生态" + "闭环",
    "北极星" + "指标",
    "组合" + "拳",
    "颗粒" + "度",
    "希望以上内容" + "对你有帮助",
    "如有需要" + "随时告诉我",
)
BANNED_SLOP_EN = (
    "delve " + "into",
    "testament " + "to",
    "rich " + "tapestry",
)

_USERS = "Us" + "ers"
_HOME = "ho" + "me"
GENERIC_ACCOUNTS = {
    "runner",
    "root",
    "ubuntu",
    "github",
    "nobody",
    "user",
    "admin",
    "docker",
    "node",
    "vscode",
    "git",
    "local",
    "localhost",
}
ALLOWED_COMMIT_EMAILS = (
    re.compile(r"^[^@\s]+@users\.noreply\.github\.com$", re.IGNORECASE),
    re.compile(r"^noreply@(?:github|anthropic)\.com$", re.IGNORECASE),
)
SOURCE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")

ERRORS: list[str] = []


def rel(path: Path) -> str:
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return str(path)


def err(path: Path, loc: object, problem: str, fix: str) -> None:
    ERRORS.append(f"{rel(path)}:{loc}: {problem} -> Fix: {fix}")


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return ""


def skill_dirs() -> list[tuple[str, Path]]:
    found: list[tuple[str, Path]] = []
    for source in SOURCES:
        source_dir = REPO_ROOT / "skills" / source
        if not source_dir.is_dir():
            continue
        for child in sorted(source_dir.iterdir()):
            if child.is_dir() and (child / "SKILL.md").exists():
                found.append((source, child))
    return found


def parse_scalar(raw: str) -> str:
    raw = raw.strip()
    if raw == "":
        return ""
    if raw.startswith('"'):
        if len(raw) < 2 or not raw.endswith('"'):
            raise ValueError("unterminated double-quoted value")
        try:
            return json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid double-quoted value ({exc.msg})") from exc
    if raw.startswith("'"):
        if len(raw) < 2 or not raw.endswith("'"):
            raise ValueError("unterminated single-quoted value")
        return raw[1:-1].replace("''", "'")
    if raw.startswith(("[", "{")):
        raise ValueError("unquoted flow-style value starting with '[' or '{'")
    if " #" in raw:
        raise ValueError("unquoted inline comment (' #')")
    if ": " in raw:
        raise ValueError("unquoted value contains ': ' which YAML reads as a nested mapping")
    return raw


def parse_frontmatter(text: str, path: Path) -> dict[str, str] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        err(path, 1, "missing YAML frontmatter", "start line 1 with '---' and close with another '---'")
        return None
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        err(path, 1, "unterminated YAML frontmatter", "add a closing '---' line")
        return None
    data: dict[str, str] = {}
    index = 1
    while index < end:
        line = lines[index]
        lineno = index + 1
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if line[0] in " \t":
            err(path, lineno, "indented frontmatter line", "write flat 'key: value' lines at column 1")
            index += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):(.*)$", line)
        if not match:
            err(path, lineno, "malformed frontmatter line", "write it as 'key: value'")
            index += 1
            continue
        key, raw = match.group(1), match.group(2).strip()
        if key in data:
            err(path, lineno, f"duplicate frontmatter key '{key}'", f"keep exactly one '{key}:' line")
            index += 1
            continue
        if raw in (">", ">-", ">+", "|", "|-", "|+"):
            style = raw[0]
            collected: list[str] = []
            cursor = index + 1
            while cursor < end and (not lines[cursor].strip() or lines[cursor][0] in " \t"):
                collected.append(lines[cursor].strip())
                cursor += 1
            if style == ">":
                data[key] = " ".join(part for part in collected if part)
            else:
                data[key] = "\n".join(collected).strip("\n")
            index = cursor
            continue
        if raw == "":
            cursor = index + 1
            has_nested = False
            while cursor < end and (not lines[cursor].strip() or lines[cursor][0] in " \t"):
                if lines[cursor].strip():
                    has_nested = True
                cursor += 1
            data[key] = ""
            index = cursor if has_nested else index + 1
            continue
        try:
            data[key] = parse_scalar(raw)
        except ValueError as exc:
            err(path, lineno, str(exc), f"quote it, e.g. {key}: \"...\"")
        index += 1
    return data


def parse_openai_yaml(path: Path) -> dict[tuple[str, str], str]:
    data: dict[tuple[str, str], str] = {}
    section = ""
    for line in read_text(path).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] not in " \t":
            section = line.strip().rstrip(":") if line.strip().endswith(":") else ""
            continue
        if ":" not in line:
            continue
        key, value = line.strip().split(":", 1)
        data[(section, key.strip())] = value.strip().strip('"').strip("'")
    return data


def check_frontmatter() -> None:
    for _source, directory in skill_dirs():
        path = directory / "SKILL.md"
        data = parse_frontmatter(read_text(path), path)
        if data is None:
            continue
        name = data.get("name", "")
        description = data.get("description", "")
        if not isinstance(name, str) or not name.strip():
            err(path, "name", "frontmatter 'name' is missing or empty", "set name: <skill-dir-name>")
        elif name != directory.name:
            err(path, "name", f"frontmatter name '{name}' != directory '{directory.name}'", "make name match the directory name exactly")
        if not isinstance(description, str) or not description.strip():
            err(path, "description", "frontmatter 'description' is missing or empty", "add a one-line description naming when to use the skill")


def check_openai(path: Path, disabled: bool) -> None:
    if not path.exists():
        err(path, "agents/openai.yaml", "missing Codex skill metadata", "add agents/openai.yaml with interface.display_name and interface.short_description")
        return
    data = parse_openai_yaml(path)
    if not data.get(("interface", "display_name")):
        err(path, "interface.display_name", "missing display_name", "add 'interface:' then '  display_name: \"...\"'")
    if not data.get(("interface", "short_description")):
        err(path, "interface.short_description", "missing short_description", "add '  short_description: \"...\"' under interface:")
    allow = data.get(("policy", "allow_implicit_invocation"))
    if allow not in (None, "true", "false"):
        err(path, "policy.allow_implicit_invocation", f"invalid boolean '{allow}'", "use true or false")
    if disabled:
        if allow != "false":
            err(path, "policy.allow_implicit_invocation", "user-invoked skill must not be implicitly invocable", "add 'policy:' then '  allow_implicit_invocation: false'")
    elif allow == "false":
        err(path, "policy.allow_implicit_invocation", "model-invocable skill must not disable implicit invocation", "remove policy.allow_implicit_invocation: false")


def check_invocation() -> None:
    found_names = {directory.name for _source, directory in skill_dirs()}
    for removed in REMOVED_SKILL_TREES:
        tree = REPO_ROOT / "skills" / removed
        if tree.exists():
            err(tree, "layout", f"removed skills tree 'skills/{removed}' must not exist", "delete it; generated skills live under skills/{mattpocock,pstack}")
    for required in sorted(REQUIRED_SKILLS):
        if required not in found_names:
            err(REPO_ROOT / "skills", "required", f"required skill '{required}' is missing", f"restore skills/**/{required}/SKILL.md")
    for source, directory in skill_dirs():
        name = directory.name
        path = directory / "SKILL.md"
        text = read_text(path)
        data = parse_frontmatter(text, path) or {}
        raw_disable = str(data.get("disable-model-invocation", "")).strip().lower()
        if raw_disable not in ("", "true", "false"):
            err(path, "disable-model-invocation", f"invalid boolean '{raw_disable}'", "use true or false")
        disabled = raw_disable == "true"
        if name in REQUIRED_AUTO and disabled:
            err(path, "disable-model-invocation", f"required auto-trigger skill '{name}' must stay model-invocable", "remove 'disable-model-invocation: true'")
        if source == "mattpocock":
            expected_disabled = name not in MATTPOCOCK_AUTO
            if disabled != expected_disabled:
                expected = "disable-model-invocation: true" if expected_disabled else "model-invocable"
                err(path, "disable-model-invocation", f"skill '{name}' must keep its upstream trigger policy ({expected})", "restore the upstream trigger flag")
        if source == "pstack" and not disabled:
            err(path, "disable-model-invocation", f"pstack skill '{name}' must stay user-invoked", "restore 'disable-model-invocation: true'")
        check_openai(directory / "agents" / "openai.yaml", disabled)


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
REL_REF_RE = re.compile(r"\.\./[A-Za-z0-9_./*<>-]+")
PLACEHOLDER_RE = re.compile(r"<[^>]+>")


def check_relative_references() -> None:
    for path in sorted((REPO_ROOT / "skills").rglob("*")):
        if not path.is_file() or path.suffix not in (".md", ".sh", ".yaml", ".yml", ".txt"):
            continue
        text = read_text(path)
        if path.name == "SKILL.md" and "../" in text and PATH_COMPAT_SENTENCE not in text:
            err(path, "realpath", "skill with '../' references lacks the realpath compatibility footer", "append the standard realpath compatibility sentence")
        masked = PLACEHOLDER_RE.sub("PLACEHOLDER", text)
        for lineno, line in enumerate(masked.splitlines(), 1):
            for match in REL_REF_RE.finditer(line):
                token = match.group(0).rstrip(".,;:)")
                if "PLACEHOLDER" in token or "*" in token:
                    continue
                clean = token.split("#", 1)[0]
                target = path.resolve().parent / clean
                if not target.exists():
                    err(path, lineno, f"unresolved relative reference '{token}'", "fix the path or add the target relative to this file's real location")


def check_links() -> None:
    targets = [REPO_ROOT / "README.md", REPO_ROOT / "AGENTS.md", REPO_ROOT / "GLOSSARY.md", REPO_ROOT / "upstream" / "README.md"]
    targets.extend(sorted((REPO_ROOT / "skills").rglob("*.md")))
    for path in targets:
        if not path.exists():
            continue
        in_fence = False
        for lineno, line in enumerate(read_text(path).splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("```") or stripped.startswith("~~~"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for match in LINK_RE.finditer(re.sub(r"`[^`]*`", "", line)):
                target = match.group(1).strip()
                if target.startswith("<") and target.endswith(">"):
                    target = target[1:-1]
                if not target:
                    err(path, lineno, "empty Markdown link target", "point the link at a real relative path")
                    continue
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean = target.split("#", 1)[0]
                if clean.startswith("/"):
                    err(path, lineno, f"absolute Markdown link '{target}'", "use a path relative to this file")
                    continue
                if not (path.resolve().parent / clean).exists():
                    err(path, lineno, f"broken relative link '{target}'", f"create the target or fix the path to {clean}")
    check_relative_references()


def check_catalog() -> None:
    seen: dict[str, str] = {}
    for source, directory in skill_dirs():
        name = directory.name
        if name in seen:
            err(directory, "name", f"skill name '{name}' is duplicated across {seen[name]}/{source}", "rename one directory so every skill name is globally unique")
        else:
            seen[name] = source
    docs = [REPO_ROOT / "README.md", REPO_ROOT / "upstream" / "README.md"]
    names = [directory.name for _source, directory in skill_dirs()]
    for path in docs:
        if not path.exists():
            err(path, "catalog", "catalog document missing", "create the file and list all skills")
            continue
        text = read_text(path)
        for name in names:
            if not re.search(rf"\b{re.escape(name)}\b", text):
                err(path, "catalog", f"skill '{name}' is not named here", f"add '{name}' to the catalog in {rel(path)}")


def check_neutrality() -> None:
    roots = [REPO_ROOT / "skills", REPO_ROOT / "upstream" / "overlays"]
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.suffix in (".png", ".jpg", ".gif"):
                continue
            relpath = rel(path)
            for token in BANNED_TOKENS:
                if token in relpath:
                    err(path, "path", f"harness-coupled upstream token '{token}' in path", "rename the file or directory to a harness-neutral term")
            text = read_text(path)
            for lineno, line in enumerate(text.splitlines(), 1):
                for token in BANNED_TOKENS:
                    if token in line:
                        err(path, lineno, f"harness-coupled upstream token '{token}'", "replace it with a harness-neutral term")
                for pattern in BANNED_INVOCATION_REGEX:
                    if pattern.search(line):
                        err(path, lineno, f"harness-coupled upstream phrasing '{pattern.pattern}'", "replace it with a harness-neutral term")


SKIP_SCAN_DIRS = {".git", ".scratch", "__pycache__", ".cache"}


def privacy_scan_files() -> list[Path]:
    """Every tracked/repo file, including the validator itself."""
    files: list[Path] = []
    for path in sorted(REPO_ROOT.rglob("*")):
        if not path.is_file():
            continue
        if any(part in SKIP_SCAN_DIRS for part in path.parts):
            continue
        files.append(path)
    return files


def identity_tokens() -> tuple[str, ...]:
    """Local username and hostname, resolved at runtime instead of hardcoded."""
    try:
        user = getpass.getuser().strip()
    except (OSError, KeyError):
        user = ""
    try:
        host = socket.gethostname().split(".")[0].strip()
    except OSError:
        host = ""
    tokens: list[str] = []
    for value in (user, host):
        if len(value) >= 3 and value.lower() not in GENERIC_ACCOUNTS:
            tokens.append(value)
    return tuple(dict.fromkeys(tokens))


def privacy_patterns() -> tuple[re.Pattern[str], ...]:
    patterns: list[re.Pattern[str]] = [
        re.compile(r"/(?:" + _USERS + r"|" + _HOME + r")/[A-Za-z0-9._-]+"),
        re.compile(r"\b[A-Za-z0-9]+-(?:Mac" + r"-Studio|MacBook(?:-Pro|-Air)?|Mac-mini)\b"),
        re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
        re.compile(r"\b(?:gh" + r"[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})"),
    ]
    for token in identity_tokens():
        patterns.append(re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(token) + r"(?![A-Za-z0-9_-])", re.IGNORECASE))
    return tuple(patterns)


def redact_email(email: str) -> str:
    _local, sep, domain = email.partition("@")
    return "***" + sep + domain if sep else "***"


def email_allowed(email: str) -> bool:
    return any(pattern.match(email) for pattern in ALLOWED_COMMIT_EMAILS)


def check_commit_identity() -> None:
    """Public-repo gate: every commit author and committer must use an allowed no-reply address."""
    if not (REPO_ROOT / ".git").exists():
        return
    try:
        head = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "rev-parse", "--verify", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return
    if head.returncode != 0:
        return
    log = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "log", "--format=%H:%ae:%ce"],
        capture_output=True,
        text=True,
        check=False,
    )
    if log.returncode != 0:
        return
    for line in log.stdout.splitlines():
        parts = line.split(":")
        if len(parts) != 3:
            continue
        sha, author_email, committer_email = parts
        for role, email in (("author", author_email), ("committer", committer_email)):
            if not email_allowed(email):
                err(
                    REPO_ROOT / ".git",
                    sha[:12],
                    f"commit {role} email '{redact_email(email)}' is not an allowed no-reply address",
                    "set git config user.email '<id>+<user>@users.noreply.github.com' then amend/rebase so every commit is re-authored",
                )


def check_privacy() -> None:
    patterns = privacy_patterns()
    for path in privacy_scan_files():
        text = read_text(path)
        if not text:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for pattern in patterns:
                for match in pattern.finditer(line):
                    value = match.group(0)
                    if "@" in value:
                        if value.split("@", 1)[0].lower().startswith("noreply"):
                            continue
                        err(path, lineno, f"personal email '{redact_email(value)}'", "remove it or replace it with a GitHub no-reply address")
                        continue
                    err(path, lineno, f"personal or machine-specific value '{value}'", "replace it with a dynamic value ($HOME, Path.home(), or a relative path)")
    check_commit_identity()


def check_slop() -> None:
    self_written = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "AGENTS.md",
        REPO_ROOT / "GLOSSARY.md",
        REPO_ROOT / "upstream" / "README.md",
    ]
    overlay_md = sorted((REPO_ROOT / "upstream" / "overlays").glob("*.md")) if (REPO_ROOT / "upstream" / "overlays").is_dir() else []
    all_skill_md = sorted((REPO_ROOT / "skills").rglob("*.md"))
    chinese_targets = set(self_written)
    for path in sorted(chinese_targets | set(all_skill_md) | set(overlay_md)):
        if not path.exists() or "unslop" in path.name or "unslop" in path.parent.name:
            continue
        check_cn = path in chinese_targets
        for lineno, line in enumerate(read_text(path).splitlines(), 1):
            if check_cn:
                for word in BANNED_SLOP_CN:
                    if word in line:
                        err(path, lineno, f"AI slop phrase '{word}'", "delete the phrase and state the concrete mechanism or number")
            for word in BANNED_SLOP_EN:
                if word in line:
                    err(path, lineno, f"AI slop phrase '{word}'", "delete the phrase and state the concrete mechanism or number")


def check_governance() -> None:
    agents = REPO_ROOT / "AGENTS.md"
    if not agents.exists():
        err(agents, "file", "AGENTS.md missing", "create AGENTS.md with navigation and the rule table")
    else:
        lines = read_text(agents).splitlines()
        if len(lines) > AGENTS_LINE_CAP:
            err(agents, "line-count", f"AGENTS.md has {len(lines)} lines (cap {AGENTS_LINE_CAP})", "delete prose until the cap is met")
        has_table = any("|" in line for line in lines) and any(re.match(r"^\|\s*:?-{3,}", line.strip()) for line in lines)
        if not has_table:
            err(agents, "table", "missing Markdown rule-to-enforcer table", "add a '| # | rule | check |' table with a separator row")

    sources = REPO_ROOT / "upstream" / "sources.json"
    if not sources.exists():
        err(sources, "file", "sources.json missing", "create a JSON list of upstream sources")
        return
    try:
        data = json.loads(read_text(sources))
    except json.JSONDecodeError as exc:
        err(sources, "json", f"invalid JSON ({exc.msg} at line {exc.lineno})", "fix the JSON syntax")
        return
    if not isinstance(data, list) or not data:
        err(sources, "$", "sources.json must be a non-empty JSON list", "wrap the sources in a non-empty array")
        return
    required = ("id", "repo", "branch", "sparse_path", "description")
    seen_ids: set[str] = set()
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            err(sources, f"[{index}]", "source entry is not an object", "write each source as a JSON object")
            continue
        for key in required:
            if not isinstance(item.get(key), str) or not item.get(key).strip():
                err(sources, f"[{index}].{key}", f"missing or empty '{key}'", f"add a non-empty string '{key}' to source #{index + 1}")
        ident = item.get("id")
        if isinstance(ident, str) and ident.strip():
            if not SOURCE_ID_RE.match(ident):
                err(sources, f"[{index}].id", f"invalid source id '{ident}'", "use ^[a-z0-9][a-z0-9_-]{0,31}$ (lowercase, no slashes or dots)")
            if ident in seen_ids:
                err(sources, f"[{index}].id", f"duplicate source id '{ident}'", "give every source a unique id")
            seen_ids.add(ident)

    manifest = REPO_ROOT / "upstream" / "manifest.json"
    if not manifest.exists():
        err(manifest, "file", "manifest.json missing", "create the declarative upstream adaptation manifest")
        return
    try:
        mdata = json.loads(read_text(manifest))
    except json.JSONDecodeError as exc:
        err(manifest, "json", f"invalid JSON ({exc.msg} at line {exc.lineno})", "fix the JSON syntax")
        return
    if not isinstance(mdata, dict):
        err(manifest, "$", "manifest must be a JSON object", "wrap the manifest in an object")
        return
    if not isinstance(mdata.get("version"), int):
        err(manifest, "version", "manifest version must be an integer", "set version: 1")
    roots = mdata.get("generated_roots")
    if not isinstance(roots, list) or not roots or not all(isinstance(item, str) and item.strip() for item in roots):
        err(manifest, "generated_roots", "generated_roots must be a non-empty list of paths", "list every generated root directory")
    elif "skills/local" in roots:
        err(manifest, "generated_roots", "skills/local must not be generated", "generate only skills/mattpocock and skills/pstack")
    overlays = mdata.get("overlays")
    if not isinstance(overlays, dict):
        err(manifest, "overlays", "overlays must be a mapping of skill name to overlay file", "declare every deterministic overlay")
    else:
        for name, overlay_path in sorted(overlays.items()):
            if not isinstance(overlay_path, str) or not overlay_path.startswith("upstream/overlays/") or not (REPO_ROOT / overlay_path).is_file():
                err(manifest, f"overlays.{name}", f"overlay file '{overlay_path}' is missing", "create the overlay under upstream/overlays/")
            elif not any((REPO_ROOT / "skills" / source / name / "SKILL.md").is_file() for source in SOURCES):
                err(manifest, f"overlays.{name}", f"overlay target skill '{name}' does not exist", "point the overlay at a generated skill")
    skills_dir = REPO_ROOT / "skills"
    if skills_dir.is_dir():
        unexpected = sorted(child.name for child in skills_dir.iterdir() if child.is_dir() and child.name not in LAYOUT_SOURCES)
        for name in unexpected:
            err(skills_dir / name, "layout", f"unexpected skills source directory '{name}'", "keep only skills/mattpocock and skills/pstack")
    msources = mdata.get("sources")
    if not isinstance(msources, list) or not msources:
        err(manifest, "sources", "manifest sources must be a non-empty list", "declare each adapted upstream source")
        return
    manifest_ids: set[str] = set()
    for index, item in enumerate(msources):
        if not isinstance(item, dict):
            err(manifest, f"sources[{index}]", "source entry is not an object", "write it as a JSON object")
            continue
        ident = item.get("id")
        if isinstance(ident, str) and ident.strip():
            manifest_ids.add(ident)
        else:
            err(manifest, f"sources[{index}].id", "missing source id", "add the matching sources.json id")
        if not isinstance(item.get("root"), str) or not item.get("root", "").strip():
            err(manifest, f"sources[{index}].root", "missing upstream root path", "point root at the cache subdirectory that holds skills")
        if not isinstance(item.get("from_dirs"), list) or not item.get("from_dirs"):
            err(manifest, f"sources[{index}].from_dirs", "from_dirs must be a non-empty list", "list upstream skill directories to adapt")
        if item.get("policy") not in ("lossless", "neutralize"):
            err(manifest, f"sources[{index}].policy", "unknown adaptation policy", "use lossless or neutralize")
    if seen_ids and manifest_ids != seen_ids:
        err(manifest, "sources", f"manifest ids {sorted(manifest_ids)} != sources.json ids {sorted(seen_ids)}", "keep manifest and sources.json in sync")

    lock = REPO_ROOT / "upstream" / "adapt.lock.json"
    if not lock.exists():
        err(lock, "file", "adapt.lock.json missing", "run ./scripts/adapt_upstreams.py and commit the lock")
    else:
        try:
            ldata = json.loads(read_text(lock))
        except json.JSONDecodeError as exc:
            err(lock, "json", f"invalid JSON ({exc.msg} at line {exc.lineno})", "regenerate the lock file")
        else:
            if not isinstance(ldata, dict) or not isinstance(ldata.get("files"), dict):
                err(lock, "files", "lock must contain a files mapping", "regenerate the lock file")
            if not isinstance(ldata.get("inputs"), dict) or not ldata.get("inputs"):
                err(lock, "inputs", "lock must record adapter input hashes", "regenerate the lock file")


CHECKS = (
    ("frontmatter", check_frontmatter),
    ("invocation", check_invocation),
    ("links", check_links),
    ("catalog", check_catalog),
    ("neutrality", check_neutrality),
    ("privacy", check_privacy),
    ("slop", check_slop),
    ("governance", check_governance),
)


def main() -> int:
    for _name, check in CHECKS:
        check()
    if ERRORS:
        for message in ERRORS:
            print(message, file=sys.stderr)
        print(f"validate_repo: {len(ERRORS)} error(s) across 8 checks", file=sys.stderr)
        return 1
    print(f"validate_repo: 8/8 checks passed ({len(skill_dirs())} skills)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
