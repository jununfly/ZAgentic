#!/usr/bin/env bash
set -euo pipefail

# Resolve the skills directory that 千问办公 / QwenWork actually reads.
#
# The two platforms do NOT use the same layout, and installing into the wrong
# one fails silently: the files land, the Skills UI ("管理技能") never lists them.
# Verified 2026-12-30 on Windows (see docs/handoffs/2026-12-30-qianwen-windows-skills-path.md).
#
# macOS (the layout link-skills.sh was written against):
#   ~/.qwenworkcn/skills
#   International edition: ~/.qwenwork/skills. Flat, single, user-level.
#
# Windows (identity isolation enabled — AppData/QwenWorkCN/identity-isolation.flag
#   is present):
#   ~/.qwenworkcn/v<N>/<slot>/identities/<identity>/skills
#   The flat ~/.qwenworkcn/skills is NOT live-scanned any more: a skill written
#   there stays absent from 管理技能, while one written into the identity dir
#   shows up immediately without restarting the app.
#   <identity> is a hash of the app identityKey recorded one level up in
#   .plugins-state.json, e.g.
#     {"identityKey":"v2:[\"<product>\",\"personal\",\"<uuid>\",null]"}
#   It differs per machine AND per account, so it must be discovered, never
#   hardcoded.
#
# Selection rule:
#   --identity <name|path>  use that identity directory (must resolve to a
#                           `skills` dir). Works on both platforms.
#   Windows, auto           exactly one identity dir -> use it. None -> error
#                           (there is no working flat fallback). Several -> error
#                           with the candidate list; re-run with --identity.
#   macOS, auto             existing flat dir wins (unchanged behaviour). Flat
#                           absent + one identity dir -> use it. When both exist
#                           on macOS, a note goes to stderr.
#
# Usage:
#   qianwen-skills-dir.sh [--base <qwenwork-root>] [--identity <name|path>]
#                         [--platform auto|macos|windows]
#
# Writes the resolved absolute path on stdout. Diagnostics on stderr. Exit 1
# with a message on stderr when no usable directory can be resolved.

BASE=""
IDENTITY=""
PLATFORM="auto"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --base)     BASE="$2"; shift 2 ;;
    --identity) IDENTITY="$2"; shift 2 ;;
    --platform) PLATFORM="$2"; shift 2 ;;
    -h|--help)
      awk '/^# /{f=1} f && !/^#/ {exit} f {print substr($0, 3)}' "$0"
      exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

case "$PLATFORM" in
  auto|macos|windows) ;;
  *) echo "error: --platform must be 'auto', 'macos' or 'windows'" >&2; exit 1 ;;
esac

if [[ "$PLATFORM" == auto ]]; then
  case "$(uname -s)" in
    Darwin)               PLATFORM="macos" ;;
    MINGW*|MSYS*|CYGWIN*) PLATFORM="windows" ;;
    # Linux and anything else keep the flat layout; the identity root is probed
    # the same way so a future rollout is picked up automatically.
    *)                    PLATFORM="macos" ;;
  esac
fi

# ---- locate the product root (~/.qwenworkcn, else ~/.qwenwork) ----
# ZAGENTIC_QIANWEN_BASE exists so tests can point at a fixture tree instead of
# the real product directory.
if [[ -z "$BASE" ]]; then
  BASE="${ZAGENTIC_QIANWEN_BASE:-}"
fi
if [[ -z "$BASE" ]]; then
  BASE="$HOME/.qwenworkcn"
  [[ -d "$BASE" ]] || BASE="$HOME/.qwenwork"
fi
FLAT_DIR="$BASE/skills"

fail_identity() {
  echo "error: --identity '$IDENTITY' does not resolve to a skills directory under $BASE" >&2
  exit 1
}

# ---- discover identity-scoped roots: v<N>/<slot>/identities/<id>/skills ----
# Two-layer scan. Primary: glob the product root. Fallback: some Windows agent
# sandboxes allow direct traversal into ~/.qwenworkcn/v<N>/… but deny
# enumerating the product root itself (readdir returns EACCES while a known
# path stats fine), which makes `v*` expand to nothing. Probing the literal
# version directories needs no root listing and finds the same tree.
scan_identity_roots() {
  # One path per line; duplicates across the two layers are expected and
  # removed by add_unique at consumption. Loop-form expansion: `printf '%s\n'
  # pattern` prints an empty line when nullglob erases the pattern.
  shopt -s nullglob
  local hit n
  # shellcheck disable=SC2086  # glob segments are intentional
  for hit in "$BASE"/v[0-9]*/[0-9]*/identities/*/skills; do printf '%s\n' "$hit"; done
  for n in 1 2 3 4 5 6 7 8 9; do
    [[ -d "$BASE/v$n" ]] || continue
    # shellcheck disable=SC2086  # glob segments are intentional
    for hit in "$BASE"/v"$n"/*/identities/*/skills; do printf '%s\n' "$hit"; done
  done
  shopt -u nullglob
}

# In-shell dedupe — never pipe through `sort`: on Windows the PATH can resolve
# it to System32\sort.exe, which errors on these arguments and swallows the
# whole candidate list. Callers pass the haystack via ${arr[@]+"${arr[@]}"} so
# the empty-array case stays safe under `set -u` on macOS's bash 3.2.
list_contains() {
  local want="$1" e
  for e in "${@:2}"; do
    [[ "$e" == "$want" ]] && return 0
  done
  return 1
}

# ---- explicit --identity wins on both platforms ----
if [[ -n "$IDENTITY" ]]; then
  case "$IDENTITY" in
    */skills)
      [[ -d "$IDENTITY" ]] && { printf '%s\n' "$IDENTITY"; exit 0; }
      fail_identity ;;
    /*|*[A-Za-z]:*)
      [[ -d "$IDENTITY/skills" ]] && { printf '%s\n' "$IDENTITY/skills"; exit 0; }
      fail_identity ;;
    *)
      # Bare identity name: match it against the discovered identity roots
      # (same two-layer scan, so sandboxes that cannot enumerate the product
      # root still resolve). Identity names are hashes; one per root expected.
      matches=()
      while IFS= read -r found; do
        [[ -n "$found" ]] || continue
        [[ "$(basename "$(dirname "$found")")" == "$IDENTITY" ]] || continue
        # shellcheck disable=SC2086  # word-splitting must not happen here
        if ! list_contains "$found" ${matches[@]+"${matches[@]}"}; then matches+=("$found"); fi
      done < <(scan_identity_roots)
      if [[ ${#matches[@]} -eq 1 ]]; then
        printf '%s\n' "${matches[0]}"
        exit 0
      fi
      if [[ ${#matches[@]} -gt 1 ]]; then
        echo "error: --identity '$IDENTITY' matches ${#matches[@]} roots; pass one full path instead:" >&2
        printf '  %s\n' "${matches[@]}" >&2
        exit 1
      fi
      fail_identity ;;
  esac
fi

declare -a ID_CANDS=()
if [[ -d "$BASE" ]]; then
  while IFS= read -r found; do
    [[ -n "$found" ]] || continue
    # shellcheck disable=SC2086  # word-splitting must not happen here
    if ! list_contains "$found" ${ID_CANDS[@]+"${ID_CANDS[@]}"}; then ID_CANDS+=("$found"); fi
  done < <(scan_identity_roots)
fi

describe_identity() {
  local skills_dir="$1" id_dir key mtime sec
  id_dir="$(dirname "$skills_dir")"
  key=""
  if [[ -f "$id_dir/.plugins-state.json" ]]; then
    key="$(grep -o '"identityKey"[[:space:]]*:[[:space:]]*"[^"]*"' "$id_dir/.plugins-state.json" | head -1 || true)"
  fi
  # GNU stat, then BSD stat; render epoch with GNU date, then BSD date -r.
  sec="$(stat -c %Y "$skills_dir" 2>/dev/null || stat -f %m "$skills_dir" 2>/dev/null || echo '')"
  mtime="?"
  if [[ -n "$sec" ]]; then
    mtime="$(date -d "@$sec" '+%Y-%m-%d %H:%M' 2>/dev/null \
      || date -r "$sec" '+%Y-%m-%d %H:%M' 2>/dev/null || echo '?')"
  fi
  printf '    %s   [modified %s]\n' "$id_dir" "$mtime"
  [[ -n "$key" ]] && printf '      %s\n' "$key"
}

if [[ ${#ID_CANDS[@]} -gt 1 ]]; then
  echo "error: $PLATFORM has ${#ID_CANDS[@]} 千问办公 identity directories; refusing to guess." >&2
  echo "  re-run with --identity <name> for the account you want:" >&2
  for c in "${ID_CANDS[@]}"; do describe_identity "$c" >&2; done
  exit 1
fi

if [[ ${#ID_CANDS[@]} -eq 1 ]]; then
  if [[ "$PLATFORM" == windows ]]; then
    printf '%s\n' "${ID_CANDS[0]}"
    exit 0
  fi
  # macOS: the flat dir is the documented, verified layout and keeps priority.
  if [[ -d "$FLAT_DIR" ]]; then
    {
      echo "note: 检测到身份目录 $(dirname "${ID_CANDS[0]}")。"
      echo "      macOS 仍按扁平目录安装 $FLAT_DIR。"
      echo "      若技能不出现在「管理技能」，改用 --platform windows 或 --identity $(basename "$(dirname "${ID_CANDS[0]}")")。"
    } >&2
    printf '%s\n' "$FLAT_DIR"
    exit 0
  fi
  printf '%s\n' "${ID_CANDS[0]}"
  exit 0
fi

# ---- no identity directory ----
if [[ "$PLATFORM" == windows ]]; then
  {
    echo "error: no 千问办公 identity skills directory under $BASE." >&2
    echo "       Expected $BASE/v<N>/<slot>/identities/<identity>/skills." >&2
    echo "       Start 千问办公 and sign in once — the identity directory is created on first run," >&2
    echo "       then re-run the installer. Do not fall back to $FLAT_DIR on Windows:" >&2
    echo "       that path is not live-scanned and installed skills stay invisible." >&2
  } >&2
  exit 1
fi

printf '%s\n' "$FLAT_DIR"
