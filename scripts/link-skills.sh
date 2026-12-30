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
#   link-skills.sh --qianwen-identity <name|path>  # pick a 千问办公 identity dir
#   link-skills.sh --dry-run                # show what would happen, change nothing
#   link-skills.sh --help
#
# Supported platforms -> skill directory:
#   claude    ~/.claude/skills
#   codex     ~/.codex/skills
#   opencode  ~/.config/opencode/skills (under XDG_CONFIG_HOME if set)
#   workbuddy ~/.workbuddy/skills
#   qianwen   resolved by scripts/qianwen-skills-dir.sh, which knows the two
#             layouts: macOS keeps the flat ~/.qwenworkcn/skills (international
#             edition ~/.qwenwork/skills); Windows uses the identity-scoped
#             ~/.qwenworkcn/v<N>/<slot>/identities/<identity>/skills, because
#             the flat dir is NOT scanned there and installs into it are
#             invisible. On Windows there is no flat fallback: no identity dir
#             found -> the qianwen install is refused, not silently skipped.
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
RESOLVER="$REPO/scripts/qianwen-skills-dir.sh"

WANT_PLATFORMS=""
METHOD="copy"
DRY_RUN=0
QIANWEN_IDENTITY=""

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
    --qianwen-identity) QIANWEN_IDENTITY="$2"; shift 2 ;;
    --dry-run)  DRY_RUN=1; shift ;;
    -h|--help)  usage ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

case "$METHOD" in
  symlink|copy) ;;
  *) echo "error: --method must be 'symlink' or 'copy'" >&2; exit 1 ;;
esac

# ---- resolve the 千问办公 (QwenWork) skills directory (platform-aware) ----
# macOS: flat ~/.qwenworkcn/skills / ~/.qwenwork/skills, unchanged behaviour.
# Windows: the identity-scoped dir, discovered — never the flat one. Empty
# result means "unresolvable"; the resolver already printed why on stderr.
# "$BASH" not bare `bash`: on Windows the PATH may start with the unrunnable
# WindowsApps bash alias, which stalls instead of failing fast.
QIANWEN_DIR=""
if [[ -n "$QIANWEN_IDENTITY" ]]; then
  QIANWEN_DIR="$("$BASH" "$RESOLVER" --identity "$QIANWEN_IDENTITY")" || QIANWEN_DIR=""
else
  QIANWEN_DIR="$("$BASH" "$RESOLVER")" || QIANWEN_DIR=""
fi

PLATFORMS=(
  claude:"$HOME/.claude/skills"
  codex:"$HOME/.codex/skills"
  opencode:"${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
  workbuddy:"$HOME/.workbuddy/skills"
  qianwen:"$QIANWEN_DIR"
)

# ---- resolve which platforms to act on ----
declare -a ACT_NAMES=() ACT_DIRS=()
if [[ -z "$WANT_PLATFORMS" ]]; then
  # default: every platform dir that already exists (never create unwanted ones)
  for entry in "${PLATFORMS[@]}"; do
    name="${entry%%:*}"; dir="${entry#*:}"
    [[ -n "$dir" ]] && [[ -d "$dir" ]] && { ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); }
  done
  # A failed qianwen resolution must never vanish silently — that silence is
  # how invisible flat installs happened. A resolved-but-absent dir means the
  # app simply isn't installed here; stay quiet, as before.
  if [[ -z "$QIANWEN_DIR" ]]; then
    echo "note: skipped qianwen — its skills directory could not be resolved (reason above from scripts/qianwen-skills-dir.sh); start 千问办公 and sign in once, or pass --qianwen-identity <name>." >&2
  fi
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
        # Explicit qianwen with a failed resolution must fail loudly, never be
        # silently dropped (a silent drop is how skills landed in the invisible
        # flat dir on Windows).
        if [[ "$name" == qianwen && -z "$dir" ]]; then
          echo "error: cannot install for 'qianwen': its skills directory could not be resolved (resolver message above). On Windows start 千问办公 and sign in once; with several identities pass --qianwen-identity <name|path>." >&2
          exit 1
        fi
        ACT_NAMES+=("$name"); ACT_DIRS+=("$dir"); found=1; break
      fi
    done
    [[ $found -eq 1 ]] || { echo "error: unknown platform '$r' (use claude|codex|opencode|workbuddy|qianwen)" >&2; exit 1; }
  done
fi

run() {
  if [[ $DRY_RUN -eq 1 ]]; then echo "[dry-run] $*"; else "$@"; fi
}

# Replace an existing target without depending on `rm` succeeding. On Windows
# hosts with delete protection (QXC sandbox / safe-delete shim — see the
# zj-git-bypass-safe-delete skill) `rm -rf` fails midway and leaves a
# half-refreshed snapshot behind. Moving the old copy aside with `mv` needs no
# delete permission; discarding it afterwards is best-effort and undeletable
# directories are reported at the end for Recycle-Bin removal.
declare -a LEFTOVERS=()
replace_target() {
  local target="$1"
  if [[ $DRY_RUN -eq 1 ]]; then
    echo "[dry-run] replace $target"
    return 0
  fi
  local old="$target.zold-$$"
  if ! mv "$target" "$old"; then
    echo "  locked: cannot move aside existing $target — trying in-place refresh" >&2
    return 1
  fi
  if rm -rf "$old"; then
    return 0
  fi
  LEFTOVERS+=("$old")
  echo "  ! kept old copy at $old (delete protection blocked rm; remove via the system Recycle Bin)" >&2
  return 0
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
    # Deletion-proof: old copies are moved aside first (replace_target). A
    # target locked by the running app (rename refused on Windows while the
    # live scanner holds handles) falls back to an in-place refresh for copy
    # method; files the repo dropped may survive there, hence the note.
    merge_copy=0
    if [[ -e "$target" ]] || [[ -L "$target" ]]; then
      if replace_target "$target"; then
        :
      elif [[ "$METHOD" == copy ]] && [[ $DRY_RUN -eq 0 ]] && cp -r "$src/." "$target"; then
        echo "  refreshed in place $name -> $target (target locked for rename; files the repo no longer ships may remain)"
        merge_copy=1
      else
        echo "error: cannot replace existing $target" >&2
        exit 1
      fi
    fi
    if [[ $merge_copy -eq 1 ]]; then
      continue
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
if [[ $total -eq 0 ]]; then
  # A zero-skill run is never acceptable: either the repo layout broke, or the
  # `find` below was hijacked by a non-GNU find.exe (Windows PATH pollution).
  # Fail loudly instead of reporting a silent successful no-op.
  echo "error: found 0 skills under $REPO/skills and $REPO/personal — nothing installed. On Windows check that GNU find (Git Bash usr/bin) precedes System32 in PATH." >&2
  exit 1
fi
if [[ $DRY_RUN -eq 1 ]]; then
  echo "dry run. planned ${total} skills across ${#ACT_DIRS[@]} platform(s)."
else
  echo "done. installed ${total} skills across ${#ACT_DIRS[@]} platform(s)."
  echo "remember to reload the agent (e.g. /reload-plugins in WorkBuddy) to pick up changes."
  echo "千问办公/QwenWork: an identity-scoped install (Windows layout) is live-scanned — no restart needed; a flat-dir install (macOS layout) may need an app restart."
fi

if [[ ${#LEFTOVERS[@]} -gt 0 ]]; then
  echo
  echo "note: ${#LEFTOVERS[@]} replaced old snapshot(s) survived because this host blocks plain deletes:" >&2
  printf '  %s\n' "${LEFTOVERS[@]}" >&2
  echo "They are named *.zold-<pid> inside the skills dirs. Remove them via the system Recycle Bin or the agent's own delete path; do not use rm." >&2
fi
