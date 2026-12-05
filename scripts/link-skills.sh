#!/usr/bin/env bash
set -euo pipefail

# Generic installer for ZAgentic skills across agent CLIs.
#
# This script was originally Claude-only and called "link-skills.sh" (it
# symlinked skills into ~/.claude/skills). It now installs into any of the
# supported agent skill directories, either by symlink (live, dev-friendly)
# or by copy (snapshot, Windows-safe).
#
# Usage:
#   link-skills.sh                          # install into every detected platform
#   link-skills.sh --platform workbuddy     # only WorkBuddy
#   link-skills.sh --platform codex,opencode  # several (comma-separated)
#   link-skills.sh --method copy            # copy instead of symlink
#   link-skills.sh --dry-run                # show what would happen, change nothing
#   link-skills.sh --help
#
# Supported platforms -> skill directory:
#   claude    ~/.claude/skills
#   codex     ~/.codex/skills
#   opencode  ~/.config/opencode/skills (under XDG_CONFIG_HOME if set)
#   workbuddy ~/.workbuddy/skills
#   qianwen   ~/.qwenworkcn/skills  (千问办公 / QwenWork; international edition
#             falls back to ~/.qwenwork/skills)
#
# Method:
#   copy     (default) copy each skill folder into the target dir. Robust on
#            Windows, immune to repo edits, good for a versioned snapshot.
#   symlink  link each skill folder back to this repo. Live updates while you
#            edit in the repo; falls back to copy automatically if the OS
#            refuses to create symlinks (e.g. Windows without Developer Mode).
#
# Uninstall is handled centrally by scripts/zagentic-skills-list — delete each
# listed directory from the agent's skills dir. This script only installs.

REPO="$(cd "$(dirname "$0")/.." && pwd)"

# 千问办公 (QwenWork): the CN edition keeps user skills in ~/.qwenworkcn; the
# international edition would use ~/.qwenwork. Detected once, at script start.
QIANWEN_DIR="$HOME/.qwenworkcn"
[[ -d "$QIANWEN_DIR" ]] || QIANWEN_DIR="$HOME/.qwenwork"

PLATFORMS=(
  claude:"$HOME/.claude/skills"
  codex:"$HOME/.codex/skills"
  opencode:"${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
  workbuddy:"$HOME/.workbuddy/skills"
  qianwen:"$QIANWEN_DIR/skills"
)

WANT_PLATFORMS=""
METHOD="copy"
DRY_RUN=0

usage() {
  # Help = the whole leading comment block, content-delimited: from the first
  # `# ` line to the first non-comment line. Never a line range — editing the
  # header cannot silently truncate the help text.
  awk '/^# /{f=1} f && !/^#/ {exit} f {print substr($0, 3)}' "$0"
  exit 0
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --platform) WANT_PLATFORMS="$2"; shift 2 ;;
    --method)   METHOD="$2"; shift 2 ;;
    --dry-run)  DRY_RUN=1; shift ;;
    -h|--help)  usage ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

case "$METHOD" in
  symlink|copy) ;;
  *) echo "error: --method must be 'symlink' or 'copy'" >&2; exit 1 ;;
esac

# ---- resolve which platforms to act on ----
declare -a ACT_NAMES=() ACT_DIRS=()
if [[ -z "$WANT_PLATFORMS" ]]; then
  # default: every platform dir that already exists (never create unwanted ones)
  for entry in "${PLATFORMS[@]}"; do
    name="${entry%%:*}"; dir="${entry#*:}"
    [[ -d "$dir" ]] && { ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); }
  done
  if [[ ${#ACT_DIRS[@]} -eq 0 ]]; then
    echo "error: no agent skill directory found. Use --platform <claude|codex|opencode|workbuddy|qianwen> to pick one." >&2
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
    [[ $found -eq 1 ]] || { echo "error: unknown platform '$r' (use claude|codex|opencode|workbuddy|qianwen)" >&2; exit 1; }
  done
fi

run() {
  if [[ $DRY_RUN -eq 1 ]]; then echo "[dry-run] $*"; else "$@"; fi
}

if [[ $DRY_RUN -eq 1 ]]; then
  echo "ZAgentic skills -> previewing '$METHOD' into:"
else
  echo "ZAgentic skills -> installing via '$METHOD' into:"
fi
for i in "${!ACT_NAMES[@]}"; do
  printf '  %s (%s)\n' "${ACT_NAMES[$i]}" "${ACT_DIRS[$i]}"
  [[ -n "$WANT_PLATFORMS" ]] && run mkdir -p "${ACT_DIRS[$i]}"   # create only when explicitly requested
done
echo

total=0
while IFS= read -r -d '' skill_md; do
  src="$(dirname "$skill_md")"
  name="$(basename "$src")"
  for i in "${!ACT_DIRS[@]}"; do
    dir="${ACT_DIRS[$i]}"
    target="$dir/$name"

    # guard: never write back into the repo's own skills tree
    if [[ -d "$dir" && "$(cd "$dir" && pwd)/" == "$REPO/"* ]]; then
      echo "  ! skip $name -> $dir (would write into the repo itself)" >&2
      continue
    fi

    # Replace any pre-existing target directly. The whole set is treated
    # as a single snapshot: if a skill has been renamed, removed, or its
    # content diverged from the repo, the previous copy is discarded.
    # Use --method symlink to make this section a no-op (symlink target
    # is overwritten in place below).
    if [[ -e "$target" ]] || [[ -L "$target" ]]; then
      run rm -rf "$target"
    fi

    if [[ "$METHOD" == symlink ]]; then
      if run ln -sfn "$src" "$target" 2>/dev/null; then
        echo "  linked $name -> $src"
      else
        run cp -r "$src" "$target"
        echo "  linked $name -> $src (symlink refused by OS, used copy)"
      fi
    else
      run cp -r "$src" "$target"
      echo "  copied $name -> $target"
    fi
  done
  total=$((total+1))
done < <(find "$REPO/skills" "$REPO/personal" -name SKILL.md -not -path '*/node_modules/*' -print0)

echo
if [[ $DRY_RUN -eq 1 ]]; then
  echo "dry run. planned ${total} skills across ${#ACT_DIRS[@]} platform(s)."
else
  echo "done. installed ${total} skills across ${#ACT_DIRS[@]} platform(s)."
  echo "remember to reload the agent (e.g. /reload-plugins in WorkBuddy, or restart 千问办公/QwenWork) to pick up changes."
fi
