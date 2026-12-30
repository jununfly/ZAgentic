# ZAgentic Skills

[![skills.sh](https://skills.sh/b/jununfly/ZAgentic)](https://skills.sh/jununfly/ZAgentic)

ZAgentic is a collection of composable skills for human-guided engineering,
codebase documentation, research, and everyday agent workflows. Public skills
live in six purpose-based buckets under `skills/`; setup-specific skills live
in root-level `personal/` and are deliberately excluded from this catalog.

Start with [`/zj-guide`](./skills/engineering/zj-guide/SKILL.md) when you do
not know which route fits your situation.

## Quick start

Install selected public skills through skills.sh:

```bash
npx skills@latest add jununfly/ZAgentic
```

In the project install picker, Codex and OpenCode are already included in
**Universal (.agents/skills)**. To specify both agents directly:

```bash
npx skills@latest add jununfly/ZAgentic --agent codex opencode
```

Then choose the entry point that matches the repository's state:

- Use [`/zj-docs-ontology`](./skills/codebase-docs/zj-docs-ontology/SKILL.md)
  to establish, migrate, or govern a documentation system, including when no
  document map has been selected.
- Use [`/zj-repo-init`](./skills/engineering/zj-repo-init/SKILL.md) after a
  document map is selected to configure tracker, triage vocabulary, and concise
  Agent entrypoints.
- Use [`/zj-guide`](./skills/engineering/zj-guide/SKILL.md) for every other
  route, including implementation, research, maintenance, and standalone work.

## Local installation

From a local clone, [`scripts/link-skills.sh`](./scripts/link-skills.sh)
installs every public and personal skill into detected supported agent skill
directories:

| Platform | Skill directory |
| --- | --- |
| `claude` | `~/.claude/skills` |
| `codex` | `~/.codex/skills` |
| `opencode` | `~/.config/opencode/skills` (or `$XDG_CONFIG_HOME/opencode/skills` if set) |
| `workbuddy` | `~/.workbuddy/skills` |
| `qianwen` | 千问办公 / QwenWork — resolved by [`scripts/qianwen-skills-dir.sh`](./scripts/qianwen-skills-dir.sh): **macOS** `~/.qwenworkcn/skills` (international edition `~/.qwenwork/skills`); **Windows** identity-scoped `~/.qwenworkcn/v<N>/<slot>/identities/<identity>/skills`, auto-discovered (the flat dir is not scanned there, so there is no flat fallback; pass `--qianwen-identity <name>` when several identities exist) |

```bash
# Install into every detected platform.
scripts/link-skills.sh

# Preview an install for Codex and OpenCode, then install both.
scripts/link-skills.sh --platform codex,opencode --dry-run
scripts/link-skills.sh --platform codex,opencode

# Copy is the default snapshot; symlink keeps a local checkout live.
scripts/link-skills.sh --platform codex --method copy
scripts/link-skills.sh --platform codex --method symlink
```

Automatic detection only picks up skill directories that already exist.
Pass `--platform` to create the directories on a first install.
The installer replaces a same-named target skill folder; use `--dry-run` before
overwriting an existing installation. Reload the agent app after installation
(e.g. reload plugins in WorkBuddy) so its scanner sees the new skills. For
千问办公 / QwenWork the layout decides: an identity-scoped install (the Windows
layout) is live-scanned and needs **no restart**, while a flat-dir install (the
macOS layout) may need an app restart. On Windows, if no identity directory is
found the `qianwen` install is refused — start and sign in to 千问办公 once
first; installing into the flat `~/.qwenworkcn/skills` there would silently
stay invisible in 管理技能.

### Maintainer-only skills

The root-level `maintainer/` tree holds skills for ZAgentic's own maintainers
(`zj-best-practices-distill`, `zj-merge-skill-pair`, `zj-merge-skills-wave`).
They are **not** installed by `link-skills.sh` and are absent from every public
catalog. Maintainers install them explicitly with the companion script:

```bash
# Preview, then install into every detected platform (same platform table above).
scripts/link-maintainer-skills.sh --dry-run
scripts/link-maintainer-skills.sh
```

The two installers are deliberately separate so the ordinary install path stays
unchanged. See [`maintainer/README.md`](./maintainer/README.md) for the tree's
contents and boundary rules.

### Refresh or remove a local installation

[`scripts/zagentic-skills-list`](./scripts/zagentic-skills-list) is the
generated inventory for uninstalling the locally installed collection. Regenerate
it after adding or removing a public or personal skill:

```bash
scripts/list-skills.sh > scripts/zagentic-skills-list
```

Review that inventory before removing the matching directories from an agent's
skills folder. The installer itself only installs or replaces skills.

The inventory lists skill **directory names only, not paths**. For 千问办公 /
QwenWork on Windows the installed copy lives in the identity-scoped directory
(`~/.qwenworkcn/v<N>/<slot>/identities/<identity>/skills/<name>`), not in the
flat `~/.qwenworkcn/skills`. Plain `rm` is blocked inside agent sandboxes with
delete protection; remove skills through the app's 管理技能 delete, or move the
directories to the system Recycle Bin.

### Validate the repository layout

Run the validation entry point before distributing a local clone:

```bash
scripts/validate-plugin.sh
```

It runs the official plugin validator first. If that validator is unavailable
or returns non-zero, it runs ZAgentic's recursive layout validator, which checks
the six public buckets, root-level `personal/`, skill frontmatter, README
registration, and public coverage in `zj-guide`.

Frontmatter validation needs PyYAML; install it once before validating:

```bash
python3 -m pip install -r requirements.txt
```

The script works on macOS, Linux, and Windows shells (including Git Bash and
WSL). On Windows it converts paths to the form the detected Python interpreter
expects, and it accepts either `python3` or `python` on `PATH`.

## Recommended paths

- **Documentation system** — `/zj-docs-ontology` discovers and proposes;
  `/zj-docs-architecture` owns architecture views. Migrations and deletions
  require explicit Human confirmation.
- **Feature delivery** — use `/zj-grilling` to align, and `/zj-domain-modeling`
  to keep `ZJ-CONTEXT.md` and ADRs current,
  then `/zj-to-spec` → `/zj-to-tickets` → `/zj-implement` as the work needs.
  `/zj-steelman`, `/zj-dry-run`, and `/zj-debrief` are the pre-plan,
  pre-implementation, and post-task checkpoints.
- **Long-running uncertainty** — `/zj-dp-driven` drives a complex, partially
  observable effort as one dynamic-programming run over a two-layer state
  graph until the work is ready for a spec and tickets.
- **Complex problem solving** — `/zj-discuss` turns a genuinely hard problem
  into a master document plus independent sub-documents, runs role-based
  multi-agent discussion per sub-problem, synthesizes the result, and hands off
  to `/zj-docs-ontology`; for a single issue use its companion `/zj-discuss-view`
  plus `/zj-steelman` directly instead.
- **Goal-to-Plan composition** — `/zj-composer` assembles a reviewable,
  versioned Plan from a goal, its constraints, and permission boundaries,
  surfaces capability gaps in the current catalog, and stages a bounded handoff
  to an execution chain. It stops at the Plan; it does not execute or own the
  work.
- **Research and design** — `/zj-research` produces evidence,
  `/zj-code-research` maps a repository, `/zj-tech-research-report` makes a
  technical recommendation, and `/zj-tech-design-review` tests a proposed
  design.
- **UI delivery** — the ten `/zj-ui-*` skills run a single chain from
  `/zj-ui-brief` to `/zj-ui-handoff`. One skill owns each stage, a Human gate
  chooses direction and signs review, and nothing advances on a guess: missing
  input becomes an `unknown` entry or `NEEDS_CONTEXT`, never an invented value.
- **Closeout** — `/zj-debrief` records process material after work;
  `/zj-docs-ontology` later governs durable extraction and proposed deletion.

## Public skills

### Engineering

- [zj-guide](./skills/engineering/zj-guide/SKILL.md) — Route a request to the skill or flow that fits it.
- [zj-diagnosing-bugs](./skills/engineering/zj-diagnosing-bugs/SKILL.md) — Diagnose hard bugs and performance regressions through a disciplined feedback loop.
- [zj-triage](./skills/engineering/zj-triage/SKILL.md) — Move incoming issues through explicit triage roles.
- [zj-codebase-design](./skills/engineering/zj-codebase-design/SKILL.md) — Design deeper modules, clear seams, and small interfaces.
- [zj-git-bypass-safe-delete](./skills/engineering/zj-git-bypass-safe-delete/SKILL.md) — Diagnose and recover from WorkBuddy safe-delete Git corruption.
- [zj-steelman](./skills/engineering/zj-steelman/SKILL.md) — Reality-check a plan before grilling it.
- [zj-dry-run](./skills/engineering/zj-dry-run/SKILL.md) — Rehearse a ticketed plan before implementation.
- [zj-implement](./skills/engineering/zj-implement/SKILL.md) — Implement a spec or ticket with TDD and review checkpoints.
- [zj-improve-codebase-architecture](./skills/engineering/zj-improve-codebase-architecture/SKILL.md) — Find codebase-deepening opportunities and turn a chosen one into work.
- [zj-resolving-merge-conflicts](./skills/engineering/zj-resolving-merge-conflicts/SKILL.md) — Resolve an in-progress merge or rebase by each side's intent.
- [zj-leader](./skills/engineering/zj-leader/SKILL.md) — Turn a one-line idea into an agent-runnable `/goal` brief.
- [zj-repo-init](./skills/engineering/zj-repo-init/SKILL.md) — Configure tracker, triage vocabulary, and Agent entrypoints after a document map is selected.
- [zj-tdd](./skills/engineering/zj-tdd/SKILL.md) — Build a feature or fix test-first with red-green-refactor.
- [zj-wizard](./skills/engineering/zj-wizard/SKILL.md) — Generate a guided Bash workflow for steps only a Human can perform.
- [zj-code-review](./skills/engineering/zj-code-review/SKILL.md) — Review a change against repository standards and its originating spec.
- [zj-review-findings](./skills/engineering/zj-review-findings/SKILL.md) — Triage and respond to review findings: confirm the ref, verify before accepting or refuting, prove coverage with a mutation test, and draw the machine-check vs review boundary.
- [zj-tech-design-review](./skills/engineering/zj-tech-design-review/SKILL.md) — Review a technical design from framing through rollout and validation.
- [zj-to-tickets](./skills/engineering/zj-to-tickets/SKILL.md) — Slice a plan or spec into blocking-aware tracer-bullet tickets.
- [zj-to-spec](./skills/engineering/zj-to-spec/SKILL.md) — Turn the current conversation into a local spec draft; publish to the tracker only on request.
- [zj-to-plan](./skills/engineering/zj-to-plan/SKILL.md) — Turn a decided approach into a strong seven-section work contract with two append-only execution logs.
- [zj-prototype](./skills/engineering/zj-prototype/SKILL.md) — Build a throwaway prototype to answer a design question.

### Codebase Docs

- [zj-docs-architecture](./skills/codebase-docs/zj-docs-architecture/SKILL.md) — Maintain and validate complementary architecture handbook views.
- [zj-docs-ontology](./skills/codebase-docs/zj-docs-ontology/SKILL.md) — Discover, govern, validate, and report on one codebase's documentation system.
- [zj-docs-metrics](./skills/codebase-docs/zj-docs-metrics/SKILL.md) — Opt-in, report-only documentation metrics: budgets, Source-map freshness, navigation-orphan and map-only pages.
- [zj-debrief](./skills/codebase-docs/zj-debrief/SKILL.md) — Close out a task as process material and route durable conclusions for later synthesis.
- [zj-domain-modeling](./skills/codebase-docs/zj-domain-modeling/SKILL.md) — Maintain a project's domain language and glossary.
- [zj-dp-driven](./skills/codebase-docs/zj-dp-driven/SKILL.md) — Drive a complex task as one dynamic-programming run over a two-layer state graph; ships a stdlib orchestration CLI (two-layer claims with lease TTL, settlement rounds, two-stage closeout), a cohesion optimizer, Mermaid/HTML views, and metrics; process state is a throwaway SQLite carrier, durable output is its markdown.

### Productivity

- [zj-caveman](./skills/productivity/zj-caveman/SKILL.md) — Switch to ultra-compressed communication mode.
- [zj-composer](./skills/productivity/zj-composer/SKILL.md) — Compose a reviewable, versioned task Plan from a goal, constraints, evidence needs, and permission boundaries.
- [zj-grilling](./skills/productivity/zj-grilling/SKILL.md) — Stress-test a plan, decision, or idea through structured questions.
- [zj-strategic-discuss](./skills/productivity/zj-strategic-discuss/SKILL.md) — Project the live checkpoint scene of a strategic discussion (open decisions, blocker, resume kind, next action) via a deterministic `okr resume`; multi-checkpoint needs Human designation.
- [zj-handoff](./skills/productivity/zj-handoff/SKILL.md) — Create a compact handoff for another human or agent.
- [zj-show-me](./skills/productivity/zj-show-me/SKILL.md) — Explain the current topic visually with concise inline sketches and focused HTML artifacts.
- [zj-wait-what](./skills/productivity/zj-wait-what/SKILL.md) — Re-pitch the last message when it did not land.
- [zj-knowledge-bundle](./skills/productivity/zj-knowledge-bundle/SKILL.md) — Curate raw material into a portable, git-versioned knowledge bundle with one OPM graph; four actions (curate/verify/audit/rebuild_index).
- [zj-write-a-skill](./skills/productivity/zj-write-a-skill/SKILL.md) — Create a skill with progressive disclosure and bundled resources.
- [zj-writing-for-agents](./skills/productivity/zj-writing-for-agents/SKILL.md) — Write skills, rules, and agent-consumed documents clearly.
- [zj-teach](./skills/productivity/zj-teach/SKILL.md) — Teach a concept across multiple sessions in a stateful workspace.
- [zj-to-questionnaire](./skills/productivity/zj-to-questionnaire/SKILL.md) — Turn an unresolved decision into a questionnaire for another person.
- [zj-doc-collab](./skills/productivity/zj-doc-collab/SKILL.md) — **Base skill.** Generic substrate for document-backed multi-agent collaboration: a shared document set as the single source of truth, per-agent scoped private memory layered on it, and a mechanical non-degradation structural gate. Reference this from other zj-* skills that need multiple Agents/SubAgents to collaborate over one document set; not user-query triggered on its own.
- [zj-discuss](./skills/productivity/zj-discuss/SKILL.md) — Decompose a complex problem into a master doc + independent sub-documents, run multi-agent independent discussion per sub-problem, synthesize, and hand off to zj-docs-ontology — with a static per-role launch-pack generator and a mechanical sub-document structural gate. Built on the [zj-doc-collab](./skills/productivity/zj-doc-collab/SKILL.md) base skill.
- [zj-discuss-view](./skills/productivity/zj-discuss-view/SKILL.md) — Companion to zj-discuss: in a separate independent Agent session, Read a sub-document original and write one role's independent viewpoint.

### UI

The UI delivery chain: one skill per stage, one write owner per artifact, and a
stop-and-ask default whenever ownership or semantics is ambiguous.

- [zj-ui-core](./skills/ui/zj-ui-core/SKILL.md) — S0 base carrier (not a stage): the deterministic engine every stage imports — schema validation, deny-first rejection, unknown quartets, idempotent commits, WCAG contrast, plus the fixture harness.
- [zj-ui-brief](./skills/ui/zj-ui-brief/SKILL.md) — S1: turn conversation or UI-BRIEF.md edits into a brief draft with unknown entries instead of guesses.
- [zj-ui-discover](./skills/ui/zj-ui-discover/SKILL.md) — S2: close brief gaps with a question budget of two, grading evidence and recording unknown.
- [zj-ui-direction](./skills/ui/zj-ui-direction/SKILL.md) — S3: produce comparable direction cards and wait for the Human to choose.
- [zj-ui-design-system](./skills/ui/zj-ui-design-system/SKILL.md) — S4: freeze tokens and the component catalog, blocking unregistered components and failing contrast.
- [zj-ui-flow](./skills/ui/zj-ui-flow/SKILL.md) — S5: own ui-flow/v1 across its six distinct meanings with a passing semantic round-trip.
- [zj-ui-prototype](./skills/ui/zj-ui-prototype/SKILL.md) — S6: build a local preview from the flow using catalog components only, with effects behind a policy gate.
- [zj-ui-visual-review](./skills/ui/zj-ui-visual-review/SKILL.md) — S7: inspect and screenshot against the user task and risk class, producing an attributable review record.
- [zj-ui-break](./skills/ui/zj-ui-break/SKILL.md) — S8: break the interface with long, empty, error, extreme and localized data at 390/768/1440.
- [zj-ui-verify](./skills/ui/zj-ui-verify/SKILL.md) — S9: run DOM/ARIA, focus, contrast and reduced-motion gates into a replayable verification receipt.
- [zj-ui-handoff](./skills/ui/zj-ui-handoff/SKILL.md) — S10: hand off with change summary, commands, risks, known limits, fallback and owner.

### Misc
- [zj-git-guardrails-claude-code](./skills/misc/zj-git-guardrails-claude-code/SKILL.md) — Add Claude Code hooks that block dangerous Git operations.
- [zj-migrate-to-shoehorn](./skills/misc/zj-migrate-to-shoehorn/SKILL.md) — Migrate test assertions to `@total-typescript/shoehorn`.
- [zj-scaffold-exercises](./skills/misc/zj-scaffold-exercises/SKILL.md) — Scaffold lintable exercises, problems, solutions, and explainers.
- [zj-setup-pre-commit](./skills/misc/zj-setup-pre-commit/SKILL.md) — Set up Husky, lint-staged, type checks, and tests at commit time.
- [zj-aihot](./skills/misc/zj-aihot/SKILL.md) — Retrieve current Chinese AI news and highlights from AIHOT's read-only API.
- [zj-storage-analyzer](./skills/misc/zj-storage-analyzer/SKILL.md) — Analyze macOS or Windows storage usage and produce an actionable cleanup report.

### Research

- [zj-research](./skills/research/zj-research/SKILL.md) — Produce cited primary-source findings or a sealed evidence ledger.
- [zj-code-research](./skills/research/zj-code-research/SKILL.md) — Build a commit-scoped repository map and bounded architecture study.
- [zj-tech-research-report](./skills/research/zj-tech-research-report/SKILL.md) — Turn findings and sealed ledgers into a technical-solution research report.
- [zj-systematic-research](./skills/research/zj-systematic-research/SKILL.md) — Systematically study a product, company, concept, technology, or person.
- [zj-open-source-capability-fit](./skills/research/zj-open-source-capability-fit/SKILL.md) — Apply the ZAgentic open-source capability-fit decision model to an external OSS candidate (R×O matrix → A/B/C/D, with mechanical gates).
- [zj-graphical-cross-comparison](./skills/research/zj-graphical-cross-comparison/SKILL.md) — Compare multiple product projects against a Human-given fixed scene set, emitting traceable difference entries with CHK-01..10 mechanical gates.
