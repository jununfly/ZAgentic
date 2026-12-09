docs-map: docs/README.md

Public skills live under `skills/`; private skills live in root-level `personal/`:

- `engineering/` — daily code work
- `codebase-docs/` — documentation systems for one codebase
- `productivity/` — daily non-code workflows
- `misc/` — infrequent utilities
- `research/` — evidence production and domain-specific research methods
- `personal/` — installable personal setup, not promoted or plugin-registered

Keep reusable templates with their owning skill (normally `references/`); put
skill-produced artifacts in `skills-outputs/<skill>/<topic>/`.

Every public skill must participate in recursive `./skills/` discovery and have
a name-linked, one-line entry in both its bucket `README.md` and the top-level
`README.md`. `personal/README.md` is its local index and stays out of public
indexes. `.codex-plugin/plugin.json` is legacy and not required.

Use `./scripts/zj-git` (or `env -u NODE_OPTIONS git`) for every Git operation;
the WorkBuddy safe-delete shim can corrupt `.git/` on Windows Git Bash. Add each
new domain term to `ZJ-CONTEXT.md` before merge.

For a skill-pair workflow, use `zj-steelman` before grilling, `zj-dry-run`
before commit, and `zj-debrief` after completion (`codebase-docs/`). See
`docs/designs/zj-cross-stage-skills.md` for their complementarity matrix.

## Agent skills

### Issue tracker

GitHub issues via the `gh` CLI (repo `jununfly/ZAgentic`); PRs are not a triage surface. See `docs/agreements/agent-workflow/issue-tracker.md`.

### Triage labels

Five canonical roles map to same-name GitHub labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agreements/agent-workflow/triage-labels.md`.

### Documentation and agreements

`docs/README.md`. See `docs/agreements/agent-workflow/domain-docs.md`.

### Develop guides

Read `docs/agreements/develop-guides.md` at three triggers: before writing code
(roles and conventions), at task closeout (handoff and acceptance), and when
creating or editing a skill.
