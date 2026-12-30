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
#   link-maintainer-skills.sh --qianwen-identity <name|path>  # pick a 千问办公 identity dir
#   link-maintainer-skills.sh --dry-run             # print actions, change nothing
#   link-maintainer-skills.sh --help
#
# Supported platforms -> skill directory (same as link-skills.sh):
#   claude    ~/.claude/skills
#   codex     ~/.codex/skills
#   workbuddy ~/.workbuddy/skills
#   qianwen   resolved by scripts/qianwen-skills-dir.sh: macOS flat
#             ~/.qwenworkcn/skills (international ~/.qwenwork/skills); Windows
#             identity-scoped ~/.qwenworkcn/v<N>/<slot>/identities/<identity>/skills
#             — the flat dir is invisible there, so there is no flat fallback.
#
# Method: rsync copy (snapshot). Idempotent: re-running refreshes the copies.
# Never deletes anything outside the named maintainer skill directories.

REPO="$(cd "$(dirname "$0")/.." && pwd)"
RESOLVER="$REPO/scripts/qianwen-skills-dir.sh"

WANT_PLATFORMS=""
DRY_RUN=0
QIANWEN_IDENTITY=""

usage() {
  awk '/^# /{f=1} f && !/^#/ {exit} f {print substr($0, 3)}' "$0"
  exit 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --platform) WANT_PLATFORMS="$2"; shift 2 ;;
    --qianwen-identity) QIANWEN_IDENTITY="$2"; shift 2 ;;
    --dry-run)  DRY_RUN=1; shift ;;
    -h|--help)  usage ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

# ---- resolve the 千问办公 skills directory (platform-aware, see link-skills.sh) ----
# "$BASH" not bare `bash` (WindowsApps alias stalls — see link-skills.sh).
QIANWEN_DIR=""
if [[ -n "$QIANWEN_IDENTITY" ]]; then
  QIANWEN_DIR="$("$BASH" "$RESOLVER" --identity "$QIANWEN_IDENTITY")" || QIANWEN_DIR=""
else
  QIANWEN_DIR="$("$BASH" "$RESOLVER")" || QIANWEN_DIR=""
fi

PLATFORMS=(
  claude:"$HOME/.claude/skills"
  codex:"$HOME/.codex/skills"
  workbuddy:"$HOME/.workbuddy/skills"
  qianwen:"$QIANWEN_DIR"
)

declare -a ACT_NAMES=() ACT_DIRS=()
if [[ -z "$WANT_PLATFORMS" ]]; then
  for entry in "${PLATFORMS[@]}"; do
    name="${entry%%:*}"; dir="${entry#*:}"
    [[ -n "$dir" ]] && [[ -d "$dir" ]] && { ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); }
  done
  # Failed qianwen resolution must not vanish silently (see link-skills.sh).
  if [[ -z "$QIANWEN_DIR" ]]; then
    echo "note: skipped qianwen — its skills directory could not be resolved (reason above from scripts/qianwen-skills-dir.sh); start 千问办公 and sign in once, or pass --qianwen-identity <name>." >&2
  fi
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
        if [[ "$name" == qianwen && -z "$dir" ]]; then
          echo "error: cannot install for 'qianwen': its skills directory could not be resolved (resolver message above). On Windows start 千问办公 and sign in once; with several identities pass --qianwen-identity <name|path>." >&2
          exit 1
        fi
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
if [[ $total -eq 0 ]]; then
  # Fail loudly: zero means broken layout or a hijacked non-GNU `find.exe`
  # (Windows PATH pollution), never a successful no-op. See link-skills.sh.
  echo "error: found 0 maintainer skills under $REPO/maintainer — nothing installed. On Windows check that GNU find (Git Bash usr/bin) precedes System32 in PATH." >&2
  exit 1
fi
echo "done. ${total} maintainer skill(s) across ${#ACT_DIRS[@]} platform(s)."
echo "ordinary install (link-skills.sh) never installs these; reload the agent to pick up changes."
echo "千问办公/QwenWork: identity-scoped installs (Windows layout) are live-scanned — no restart needed; flat-dir installs (macOS layout) may need an app restart."
