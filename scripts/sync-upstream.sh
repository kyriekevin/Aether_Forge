#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCES="$REPO_ROOT/upstream/sources.json"
CACHE_ROOT="$REPO_ROOT/upstream/.cache"

usage() {
  cat <<'EOF'
用法 / Usage:
  ./scripts/sync-upstream.sh --list        列出已登记上游
  ./scripts/sync-upstream.sh --check       离线校验 sources.json
  ./scripts/sync-upstream.sh <source-id>   浅拉取到 upstream/.cache/<id>
  ./scripts/sync-upstream.sh --all         拉取全部已登记源
  ./scripts/sync-upstream.sh               无参数时执行 --list
EOF
}

list_sources() {
  python3 -B - "$SOURCES" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
for item in data:
    print(f"{item['id']}\t{item['repo']}\t{item['branch']}\t{item['sparse_path']}")
PY
}

list_ids() {
  python3 -B - "$SOURCES" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
for item in data:
    print(item["id"])
PY
}

check_sources() {
  python3 -B - "$SOURCES" <<'PY'
import json
import re
import sys

ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")
path = sys.argv[1]
try:
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
except OSError as exc:
    print(f"{path}:file: cannot read sources.json ({exc}) -> Fix: create upstream/sources.json", file=sys.stderr)
    sys.exit(1)
except json.JSONDecodeError as exc:
    print(f"{path}:{exc.lineno}: invalid JSON ({exc.msg}) -> Fix: correct the JSON syntax", file=sys.stderr)
    sys.exit(1)
if not isinstance(data, list) or not data:
    print(f"{path}:$: sources.json must be a non-empty list -> Fix: add at least one source object", file=sys.stderr)
    sys.exit(1)
required = ("id", "repo", "branch", "sparse_path", "description")
errors = []
seen = set()
for index, item in enumerate(data):
    if not isinstance(item, dict):
        errors.append(f"{path}:[{index}]: entry is not an object -> Fix: write it as a JSON object")
        continue
    for key in required:
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            errors.append(f"{path}:[{index}].{key}: missing or empty -> Fix: add a non-empty string '{key}'")
    ident = item.get("id")
    if isinstance(ident, str):
        if not ID_RE.match(ident):
            errors.append(
                f"{path}:[{index}].id: invalid id '{ident}' -> Fix: use ^[a-z0-9][a-z0-9_-]{{0,31}}$ (no slashes or dots)"
            )
        if ident in seen:
            errors.append(f"{path}:[{index}].id: duplicate id '{ident}' -> Fix: give every source a unique id")
        seen.add(ident)
if errors:
    for message in errors:
        print(message, file=sys.stderr)
    sys.exit(1)
print(f"sources.json: {len(data)} source(s) valid")
PY
}

source_field() {
  local wanted_id="$1" field="$2"
  python3 -B - "$SOURCES" "$wanted_id" "$field" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
for item in data:
    if item.get("id") == sys.argv[2]:
        print(item.get(sys.argv[3], ""))
        break
else:
    sys.exit(3)
PY
}

fetch_source() {
  local ident="$1" repo branch sparse cache
  repo="$(source_field "$ident" repo)" || { echo "ERROR: unknown source id '$ident' (see --list)" >&2; exit 2; }
  branch="$(source_field "$ident" branch)"
  sparse="$(source_field "$ident" sparse_path)"
  cache="$CACHE_ROOT/$ident"
  if [ -L "$cache" ]; then
    echo "ERROR: cache path $cache is a symlink; refusing to follow it" >&2
    exit 3
  fi
  mkdir -p "$CACHE_ROOT"

  if [ -d "$cache/.git" ]; then
    git -C "$cache" remote set-url origin "$repo"
    if [ "$sparse" = "." ]; then
      git -C "$cache" sparse-checkout disable
    else
      git -C "$cache" sparse-checkout set "$sparse"
    fi
    git -C "$cache" fetch --depth 20 origin "$branch"
    git -C "$cache" checkout --quiet FETCH_HEAD
  else
    rm -rf "$cache"
    git clone --depth 20 --filter=blob:none --sparse --branch "$branch" "$repo" "$cache"
    if [ "$sparse" = "." ]; then
      git -C "$cache" sparse-checkout disable
    else
      git -C "$cache" sparse-checkout set "$sparse"
    fi
  fi

  local head sha date
  head="$(git -C "$cache" rev-parse HEAD)"
  sha="$(git -C "$cache" rev-parse --short HEAD)"
  date="$(git -C "$cache" show -s --format=%cI HEAD)"
  echo "source: $ident"
  echo "repo: $repo"
  echo "branch: $branch"
  echo "sparse_path: $sparse"
  echo "head: $sha ($date)"
  echo "full_head: $head"
  echo "recent commits touching '$sparse':"
  if [ "$sparse" = "." ]; then
    git -C "$cache" log -10 --format='  %h %cs %s' -- .
  else
    git -C "$cache" log -10 --format='  %h %cs %s' -- "$sparse"
  fi
}

if [ "$#" -eq 0 ]; then
  set -- --list
fi

if [ "$#" -gt 1 ]; then
  echo "ERROR: too many arguments; pass at most one source id or flag (see --help)" >&2
  exit 2
fi

case "$1" in
  --help | -h) usage ;;
  --list)
    printf 'id\trepo\tbranch\tsparse_path\n'
    list_sources
    ;;
  --check) check_sources ;;
  --all)
    check_sources
    while IFS= read -r ident; do
      if [ -n "$ident" ]; then fetch_source "$ident"; fi
    done < <(list_ids)
    ;;
  -*)
    echo "ERROR: unknown flag '$1' (see --help)" >&2
    exit 2
    ;;
  *)
    check_sources
    fetch_source "$1"
    ;;
esac
