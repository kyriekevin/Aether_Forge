#!/usr/bin/env bash
set -euo pipefail
unset CDPATH

REPO_ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
SKILLS_ROOT="$REPO_ROOT/skills"
STATE_DIR="${AETHER_FORGE_STATE_DIR:-$REPO_ROOT}"
PROFILE_FILE="$STATE_DIR/.last-profile"
HEAVY_FILE="$STATE_DIR/.enabled-heavy"
TARGET_HOME="${HOME}"

PROFILE=""
ACTION="apply"
DRY_RUN=0
STUDIO_INCLUDE_CORE=0
ALL_HEAVY=0
ENABLE_NAME=""
DISABLE_NAME=""
EXTRA_HEAVY=""

usage() {
  cat <<'EOF'
用法 / Usage:
  ./scripts/install.sh --profile <work|studio> [--dry-run] [--target-home <dir>]
  ./scripts/install.sh --enable <heavy-skill> [--profile <work|studio>]
  ./scripts/install.sh --disable <heavy-skill>
  ./scripts/install.sh --status
  ./scripts/install.sh --all-heavy --profile <work|studio>

选项 / Flags:
  --profile <work|studio>     选择挂载配置
  --enable <name>             启用技能并重新挂载
  --disable <name>            停用技能并清理其软链
  --all-heavy                 本次运行挂载全部重武器（不持久）
  --studio-include-core       在 studio 伴随端也挂载 core
  --status                    打印目标 home、harness 与现有软链
  --dry-run                   只打印动作，不落任何改动
  --target-home <dir>         覆盖 $HOME（用于测试）
  AETHER_FORGE_STATE_DIR      覆盖 .last-profile / .enabled-heavy 的存放目录（默认仓库根）
EOF
}

say() { printf '%s\n' "$*"; }

fail() {
  printf 'ERROR: %s\n' "$*" >&2
  exit 1
}

action_line() {
  local verb="$1"
  shift
  if [ "$DRY_RUN" -eq 1 ] && [ "$verb" != "OK" ] && [ "$verb" != "KEEP" ]; then
    printf 'WOULD %s %s\n' "$verb" "$*"
  else
    printf '%s %s\n' "$verb" "$*"
  fi
}

contains() {
  local needle="$1"
  shift
  local item
  for item in "$@"; do
    [ "$item" = "$needle" ] && return 0
  done
  return 1
}

list_layer() {
  local layer="$1" dir
  for dir in "$SKILLS_ROOT/$layer"/*/; do
    [ -f "${dir}SKILL.md" ] && basename "$dir"
  done
}

read_enabled_heavy() {
  [ -f "$HEAVY_FILE" ] || return 0
  sed 's/^[[:space:]]*//; s/[[:space:]]*$//' "$HEAVY_FILE" | grep -v '^$' | sort -u || true
}

selected_heavy() {
  local name
  {
    if [ -f "$HEAVY_FILE" ]; then
      read_enabled_heavy
    fi
    if [ -n "$EXTRA_HEAVY" ]; then
      printf '%s\n' "$EXTRA_HEAVY"
    fi
    if [ "$ALL_HEAVY" -eq 1 ]; then
      list_layer heavy
    fi
  } | sort -u
}

BASE_SKILLS=()
CORE_SKILLS=()
HEAVY_SKILLS=()
while IFS= read -r name; do BASE_SKILLS+=("$name"); done < <(list_layer base)
while IFS= read -r name; do CORE_SKILLS+=("$name"); done < <(list_layer core)
refresh_heavy() {
  HEAVY_SKILLS=()
  local name
  while IFS= read -r name; do
    if [ -n "$name" ]; then HEAVY_SKILLS+=("$name"); fi
  done < <(selected_heavy)
}

refresh_heavy

HARNESS_DIRS=()
HARNESS_KINDS=()
DESIRED=()

add_harness() {
  HARNESS_DIRS+=("$1")
  HARNESS_KINDS+=("$2")
}

discover_harnesses() {
  HARNESS_DIRS=()
  HARNESS_KINDS=()
  add_harness "$TARGET_HOME/.claude/skills" coding
  if [ -e "$TARGET_HOME/.codex" ] || [ "$PROFILE" = "work" ]; then
    add_harness "$TARGET_HOME/.codex/skills" coding
  fi
  if [ -e "$TARGET_HOME/.cursor" ]; then
    add_harness "$TARGET_HOME/.cursor/skills" coding
  fi
  add_harness "$TARGET_HOME/.agents/skills" companion
  if [ -e "$TARGET_HOME/.gemini/antigravity-cli" ] || [ "$PROFILE" = "work" ]; then
    add_harness "$TARGET_HOME/.gemini/antigravity-cli/skills" companion
  fi
  if [ -e "$TARGET_HOME/.gemini/antigravity" ]; then
    add_harness "$TARGET_HOME/.gemini/antigravity/skills" companion
  fi
  if [ -e "$TARGET_HOME/.gemini" ]; then
    add_harness "$TARGET_HOME/.gemini/skills" companion
  fi
}

build_desired() {
  local kind="$1" name
  DESIRED=()
  if [ "$PROFILE" = "work" ]; then
    for name in "${BASE_SKILLS[@]}"; do DESIRED+=("base/$name"); done
    for name in "${CORE_SKILLS[@]}"; do DESIRED+=("core/$name"); done
    for name in ${HEAVY_SKILLS[@]+"${HEAVY_SKILLS[@]}"}; do DESIRED+=("heavy/$name"); done
  elif [ "$kind" = "coding" ]; then
    for name in "${BASE_SKILLS[@]}"; do DESIRED+=("base/$name"); done
    for name in "${CORE_SKILLS[@]}"; do DESIRED+=("core/$name"); done
    for name in ${HEAVY_SKILLS[@]+"${HEAVY_SKILLS[@]}"}; do DESIRED+=("heavy/$name"); done
  else
    DESIRED+=("base/ai-principles")
    if [ "$STUDIO_INCLUDE_CORE" -eq 1 ]; then
      for name in "${CORE_SKILLS[@]}"; do DESIRED+=("core/$name"); done
    fi
  fi
}

desired_has_name() {
  local needle="$1" entry
  for entry in "${DESIRED[@]}"; do
    [ "${entry##*/}" = "$needle" ] && return 0
  done
  return 1
}

canon_path() {
  local path="$1"
  if command -v realpath >/dev/null 2>&1; then
    realpath "$path"
  else
    python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$path"
  fi
}

resolve_link() {
  local link="$1" raw resolved
  if resolved="$(canon_path "$link" 2>/dev/null)" && [ -n "$resolved" ]; then
    printf '%s' "$resolved"
    return 0
  fi
  raw="$(readlink "$link" 2>/dev/null || true)"
  case "$raw" in
    /*) printf '%s' "$raw" ;;
    "") printf '%s' "$link" ;;
    *) printf '%s/%s' "$(cd -P "$(dirname "$link")" && pwd -P)" "$raw" ;;
  esac
}

is_legacy_target() {
  case "$1" in
    */.persona/skills/ai-principles | */.persona/skills/eng-principles) return 0 ;;
  esac
  return 1
}

is_managed_target() {
  case "$1" in
    "$SKILLS_ROOT"/*) return 0 ;;
  esac
  return 1
}

CONFLICTS=()

record_conflict() {
  CONFLICTS+=("$1")
}

preflight_harness() {
  local dir="$1" kind="$2" entry name target path resolved
  build_desired "$kind"
  for entry in "${DESIRED[@]}"; do
    name="${entry##*/}"
    target="$SKILLS_ROOT/$entry"
    path="$dir/$name"
    if [ ! -d "$target" ]; then
      record_conflict "missing skill target: $target"
      continue
    fi
    if [ -L "$path" ]; then
      resolved="$(resolve_link "$path")"
      if [ "$resolved" = "$target" ] || is_legacy_target "$resolved" || is_managed_target "$resolved"; then
        continue
      fi
      record_conflict "$path (symlink -> $resolved)"
    elif [ -e "$path" ]; then
      record_conflict "$path (real file or directory)"
    fi
  done
}

run_preflight() {
  CONFLICTS=()
  local name index item
  for name in ${HEAVY_SKILLS[@]+"${HEAVY_SKILLS[@]}"}; do
    [ -f "$SKILLS_ROOT/heavy/$name/SKILL.md" ] || record_conflict "missing heavy skill: skills/heavy/$name/SKILL.md"
  done
  for index in "${!HARNESS_DIRS[@]}"; do
    preflight_harness "${HARNESS_DIRS[$index]}" "${HARNESS_KINDS[$index]}"
  done
  if [ "${#CONFLICTS[@]}" -gt 0 ]; then
    for item in "${CONFLICTS[@]}"; do
      printf 'ERROR conflict: %s; refusing to overwrite user data\n' "$item" >&2
    done
    printf 'ERROR: preflight aborted before any change; resolve the conflicts above and rerun\n' >&2
    exit 1
  fi
}

prune_harness() {
  local dir="$1" path name resolved
  [ -d "$dir" ] || return 0
  for path in "$dir"/* "$dir"/.[!.]*; do
    [ -L "$path" ] || continue
    name="$(basename "$path")"
    resolved="$(resolve_link "$path")"
    is_managed_target "$resolved" || continue
    if ! desired_has_name "$name"; then
      action_line PRUNE "$path"
      [ "$DRY_RUN" -eq 1 ] || rm -f "$path"
    fi
  done
}

apply_harness() {
  local dir="$1" kind="$2" entry name target path resolved
  build_desired "$kind"
  [ "$DRY_RUN" -eq 1 ] || mkdir -p "$dir"
  for entry in "${DESIRED[@]}"; do
    name="${entry##*/}"
    target="$SKILLS_ROOT/$entry"
    path="$dir/$name"
    if [ -L "$path" ]; then
      resolved="$(resolve_link "$path")"
      if [ "$resolved" = "$target" ]; then
        action_line OK "$path"
      elif is_legacy_target "$resolved"; then
        action_line MIGRATE "$path -> $target"
        [ "$DRY_RUN" -eq 1 ] || ln -sfn "$target" "$path"
      elif is_managed_target "$resolved"; then
        action_line LINK "$path -> $target"
        [ "$DRY_RUN" -eq 1 ] || ln -sfn "$target" "$path"
      else
        fail "conflict: $path points outside managed skills ($resolved); refusing to replace it"
      fi
    elif [ -e "$path" ]; then
      fail "conflict: $path already exists and is not a symlink; refusing to overwrite user data"
    else
      action_line LINK "$path -> $target"
      [ "$DRY_RUN" -eq 1 ] || ln -sfn "$target" "$path"
    fi
  done
  prune_harness "$dir"
}

report_preserved() {
  local dir="$1" path name
  [ -d "$dir" ] || return 0
  for path in "$dir"/* "$dir"/.[!.]*; do
    [ -e "$path" ] || [ -L "$path" ] || continue
    name="$(basename "$path")"
    contains "$name" "${BASE_SKILLS[@]}" && continue
    contains "$name" "${CORE_SKILLS[@]}" && continue
    contains "$name" ${HEAVY_SKILLS[@]+"${HEAVY_SKILLS[@]}"} && continue
    action_line KEEP "$path (third-party)"
  done
}

activate_hooks() {
  [ -d "$REPO_ROOT/.git" ] || return 0
  [ "$TARGET_HOME" = "$HOME" ] || return 0
  if [ "$DRY_RUN" -eq 1 ]; then
    say "WOULD ACTIVATE HOOKS core.hooksPath=.githooks"
    return 0
  fi
  command -v git >/dev/null 2>&1 || return 0
  git -C "$REPO_ROOT" config core.hooksPath .githooks
  say "HOOKS core.hooksPath=.githooks"
}

write_state() {
  local file="$1" content="$2"
  if [ "$DRY_RUN" -eq 1 ]; then
    say "WOULD WRITE $file"
  else
    mkdir -p "$(dirname "$file")"
    printf '%s\n' "$content" > "$file"
    say "WRITE $file"
  fi
}

require_profile() {
  if [ -z "$PROFILE" ] && [ -f "$PROFILE_FILE" ]; then
    PROFILE="$(cat "$PROFILE_FILE")"
    say "profile: $PROFILE (from .last-profile)"
  fi
  case "$PROFILE" in
    work | studio) ;;
    "") fail "no --profile given and no .last-profile found; pass --profile <work|studio>" ;;
    *) fail "invalid profile '$PROFILE'; use work or studio" ;;
  esac
}

run_apply() {
  require_profile
  refresh_heavy
  discover_harnesses
  say "target-home: $TARGET_HOME"
  say "profile: $PROFILE dry-run: $DRY_RUN"
  local index
  run_preflight
  for index in "${!HARNESS_DIRS[@]}"; do
    apply_harness "${HARNESS_DIRS[$index]}" "${HARNESS_KINDS[$index]}"
  done
  for index in "${!HARNESS_DIRS[@]}"; do
    report_preserved "${HARNESS_DIRS[$index]}"
  done
  activate_hooks
  write_state "$PROFILE_FILE" "$PROFILE"
}

run_status() {
  refresh_heavy
  discover_harnesses
  say "target-home: $TARGET_HOME"
  say "repo-root: $REPO_ROOT"
  if [ -f "$PROFILE_FILE" ]; then
    say "last-profile: $(cat "$PROFILE_FILE")"
  else
    say "last-profile: (none)"
  fi
  local index dir path resolved name
  for index in "${!HARNESS_DIRS[@]}"; do
    dir="${HARNESS_DIRS[$index]}"
    if [ -d "$dir" ]; then
      say "harness: $dir (${HARNESS_KINDS[$index]}, present)"
    else
      say "harness: $dir (${HARNESS_KINDS[$index]}, missing)"
      continue
    fi
    for path in "$dir"/*; do
      [ -L "$path" ] || continue
      resolved="$(resolve_link "$path")"
      is_managed_target "$resolved" || continue
      say "  link: $(basename "$path") -> ${resolved#"$SKILLS_ROOT"/}"
    done
  done
  say "enabled-heavy:"
  local heavy
  heavy="$(read_enabled_heavy || true)"
  if [ -z "$heavy" ]; then
    say "  (none)"
  else
    while IFS= read -r name; do say "  $name"; done <<< "$heavy"
  fi
  say "third-party skills left untouched:"
  for index in "${!HARNESS_DIRS[@]}"; do
    dir="${HARNESS_DIRS[$index]}"
    [ -d "$dir" ] || continue
    for path in "$dir"/* "$dir"/.[!.]*; do
      [ -e "$path" ] || [ -L "$path" ] || continue
      name="$(basename "$path")"
      contains "$name" "${BASE_SKILLS[@]}" && continue
      contains "$name" "${CORE_SKILLS[@]}" && continue
      contains "$name" ${HEAVY_SKILLS[@]+"${HEAVY_SKILLS[@]}"} && continue
      say "  $path"
    done
  done
}

run_enable() {
  local name="$ENABLE_NAME" file="$HEAVY_FILE" list
  [ -n "$name" ] || fail "--enable needs a skill name"
  case "$name" in */*) fail "invalid heavy skill name '$name'";; esac
  [ -f "$SKILLS_ROOT/heavy/$name/SKILL.md" ] || fail "no such heavy skill: $name (expected skills/heavy/$name/SKILL.md)"
  EXTRA_HEAVY="$name"
  list="$(read_enabled_heavy || true)"
  if ! printf '%s\n' "$list" | grep -qx "$name"; then
    list="$(printf '%s\n%s\n' "$list" "$name" | grep -v '^$' | sort -u)"
  fi
  write_state "$file" "$list"
  say "enabled heavy: $name"
  if [ -n "$PROFILE" ] || [ -f "$PROFILE_FILE" ]; then
    run_apply
  else
    say "no profile yet; run ./scripts/install.sh --profile <work|studio> to mount it"
  fi
}

run_disable() {
  local name="$DISABLE_NAME" file="$HEAVY_FILE" list
  [ -n "$name" ] || fail "--disable needs a skill name"
  case "$name" in */*) fail "invalid heavy skill name '$name'";; esac
  if [ -f "$SKILLS_ROOT/base/$name/SKILL.md" ] || [ -f "$SKILLS_ROOT/core/$name/SKILL.md" ]; then
    fail "--disable only accepts heavy skills; '$name' is a base/core skill"
  fi
  [ -f "$SKILLS_ROOT/heavy/$name/SKILL.md" ] || fail "no such heavy skill: $name (expected skills/heavy/$name/SKILL.md)"
  if [ -f "$file" ]; then
    list="$(read_enabled_heavy | grep -v -x "$name" || true)"
    write_state "$file" "$list"
  else
    say "no .enabled-heavy file; nothing to persist"
  fi
  if [ -f "$PROFILE_FILE" ] && [ -z "$PROFILE" ]; then
    PROFILE="$(cat "$PROFILE_FILE")"
  fi
  discover_harnesses
  local index dir path resolved
  for index in "${!HARNESS_DIRS[@]}"; do
    dir="${HARNESS_DIRS[$index]}"
    [ -d "$dir" ] || continue
    path="$dir/$name"
    if [ -L "$path" ]; then
      resolved="$(resolve_link "$path")"
      if is_managed_target "$resolved"; then
        action_line PRUNE "$path"
        [ "$DRY_RUN" -eq 1 ] || rm -f "$path"
      fi
    fi
  done
  say "disabled heavy: $name"
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --profile)
      [ "$#" -ge 2 ] || fail "--profile needs a value"
      PROFILE="$2"
      shift 2
      ;;
    --enable)
      [ "$#" -ge 2 ] || fail "--enable needs a value"
      ENABLE_NAME="$2"
      ACTION="enable"
      shift 2
      ;;
    --disable)
      [ "$#" -ge 2 ] || fail "--disable needs a value"
      DISABLE_NAME="$2"
      ACTION="disable"
      shift 2
      ;;
    --all-heavy)
      ALL_HEAVY=1
      shift
      ;;
    --studio-include-core)
      STUDIO_INCLUDE_CORE=1
      shift
      ;;
    --status)
      ACTION="status"
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --target-home)
      [ "$#" -ge 2 ] || fail "--target-home needs a value"
      TARGET_HOME="$2"
      shift 2
      ;;
    --help | -h)
      usage
      exit 0
      ;;
    *)
      fail "unknown argument '$1' (see --help)"
      ;;
  esac
done

case "${PROFILE:-}" in
  "" | work | studio) ;;
  *) fail "invalid profile '$PROFILE'; use work or studio" ;;
esac

if [ -n "$ENABLE_NAME" ] && [ -n "$DISABLE_NAME" ]; then
  fail "choose either --enable or --disable, not both"
fi

case "$ACTION" in
  status) run_status ;;
  enable) run_enable ;;
  disable) run_disable ;;
  apply) run_apply ;;
esac
