#!/usr/bin/env bash
set -euo pipefail

# Maintainer-only installer for ZAgentic's `maintainer/` tree.
#
# Companion to link-skills.sh, which installs the PUBLIC `skills/` + `personal/`
# trees and never touches `maintainer/`. This script installs ONLY the maintainer
# tree (zj-best-practices-distill, zj-merge-skill-pair, zj-merge-skills-wave).
# The two installers are deliberately separate: the ordinary install path stays
# byte-for-byte unchanged (C3 scoping verdict).
#
# Usage:
#   link-maintainer-skills.sh                       # install into every detected platform
#   link-maintainer-skills.sh --platform workbuddy  # only WorkBuddy
#   link-maintainer-skills.sh --platform claude,codex
#   link-maintainer-skills.sh --dry-run             # print actions, change nothing
#   link-maintainer-skills.sh --help
#
# Supported platforms -> skill directory (same as link-skills.sh):
#   claude    ~/.claude/skills
#   codex     ~/.codex/skills
#   workbuddy ~/.workbuddy/skills
#   qianwen   ~/.qwenworkcn/skills (falls back to ~/.qwenwork/skills)
#
# Method: rsync copy (snapshot). Idempotent: re-running refreshes the copies.
# Never deletes anything outside the named maintainer skill directories.

REPO="$(cd "$(dirname "$0")/.." && pwd)"
QIANWEN_DIR="$HOME/.qwenworkcn"
[[ -d "$QIANWEN_DIR" ]] || QIANWEN_DIR="$HOME/.qwenwork"

PLATFORMS=(
  claude:"$HOME/.claude/skills"
  codex:"$HOME/.codex/skills"
  workbuddy:"$HOME/.workbuddy/skills"
  qianwen:"$QIANWEN_DIR/skills"
)

WANT_PLATFORMS=""
DRY_RUN=0

usage() {
  awk '/^# /{f=1} f && !/^#/ {exit} f {print substr($0, 3)}' "$0"
  exit 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --platform) WANT_PLATFORMS="$2"; shift 2 ;;
    --dry-run)  DRY_RUN=1; shift ;;
    -h|--help)  usage ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

declare -a ACT_NAMES=() ACT_DIRS=()
if [[ -z "$WANT_PLATFORMS" ]]; then
  for entry in "${PLATFORMS[@]}"; do
    name="${entry%%:*}"; dir="${entry#*:}"
    [[ -d "$dir" ]] && { ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); }
  done
  if [[ ${#ACT_DIRS[@]} -eq 0 ]]; then
    echo "error: no agent skill directory found. Use --platform <claude|codex|workbuddy|qianwen>." >&2
    exit 1
  fi
else
  IFS=',' read -ra req <<< "$WANT_PLATFORMS"
  for r in "${req[@]}"; do
    found=0
    for entry in "${PLATFORMS[@]}"; do
      name="${entry%%:*}"; dir="${entry#*:}"
      if [[ "$name" == "$r" ]]; then
        ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); found=1; break
      fi
    done
    [[ $found -eq 1 ]] || { echo "error: unknown platform '$r'" >&2; exit 1; }
  done
fi

echo "ZAgentic MAINTAINER skills -> installing into:"
for i in "${!ACT_NAMES[@]}"; do
  printf '  %s (%s)\n' "${ACT_NAMES[$i]}" "${ACT_DIRS[$i]}"
done
echo

total=0
while IFS= read -r -d '' skill_md; do
  src="$(dirname "$skill_md")"
  name="$(basename "$src")"
  for i in "${!ACT_DIRS[@]}"; do
    dir="${ACT_DIRS[$i]}"
    target="$dir/$name"
    # guard: never write back into the repo
    if [[ "$(cd "$dir" && pwd)/" == "$REPO/"* ]]; then
      echo "  ! skip $name -> $dir (would write into the repo itself)" >&2
      continue
    fi
    if [[ $DRY_RUN -eq 1 ]]; then
      echo "  [dry-run] rsync -a --exclude '__pycache__' --exclude '*.pyc' $src/ $target/"
    else
      mkdir -p "$target"
      rsync -a --exclude '__pycache__' --exclude '*.pyc' "$src/" "$target/"
      echo "  installed $name -> $target"
    fi
  done
  total=$((total+1))
done < <(find "$REPO/maintainer" -name SKILL.md -not -path '*/node_modules/*' -print0)

echo
echo "done. ${total} maintainer skill(s) across ${#ACT_DIRS[@]} platform(s)."
echo "ordinary install (link-skills.sh) never installs these; reload the agent to pick up changes."
