#!/usr/bin/env bash
set -euo pipefail
unset CDPATH

REPO_ROOT="$(cd -P "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)"
SKILLS_ROOT="$REPO_ROOT/skills"
STATE_DIR="${AETHER_FORGE_STATE_DIR:-$REPO_ROOT}"
PROFILE_FILE="$STATE_DIR/.last-profile"
ENABLED_FILE="$STATE_DIR/.enabled-skills"
DISABLED_FILE="$STATE_DIR/.disabled-skills"
ALL_FILE="$STATE_DIR/.all-skills"
TARGET_HOME="${HOME}"

PROFILE=""
ACTION="apply"
DRY_RUN=0
ENABLE_NAME=""
DISABLE_NAME=""
ALL_FLAG=0

DEFAULT_SKILLS=(
  poteto-mode
  poteto-help
  sharpen
  bro
  create-verification-skill
  maintain-verification-skill
  grill-with-docs
  research
  improve-codebase-architecture
  to-spec
  to-tickets
)

RULES_DIR="$TARGET_HOME/.claude/rules"
RULE_FILE="$RULES_DIR/aether-forge.md"
RULE_MARKER="<!-- managed by Aether_Forge; remove with scripts/install.sh --uninstall-rules -->"

usage() {
  cat <<'EOF'
用法 / Usage:
  ./scripts/install.sh [--profile <work|studio>] [--dry-run] [--target-home <dir>]
  ./scripts/install.sh --enable <skill> [--profile <work|studio>]
  ./scripts/install.sh --disable <skill> [--profile <work|studio>]
  ./scripts/install.sh --all [--profile <work|studio>]
  ./scripts/install.sh --uninstall-rules [--dry-run] [--target-home <dir>]
  ./scripts/install.sh --status [--target-home <dir>]

选项 / Flags:
  --profile <work|studio>     向后兼容参数；两种 profile 都挂载同一套默认技能
  --enable <name>             启用额外技能并持久化到 .enabled-skills
  --disable <name>            停用技能（含默认 11 个）并持久化到 .disabled-skills
  --all                       挂载全部顶层技能并持久化 .all-skills
  --uninstall-rules           移除 Claude Code 的托管常驻规则文件
  --status                    打印目标 home、harness、选择状态、软链与第三方技能
  --dry-run                   只打印动作，不落任何改动
  --target-home <dir>         覆盖 $HOME（用于测试）
  AETHER_FORGE_STATE_DIR      覆盖状态文件目录（默认仓库根）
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
  local needle="$1" item
  shift
  for item in "$@"; do
    [ "$item" = "$needle" ] && return 0
  done
  return 1
}

resolve_link() {
  local link="$1" raw
  if raw="$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$link" 2>/dev/null)" && [ -n "$raw" ]; then
    printf '%s' "$raw"
    return 0
  fi
  raw="$(readlink "$link" 2>/dev/null || true)"
  case "$raw" in
    "") printf '%s' "$link" ;;
    /*) printf '%s' "$raw" ;;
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

ALL_NAMES=()
ALL_SOURCES=()
SCAN_SOURCES=(mattpocock pstack)

discover_all_skills() {
  ALL_NAMES=()
  ALL_SOURCES=()
  local source dir name
  for source in "${SCAN_SOURCES[@]}"; do
    for dir in "$SKILLS_ROOT/$source"/*/; do
      [ -d "$dir" ] || continue
      [ -f "${dir}SKILL.md" ] || continue
      name="$(basename "$dir")"
      if contains "$name" ${ALL_NAMES[@]+"${ALL_NAMES[@]}"}; then
        fail "duplicate skill name '$name' across skills/{${SCAN_SOURCES[*]}}"
      fi
      ALL_NAMES+=("$name")
      ALL_SOURCES+=("$source")
    done
  done
  if [ "${#ALL_NAMES[@]}" -eq 0 ]; then
    fail "no skills found under $SKILLS_ROOT/{mattpocock,pstack}"
  fi
}

all_source_for_name() {
  local needle="$1" index
  for index in "${!ALL_NAMES[@]}"; do
    if [ "${ALL_NAMES[$index]}" = "$needle" ]; then
      printf '%s' "${ALL_SOURCES[$index]}"
      return 0
    fi
  done
  return 1
}

read_name_list() {
  local file="$1"
  [ -f "$file" ] || return 0
  sed 's/^[[:space:]]*//; s/[[:space:]]*$//' "$file" | grep -v '^$' | sort -u || true
}

list_remove() {
  local needle="$1" item
  shift
  for item in ${1+"$@"}; do
    [ "$item" = "$needle" ] || printf '%s\n' "$item"
  done
}

list_add() {
  local needle="$1" item
  shift
  { for item in ${1+"$@"}; do printf '%s\n' "$item"; done; printf '%s\n' "$needle"; } | grep -v '^$' | sort -u
}

DESIRED_NAMES=()
ENABLED_LIST=()
DISABLED_LIST=()
ALL_MODE=0

build_selection() {
  DESIRED_NAMES=()
  local enabled_raw disabled_raw all_marker name index selected
  enabled_raw="$(read_name_list "$ENABLED_FILE" || true)"
  disabled_raw="$(read_name_list "$DISABLED_FILE" || true)"
  all_marker="$( [ -f "$ALL_FILE" ] && cat "$ALL_FILE" || true )"

  ENABLED_LIST=()
  while IFS= read -r name; do [ -n "$name" ] && ENABLED_LIST+=("$name"); done <<< "$enabled_raw"
  DISABLED_LIST=()
  while IFS= read -r name; do [ -n "$name" ] && DISABLED_LIST+=("$name"); done <<< "$disabled_raw"
  ALL_MODE=0
  [ "$all_marker" = "all" ] && ALL_MODE=1

  if [ -n "$ENABLE_NAME" ] || [ -n "$DISABLE_NAME" ]; then
    if [ -n "$ENABLE_NAME" ] && [ -n "$DISABLE_NAME" ] && [ "$ENABLE_NAME" = "$DISABLE_NAME" ]; then
      fail "cannot --enable and --disable the same skill '$ENABLE_NAME'"
    fi
    if [ -n "$ENABLE_NAME" ]; then
      all_source_for_name "$ENABLE_NAME" >/dev/null || fail "no such skill: $ENABLE_NAME"
      if [ "${#DISABLED_LIST[@]}" -gt 0 ]; then
        local tmp=()
        while IFS= read -r name; do [ -n "$name" ] && tmp+=("$name"); done < <(list_remove "$ENABLE_NAME" "${DISABLED_LIST[@]}")
        DISABLED_LIST=()
        DISABLED_LIST=(${tmp[@]+"${tmp[@]}"})
      fi
      if [ "${#ENABLED_LIST[@]}" -gt 0 ]; then
        local joined
        joined="$(list_add "$ENABLE_NAME" "${ENABLED_LIST[@]}")"
        ENABLED_LIST=()
        while IFS= read -r name; do [ -n "$name" ] && ENABLED_LIST+=("$name"); done <<< "$joined"
      else
        ENABLED_LIST=("$ENABLE_NAME")
      fi
    fi
    if [ -n "$DISABLE_NAME" ]; then
      all_source_for_name "$DISABLE_NAME" >/dev/null || fail "no such skill: $DISABLE_NAME"
      if [ "${#ENABLED_LIST[@]}" -gt 0 ]; then
        local joined
        joined="$(list_remove "$DISABLE_NAME" "${ENABLED_LIST[@]}" || true)"
        ENABLED_LIST=()
        while IFS= read -r name; do [ -n "$name" ] && ENABLED_LIST+=("$name"); done <<< "$joined"
      fi
      if [ "${#DISABLED_LIST[@]}" -gt 0 ]; then
        local joined
        joined="$(list_add "$DISABLE_NAME" "${DISABLED_LIST[@]}")"
        DISABLED_LIST=()
        while IFS= read -r name; do [ -n "$name" ] && DISABLED_LIST+=("$name"); done <<< "$joined"
      else
        DISABLED_LIST=("$DISABLE_NAME")
      fi
    fi
  fi
  if [ "$ALL_FLAG" -eq 1 ]; then
    ALL_MODE=1
    if [ -z "$DISABLE_NAME" ]; then
      DISABLED_LIST=()
    fi
  fi

  if [ "$ALL_MODE" -eq 1 ]; then
    for name in "${ALL_NAMES[@]}"; do
      if ! contains "$name" ${DISABLED_LIST[@]+"${DISABLED_LIST[@]}"}; then
        DESIRED_NAMES+=("$name")
      fi
    done
  else
    for name in "${DEFAULT_SKILLS[@]}"; do
      if ! contains "$name" ${DISABLED_LIST[@]+"${DISABLED_LIST[@]}"}; then
        DESIRED_NAMES+=("$name")
      fi
    done
    for name in ${ENABLED_LIST[@]+"${ENABLED_LIST[@]}"}; do
      if contains "$name" ${DISABLED_LIST[@]+"${DISABLED_LIST[@]}"}; then
        continue
      fi
      if ! contains "$name" ${DESIRED_NAMES[@]+"${DESIRED_NAMES[@]}"}; then
        DESIRED_NAMES+=("$name")
      fi
    done
  fi
  if [ "${#DESIRED_NAMES[@]}" -eq 0 ]; then
    fail "selection is empty; enable at least one skill"
  fi
}

desired_has_name() {
  local needle="$1" name
  for name in ${DESIRED_NAMES[@]+"${DESIRED_NAMES[@]}"}; do
    [ "$name" = "$needle" ] && return 0
  done
  return 1
}

desired_target_for_name() {
  local needle="$1" source
  source="$(all_source_for_name "$needle")" || return 1
  printf '%s/%s/%s' "$SKILLS_ROOT" "$source" "$needle"
}

HARNESS_DIRS=()

add_harness() {
  local dir="$1" existing
  for existing in ${HARNESS_DIRS[@]+"${HARNESS_DIRS[@]}"}; do
    [ "$existing" = "$dir" ] && return 0
  done
  HARNESS_DIRS+=("$dir")
}

discover_harnesses() {
  HARNESS_DIRS=()
  add_harness "$TARGET_HOME/.claude/skills"
  if [ -e "$TARGET_HOME/.codex" ] || [ "$PROFILE" = "work" ]; then
    add_harness "$TARGET_HOME/.codex/skills"
  fi
  if [ -e "$TARGET_HOME/.cursor" ]; then
    add_harness "$TARGET_HOME/.cursor/skills"
  fi
  add_harness "$TARGET_HOME/.agents/skills"
  if [ -e "$TARGET_HOME/.gemini/antigravity-cli" ] || [ "$PROFILE" = "work" ]; then
    add_harness "$TARGET_HOME/.gemini/antigravity-cli/skills"
  fi
  if [ -e "$TARGET_HOME/.gemini/antigravity" ]; then
    add_harness "$TARGET_HOME/.gemini/antigravity/skills"
  fi
  if [ -e "$TARGET_HOME/.gemini/config" ]; then
    add_harness "$TARGET_HOME/.gemini/config/skills"
  fi
  if [ -e "$TARGET_HOME/.gemini" ] || [ "$PROFILE" = "work" ]; then
    add_harness "$TARGET_HOME/.gemini/skills"
  fi
}

CONFLICTS=()

record_conflict() {
  CONFLICTS+=("$1")
}

run_preflight() {
  CONFLICTS=()
  local index dir name target path resolved item
  for name in "${DESIRED_NAMES[@]}"; do
    dir="$(desired_target_for_name "$name")"
    [ -f "$dir/SKILL.md" ] || record_conflict "missing skill target: $dir/SKILL.md"
  done
  for dir in "${HARNESS_DIRS[@]}"; do
    for name in "${DESIRED_NAMES[@]}"; do
      target="$(desired_target_for_name "$name")"
      path="$dir/$name"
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
  done
  if [ -e "$RULE_FILE" ] || [ -L "$RULE_FILE" ]; then
    if [ -L "$RULE_FILE" ] || [ ! -f "$RULE_FILE" ] || ! grep -qF "$RULE_MARKER" "$RULE_FILE" 2>/dev/null; then
      record_conflict "$RULE_FILE (existing unmanaged rule file)"
    fi
  fi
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
    desired_has_name "$name" && continue
    resolved="$(resolve_link "$path")"
    if is_managed_target "$resolved" || is_legacy_target "$resolved"; then
      action_line PRUNE "$path"
      [ "$DRY_RUN" -eq 1 ] || rm -f "$path"
    fi
  done
}

apply_harness() {
  local dir="$1" name target path resolved
  [ "$DRY_RUN" -eq 1 ] || mkdir -p "$dir"
  for name in "${DESIRED_NAMES[@]}"; do
    target="$(desired_target_for_name "$name")"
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
  local dir="$1" path name resolved
  [ -d "$dir" ] || return 0
  for path in "$dir"/* "$dir"/.[!.]*; do
    [ -e "$path" ] || [ -L "$path" ] || continue
    name="$(basename "$path")"
    desired_has_name "$name" && continue
    if [ -L "$path" ]; then
      resolved="$(resolve_link "$path")"
      if is_managed_target "$resolved" || is_legacy_target "$resolved"; then
        continue
      fi
    fi
    action_line KEEP "$path (third-party)"
  done
}

activate_hooks() {
  [ -e "$REPO_ROOT/.git" ] || return 0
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
  local file="$1" content="$2" existing=""
  if [ -f "$file" ]; then
    existing="$(cat "$file")"
  fi
  if [ "$existing" = "$content" ] && { [ -f "$file" ] || [ -z "$content" ]; }; then
    say "OK $file (unchanged)"
    return 0
  fi
  if [ "$DRY_RUN" -eq 1 ]; then
    say "WOULD WRITE $file"
  else
    mkdir -p "$(dirname "$file")"
    if [ -z "$content" ]; then
      : > "$file"
    else
      printf '%s\n' "$content" > "$file"
    fi
    say "WRITE $file"
  fi
}

persist_state() {
  local content
  content="$(printf '%s\n' ${ENABLED_LIST[@]+"${ENABLED_LIST[@]}"} | grep -v '^$' | sort -u || true)"
  write_state "$ENABLED_FILE" "$content"
  content="$(printf '%s\n' ${DISABLED_LIST[@]+"${DISABLED_LIST[@]}"} | grep -v '^$' | sort -u || true)"
  write_state "$DISABLED_FILE" "$content"
  if [ "$ALL_MODE" -eq 1 ]; then
    write_state "$ALL_FILE" "all"
  fi
}

require_profile() {
  if [ -z "$PROFILE" ] && [ -f "$PROFILE_FILE" ]; then
    PROFILE="$(cat "$PROFILE_FILE")"
    say "profile: $PROFILE (from .last-profile)"
  fi
  if [ -z "$PROFILE" ]; then
    PROFILE="work"
  fi
  case "$PROFILE" in
    work | studio) ;;
    *) fail "invalid profile '$PROFILE'; use work or studio" ;;
  esac
}

rule_content() {
  cat <<'EOF'
<!-- managed by Aether_Forge; remove with scripts/install.sh --uninstall-rules -->
# Aether Forge rule
For engineering work in a git repo (code changes, debugging, experiments, PRs), read the `poteto-mode` skill first and follow it.
Skip this for quick questions.
EOF
}

apply_rule_file() {
  local content existing=""
  content="$(rule_content)"
  if [ -f "$RULE_FILE" ]; then
    existing="$(cat "$RULE_FILE")"
  fi
  if [ "$existing" = "$content" ]; then
    action_line OK "$RULE_FILE"
    return 0
  fi
  action_line WRITE "$RULE_FILE"
  if [ "$DRY_RUN" -eq 1 ]; then
    return 0
  fi
  mkdir -p "$RULES_DIR"
  printf '%s\n' "$content" > "$RULE_FILE"
}

run_uninstall_rules() {
  if [ -e "$RULE_FILE" ] || [ -L "$RULE_FILE" ]; then
    if [ -L "$RULE_FILE" ] || [ ! -f "$RULE_FILE" ] || ! grep -qF "$RULE_MARKER" "$RULE_FILE" 2>/dev/null; then
      fail "refusing to remove unmanaged file: $RULE_FILE"
    fi
    if [ "$DRY_RUN" -eq 1 ]; then
      say "WOULD REMOVE $RULE_FILE"
    else
      rm -f "$RULE_FILE"
      say "REMOVE $RULE_FILE"
    fi
  else
    say "OK $RULE_FILE (absent)"
  fi
}

run_apply() {
  require_profile
  discover_all_skills
  build_selection
  discover_harnesses
  say "target-home: $TARGET_HOME"
  say "profile: $PROFILE dry-run: $DRY_RUN"
  say "all-mode: $ALL_MODE selected: ${#DESIRED_NAMES[@]}/${#ALL_NAMES[@]}"
  local index
  run_preflight
  for index in "${!HARNESS_DIRS[@]}"; do
    apply_harness "${HARNESS_DIRS[$index]}"
  done
  for index in "${!HARNESS_DIRS[@]}"; do
    report_preserved "${HARNESS_DIRS[$index]}"
  done
  apply_rule_file
  activate_hooks
  persist_state
  write_state "$PROFILE_FILE" "$PROFILE"
}

run_status() {
  if [ -z "$PROFILE" ] && [ -f "$PROFILE_FILE" ]; then
    PROFILE="$(cat "$PROFILE_FILE")"
  fi
  discover_all_skills
  build_selection
  discover_harnesses
  say "target-home: $TARGET_HOME"
  say "repo-root: $REPO_ROOT"
  if [ -f "$PROFILE_FILE" ]; then
    say "last-profile: $(cat "$PROFILE_FILE")"
  else
    say "last-profile: (none)"
  fi
  say "all-mode: $ALL_MODE"
  say "selected: ${#DESIRED_NAMES[@]}/${#ALL_NAMES[@]}"
  say "enabled: $(printf '%s ' ${ENABLED_LIST[@]+"${ENABLED_LIST[@]}"})"
  say "disabled: $(printf '%s ' ${DISABLED_LIST[@]+"${DISABLED_LIST[@]}"})"
  local dir path resolved name index
  for index in "${!HARNESS_DIRS[@]}"; do
    dir="${HARNESS_DIRS[$index]}"
    if [ -d "$dir" ]; then
      say "harness: $dir (present)"
    else
      say "harness: $dir (missing)"
      continue
    fi
    for path in "$dir"/*; do
      [ -L "$path" ] || continue
      resolved="$(resolve_link "$path")"
      is_managed_target "$resolved" || continue
      say "  link: $(basename "$path") -> ${resolved#"$SKILLS_ROOT"/}"
    done
  done
  say "third-party skills left untouched:"
  local shown=0
  for index in "${!HARNESS_DIRS[@]}"; do
    dir="${HARNESS_DIRS[$index]}"
    [ -d "$dir" ] || continue
    for path in "$dir"/* "$dir"/.[!.]*; do
      [ -e "$path" ] || [ -L "$path" ] || continue
      name="$(basename "$path")"
      desired_has_name "$name" && continue
      if [ -L "$path" ]; then
        resolved="$(resolve_link "$path")"
        if is_managed_target "$resolved" || is_legacy_target "$resolved"; then
          continue
        fi
      fi
      say "  $path"
      shown=1
    done
  done
  [ "$shown" -eq 1 ] || say "  (none)"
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
      shift 2
      ;;
    --disable)
      [ "$#" -ge 2 ] || fail "--disable needs a value"
      DISABLE_NAME="$2"
      shift 2
      ;;
    --all)
      ALL_FLAG=1
      shift
      ;;
    --all-heavy)
      say "note: --all-heavy is deprecated; use --all"
      ALL_FLAG=1
      shift
      ;;
    --studio-include-core)
      say "note: --studio-include-core is deprecated; all harnesses share one selection"
      shift
      ;;
    --status)
      ACTION="status"
      shift
      ;;
    --uninstall-rules)
      ACTION="uninstall-rules"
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

RULES_DIR="$TARGET_HOME/.claude/rules"
RULE_FILE="$RULES_DIR/aether-forge.md"

case "${PROFILE:-}" in
  "" | work | studio) ;;
  *) fail "invalid profile '$PROFILE'; use work or studio" ;;
esac

case "$ACTION" in
  status) run_status ;;
  apply) run_apply ;;
  uninstall-rules) run_uninstall_rules ;;
esac
