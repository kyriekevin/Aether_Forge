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

LAYERS = ("base", "core", "heavy")
BANNED_INVOCATION = (
    "setup-matt-pocock-" + "skills",
    "pstack-models." + "mdc",
    "pstack-models." + "md",
    "api2.cursor." + "sh",
    "Bug" + "bot",
    "claude-opus-5-" + "5",
    "fable-5-" + "2",
    "gemini-4-" + "neon",
)
BANNED_SLOP = (
    "赋" + "能",
    "抓" + "手",
    "生态" + "闭环",
    "北极星" + "指标",
    "组合" + "拳",
    "颗粒" + "度",
    "delve " + "into",
    "testament " + "to",
    "rich " + "tapestry",
    "希望以上内容" + "对你有帮助",
    "如有需要" + "随时告诉我",
)
SLOP_EXEMPT = Path("skills/base/ai-principles/references/unslop.md")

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
    for layer in LAYERS:
        layer_dir = REPO_ROOT / "skills" / layer
        if not layer_dir.is_dir():
            continue
        for child in sorted(layer_dir.iterdir()):
            if child.is_dir():
                found.append((layer, child))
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
    for index in range(1, end):
        line = lines[index]
        lineno = index + 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in " \t":
            err(path, lineno, "indented frontmatter line", "write flat 'key: value' lines at column 1")
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):(.*)$", line)
        if not match:
            err(path, lineno, "malformed frontmatter line", "write it as 'key: value'")
            continue
        key, raw = match.group(1), match.group(2).strip()
        if key in data:
            err(path, lineno, f"duplicate frontmatter key '{key}'", f"keep exactly one '{key}:' line")
            continue
        try:
            data[key] = parse_scalar(raw)
        except ValueError as exc:
            err(path, lineno, str(exc), f"quote it, e.g. {key}: \"...\"")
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
    for _layer, directory in skill_dirs():
        path = directory / "SKILL.md"
        if not path.exists():
            err(directory, "SKILL.md", "skill directory has no SKILL.md", "add SKILL.md with YAML frontmatter")
            continue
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


def check_openai(path: Path, layer: str) -> None:
    if not path.exists():
        err(path, "agents/openai.yaml", "missing Codex skill metadata", "add agents/openai.yaml with interface.display_name and interface.short_description")
        return
    data = parse_openai_yaml(path)
    if not data.get(("interface", "display_name")):
        err(path, "interface.display_name", "missing display_name", "add 'interface:' then '  display_name: \"...\"'")
    if not data.get(("interface", "short_description")):
        err(path, "interface.short_description", "missing short_description", "add '  short_description: \"...\"' under interface:")
    allow = data.get(("policy", "allow_implicit_invocation"))
    if layer == "base":
        if allow == "false":
            err(path, "policy.allow_implicit_invocation", "base skill disables implicit invocation", "remove policy.allow_implicit_invocation: false so the model can invoke it")
    elif allow != "false":
        err(path, "policy.allow_implicit_invocation", f"{layer} skill must not be implicitly invocable", "add 'policy:' then '  allow_implicit_invocation: false'")


def check_invocation() -> None:
    for layer, directory in skill_dirs():
        path = directory / "SKILL.md"
        if not path.exists():
            continue
        text = read_text(path)
        data = parse_frontmatter(text, path) or {}
        disable = str(data.get("disable-model-invocation", "")).strip().lower()
        if layer == "base":
            if disable == "true":
                err(path, "disable-model-invocation", "base skill must stay model-invocable", "remove 'disable-model-invocation: true'")
            line_count = len(text.splitlines())
            if line_count > AGENTS_LINE_CAP:
                err(path, "line-count", f"base SKILL.md has {line_count} lines (cap {AGENTS_LINE_CAP})", "move detail into references/*.md until the cap is met")
        else:
            if disable != "true":
                err(path, "disable-model-invocation", f"{layer} skill must be user-invoked only", "add 'disable-model-invocation: true' to the frontmatter")
        check_openai(directory / "agents" / "openai.yaml", layer)


LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")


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
                if not (path.parent / clean).exists():
                    err(path, lineno, f"broken relative link '{target}'", f"create the target or fix the path to {clean}")


def check_catalog() -> None:
    seen: dict[str, str] = {}
    for layer, directory in skill_dirs():
        name = directory.name
        if name in seen:
            err(directory, "name", f"skill name '{name}' is duplicated across layers", "rename one directory so all 20 names are globally unique")
        else:
            seen[name] = layer
    docs = [REPO_ROOT / "README.md", REPO_ROOT / "skills" / "core" / "forge" / "SKILL.md", REPO_ROOT / "upstream" / "README.md"]
    names = [directory.name for _layer, directory in skill_dirs()]
    for path in docs:
        if not path.exists():
            err(path, "catalog", "catalog document missing", "create the file and list all 20 skills")
            continue
        text = read_text(path)
        for name in names:
            if not re.search(rf"\b{re.escape(name)}\b", text):
                err(path, "catalog", f"skill '{name}' is not named here", f"add '{name}' to the catalog in {rel(path)}")


def check_neutrality() -> None:
    for path in sorted((REPO_ROOT / "skills").rglob("*")):
        if not path.is_file():
            continue
        text = read_text(path)
        for lineno, line in enumerate(text.splitlines(), 1):
            for token in BANNED_INVOCATION:
                if token in line:
                    err(path, lineno, f"harness-coupled upstream token '{token}'", "replace it with a harness-neutral term such as 'subagent' or 'read-only subagent'")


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
    targets = [REPO_ROOT / "README.md", REPO_ROOT / "AGENTS.md", REPO_ROOT / "GLOSSARY.md", REPO_ROOT / "upstream" / "README.md"]
    targets.extend(sorted((REPO_ROOT / "skills").rglob("*.md")))
    for path in targets:
        if not path.exists() or path.relative_to(REPO_ROOT) == SLOP_EXEMPT:
            continue
        for lineno, line in enumerate(read_text(path).splitlines(), 1):
            for word in BANNED_SLOP:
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
