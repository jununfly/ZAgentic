# Productivity

General workflow tools, not code-specific.

- **[zj-caveman](./zj-caveman/SKILL.md)** — Ultra-compressed communication mode. Cuts token usage ~75% by dropping filler while keeping full technical accuracy.
- **[zj-composer](./zj-composer/SKILL.md)** — Compose a reviewable, versioned task Plan from a goal, constraints, evidence needs, and permission boundaries.
- **[zj-grilling](./zj-grilling/SKILL.md)** — Grill the user relentlessly about a plan, decision, or idea until every branch of the design tree is resolved (frontier/rounds method).
- **[zj-strategic-discuss](./zj-strategic-discuss/SKILL.md)** — Project a strategic discussion's live checkpoint scene via deterministic `okr resume` (three-branch resolution, append-only decision-log clock, Human designation when ambiguous); ships read-only validator + adjudication key isolation + 30 canaries.
- **[zj-handoff](./zj-handoff/SKILL.md)** — Compact the current conversation into a handoff document so another agent can continue the work.
- **[zj-show-me](./zj-show-me/SKILL.md)** — Explain the current topic visually with concise inline sketches (pseudocode, call trees, component/file trees, Mermaid, diffs) and focused HTML artifacts.
- **[zj-wait-what](./zj-wait-what/SKILL.md)** — Re-pitch the last message — it didn't land. User-only; supplements with project glossary terms from `ZJ-CONTEXT.md` and ASD-STE100 simplified English.
- **[zj-knowledge-bundle](./zj-knowledge-bundle/SKILL.md)** — Curate scattered material into a portable, git-versioned local knowledge bundle: OPM nodes in OKF entries, edges/OPD in one graph file, sqlite only as an optional cache. Four CLI actions: curate / verify / audit / rebuild_index.
- **[zj-write-a-skill](./zj-write-a-skill/SKILL.md)** — Create new skills with proper structure, progressive disclosure, and bundled resources.
- **[zj-writing-for-agents](./zj-writing-for-agents/SKILL.md)** — Reference for writing any document an agent consumes (skills, AGENTS.md/CLAUDE.md, pointer-reached docs): context pointers, progressive disclosure, leading words, pruning.
- **[zj-teach](./zj-teach/SKILL.md)** — Teach the user a new skill or concept over multiple sessions via a stateful teaching workspace (mission, resources, lessons, reference, glossary, learning records).
- **[zj-to-questionnaire](./zj-to-questionnaire/SKILL.md)** — Turn a decision the user can't answer alone into a Markdown questionnaire for one person to fill in (async or in a meeting). User-only.
- **[zj-doc-collab](./zj-doc-collab/SKILL.md)** — **Base skill.** Generic substrate for document-backed multi-agent collaboration: a shared document set as the single source of truth, per-agent scoped private memory layered on it, and a mechanical non-degradation structural gate. Reference this from other zj-* skills that need multiple Agents/SubAgents to collaborate over one document set; not user-query triggered on its own.
- **[zj-discuss](./zj-discuss/SKILL.md)** — Decompose a complex problem into a master doc + independent sub-documents (one issue, one doc); select roles from a **configurable role pool** with recommendations, run per-sub-problem multi-agent independent discussion via a **fixed + dynamic agenda**, synthesize, and hand off to zj-docs-ontology for deposition. Built on the [zj-doc-collab](./zj-doc-collab/SKILL.md) base skill. Ships `scripts/launch_pack.py` (static per-role launch packs) and `scripts/check_subdoc.py` (mechanical sub-document structural gate).
- **[zj-discuss-view](./zj-discuss-view/SKILL.md)** — Companion to zj-discuss: in a separate independent Agent session, Read a sub-document original and write one structurally-different role's independent viewpoint (anti-echo-chamber).
