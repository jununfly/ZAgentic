---
name: zj-repo-init
description: "Configures a repository's collaboration entrypoints: issue tracker, triage vocabulary, concise Agent rules, and optionally a develop-guides baseline. Use when tracker or triage setup is needed before `zj-to-tickets` or `zj-triage` can operate correctly, before publishing a finalized `zj-to-spec` to the tracker, or when seeding a repo's engineering baseline."
disable-model-invocation: true
source: zagentic

---

# Initialize Repository Collaboration

Configure the collaboration surfaces that tracker-dependent skills assume:

- **Issue tracker** — where issues live
- **Triage labels** — the strings used for the five canonical triage roles
- **Agent entrypoint** — concise pointers to the selected document map and the
  agreements below
- **Develop-guides** — optional engineering baseline (Human part / Agent part /
  collaboration part) seeded from the bundled templates

This is a prompt-driven skill. Discover, present a bounded proposal, obtain
confirmation, then write. `/zj-docs-ontology` owns documentation-system
creation, migration, and repair; this skill never invokes it or creates docs
implicitly.

## Process

### 1. Discover

Read the remote, root `AGENTS.md` / `CLAUDE.md`, existing Agent-skills block,
`.scratch/`, `docs/agreements/agent-workflow/`,
`docs/agreements/develop-guides.md`, and one documentation-map candidate: an
explicit active pointer or `docs/README.md`.

**Document-map rule**: the three tracker surfaces require an existing selected
document map; if none exists, stop before proposing writes for those surfaces.
Tell the Human to run `/zj-docs-ontology` to establish one. Do not create a docs
map, category, root context file, ADR layout, or migration proposal.

**Exception — develop-guides**: the develop-guides baseline does **not** require
a document map. It may be seeded in a fresh repo. Its "documentation entry"
section must then state that no map is selected yet and point to
`/zj-docs-ontology`. This exception applies only to the fourth surface — it does
not relax the boundary above (this skill still never creates a map).

### 2. Ask and propose

Summarise what is present, then ask one decision at a time:

1. **Issue tracker.** Propose GitHub for a GitHub remote, GitLab for a GitLab
   remote, otherwise GitHub, local Markdown, or the Human's described tracker.
2. **Triage labels.** Map `needs-triage`, `needs-info`, `ready-for-agent`,
   `ready-for-human`, and `wontfix` to the actual tracker labels. Default each
   string to its canonical role.
3. **Develop-guides baseline.** Ask whether to seed it. **No silent default** —
   do not assume yes or no. State that it writes `docs/agreements/develop-guides.md`
   plus topic files under `docs/agreements/develop-guides/`, and that it is a
   living document maintained by the repo's developers (not a frozen baseline).

Show a draft of the Agent-skills block and of the agreements before writing.

### 3. Write after confirmation

Edit the existing `CLAUDE.md`, otherwise existing `AGENTS.md`; when neither
exists, ask which file to create. Update a pre-existing `## Agent skills` block
in place. It must point to:

```markdown
### Issue tracker

[summary]. See `docs/agreements/agent-workflow/issue-tracker.md`.

### Triage labels

[summary]. See `docs/agreements/agent-workflow/triage-labels.md`.

### Documentation and agreements

[selected map path]. See `docs/agreements/agent-workflow/domain-docs.md`.

### Develop guides

Read `docs/agreements/develop-guides.md` at three triggers: before writing code
(roles and conventions), at task closeout (handoff and acceptance), and when
creating or editing a skill.
```

Omit the `### Develop guides` block when the Human declined the baseline.

Write these target-repository agreements using the bundled templates:

- `docs/agreements/agent-workflow/issue-tracker.md` from the matching
  `issue-tracker-*.md` template, or from the Human's tracker description;
- `docs/agreements/agent-workflow/triage-labels.md` from `triage-labels.md`;
- `docs/agreements/agent-workflow/domain-docs.md` from `domain.md`, adjusted
  only to name the selected map.

When the Human accepted the develop-guides baseline, also write:

- `docs/agreements/develop-guides.md` from the bundled `develop-guides.md`
  template (the concise handbook, kept small enough to stay in Agent memory);
- `docs/agreements/develop-guides/entry-human-roles.md`,
  `entry-agent-conventions.md`, `entry-human-agent-collaboration.md` from the
  bundled templates under `develop-guides/`.

Fill the tracked-type and label slots in `entry-agent-conventions.md` from the
tracker decision made in step 2. Leave the "not inferable from code" section as
explicit placeholders for the Human to complete — do not invent project facts.

**Absorbed content**: the develop-guides Agent part already carries the content
of the three `agent-workflow` agreements (a transitional practice learned from
Matt Pocock). This skill still writes those three agreements for the tracker
surfaces — they remain the live config for `zj-triage`. Do not remove them.

### 4. Finish

Report the configured tracker, triage vocabulary, Agent-rule file, the selected
map (or that none is selected), and whether develop-guides was seeded.

If `docs/agreements/agent-workflow/` files existed before this run, report that
they were left in place as historical residue and suggest the Human review and
remove them manually. **Never delete target-repository files** — deletion is a
destructive action requiring explicit Human action.

Agreement changes may be made directly later; documentation-system changes
remain an explicit `/zj-docs-ontology` task.
