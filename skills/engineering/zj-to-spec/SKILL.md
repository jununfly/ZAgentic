---
name: zj-to-spec
description: Turn the current conversation into a spec draft in the repository's specs area — no interview, just synthesis of what you've already discussed. Publishing the finalized spec to the issue tracker is a separate Human-triggered act. User-invoked.
disable-model-invocation: true
source: zagentic

---

This skill takes the current conversation context and codebase understanding and produces a **spec draft**. Do NOT interview the user — just synthesize what you already know.

A spec has a lifecycle: generate → review → revise → publish. This skill performs the **generate** step only. The draft is written locally; it is not published until the Human explicitly asks.

## Process

1. Explore the repo to understand the current state of the codebase, if you haven't already. Use the project's domain glossary vocabulary throughout the spec, and respect any ADRs in the area you're touching.

2. Sketch out the seams at which you're going to test the feature. Existing seams should be preferred to new ones. Use the highest seam possible. If new seams are needed, propose them at the highest point you can. The fewer seams across the codebase, the better - the ideal number is one.

Check with the user that these seams match their expectations.

3. Write the spec using the template below to `docs/specs/<slug>.md` (one spec per file; slug from the feature/topic). Report the path. **Do not publish to the tracker automatically** — the draft may need review and revision first.

4. Publish — **only when the Human explicitly asks**. If the Human says to publish/finalize this spec, push it to the configured issue tracker and apply the `ready-for-agent` triage label. If tracker or triage vocabulary is missing, run `/zj-repo-init` first. Until that explicit request, the spec stays a local draft.

<spec-template>

## Problem Statement

The problem that the user is facing, from the user's perspective.

## Solution

The solution to the problem, from the user's perspective.

## User Stories

A LONG, numbered list of user stories. Each user story carries a **stable ID** — an author-written slug that does not change when the list is reordered or extended. Format:

1. `[US-<slug>] As an <actor>, I want a <feature>, so that <benefit>`

<user-story-example>
1. `[US-mobile-spend-insight] As a mobile bank customer, I want to see balance on my accounts, so that I can make better informed decisions about my spending`
</user-story-example>

This list of user stories should be extremely extensive and cover all aspects of the feature.

## Implementation Decisions

A list of implementation decisions that were made. **Each decision carries a stable ID** in the same form: `[D-<slug>] <decision>`. Like User Story IDs, these are author-written and stable across edits. Both ID kinds are the durable anchors that `/zj-to-plan` references from a plan-modification log (`source_why_what`) — an unresolved ID is reported as an `UNRESOLVED_SOURCE_ID` signal, so never invent or renumber one after publishing.

This can include:

- The modules that will be built/modified
- The interfaces of those modules that will be modified
- Technical clarifications from the developer
- Architectural decisions
- Schema changes
- API contracts
- Specific interactions

Do NOT include specific file paths or code snippets. They may end up being outdated very quickly.

Exception: if a prototype produced a snippet that encodes a decision more precisely than prose can (state machine, reducer, schema, type shape), inline it within the relevant decision and note briefly that it came from a prototype. Trim to the decision-rich parts — not a working demo, just the important bits.

## Testing Decisions

A list of testing decisions that were made. Include:

- A description of what makes a good test (only test external behavior, not implementation details)
- Which modules will be tested
- Prior art for the tests (i.e. similar types of tests in the codebase)

## Out of Scope

A description of the things that are out of scope for this spec.

## Further Notes

Any further notes about the feature.

</spec-template>
