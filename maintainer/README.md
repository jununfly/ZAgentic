# Maintainer

Skills for ZAgentic's own maintainers. Parallel to `skills/` (public) and
`personal/` (private); deliberately outside the public catalog.

## Contents

- **[zj-best-practices-distill](./zj-best-practices-distill/SKILL.md)** — six-step
  distillation from Human-selected GitHub projects into `develop-guides` templates,
  with Human gates at every step and diff-only Role proposals.
- **[zj-merge-skill-pair](./zj-merge-skill-pair/SKILL.md)** — execute one skill-pair
  merge as an atomic commit.
- **[zj-merge-skills-wave](./zj-merge-skills-wave/SKILL.md)** — plan a whole merge
  wave from a source skills collection into this repo.

## Boundary rules (C3 scoping verdict)

- Not in the public index: six bucket READMEs, top-level README skill catalog,
  `zj-guide` route list, `zagentic-skills-list`, plugin manifests, bucket-count
  validation. Adding a skill here does **not** change public bucket counts.
- Not installed by `scripts/link-skills.sh` (which installs only `skills/` +
  `personal/`). The ordinary install path is byte-for-byte unchanged.
- `check-skill-runtime-closure.py` scans only `skills/`, so this tree is outside
  that gate by design (finding #12). Reviews must check relative paths by hand;
  maintainer skills may reference the source repo's `docs/...` because they are
  never shipped to ordinary installs.

## Installation

```bash
scripts/link-maintainer-skills.sh --dry-run    # preview
scripts/link-maintainer-skills.sh              # install to all detected platforms
scripts/link-maintainer-skills.sh --platform codex --dry-run
```

Copy-based (rsync snapshot), idempotent, never deletes anything outside the
named maintainer skill directories. Reload the agent after installation.

## Verification (2026-12-06, three copies)

| Platform | Directory | Result |
| --- | --- | --- |
| codex | `~/.codex/skills` | 3 skills installed, sha256 verified |
| workbuddy | `~/.workbuddy/skills` | 3 skills installed, sha256 verified |
| claude | `~/.claude/skills` | 3 skills installed, sha256 verified |

24 source files × 3 copies, per-file sha256 identical to the repo tree.
`link-skills.sh --dry-run` confirms the ordinary installer does not include any
maintainer skill. Evidence corpus: `docs/plans/dp-driven/eng-baseline/findings/c2-maintainer-install-evidence.md`.
