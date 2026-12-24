# Image annotation workflow (decision #32/#33)

This is an **agent-side procedure**, not a CLI action. The skill owns the
`images.json` schema (bundle-contract §Images manifest) and validates it via
`check-input`; the actual A/B/C judgment is a Human act (decision #26). The
agent's job is to present the image list in a way a Human can decide quickly,
capture the decisions, and apply them before `ingest --emit-raw`.

## Why Human-only for the A/B/C decision (amended 2026-12-22)

zj's ruling: having AI **decide how an image is treated** (A discard / B keep /
C transcribe) has low ROI and recall/precision keeps hitting a ceiling — doing
it partially is worse than not doing it. So there is **no `suggested_label`
field driving A/B/C**; the Human decides every image's fate. C-class table
transcription (below) is the only AI-assisted step, because structured
extraction ≠ decision.

**Amendment (2026-12-22, zj grilling Q2=B):** the no-AI ruling is scoped to the
**decision layer** (A/B/C — how an image is treated). A separate **description
layer** — searchable image semantics (caption / description / category) for
images the Human already kept as B — is allowed: AI may draft the description
in scratch, but a Human MUST review and confirm it before it lands in the
source frontmatter. This is `x-zj-image-semantics` (see bundle-contract §OKF
field subset); it never influences A/B/C, and `reviewed_by` is mandatory — an
unconfirmed AI draft must never appear in the authority source.

## The procedure

1. **Material ready**: generic tool produced a clean `fulltext.md` + an
   `images.json` manifest + an `assets/` directory, all in a material directory
   **outside** the bundle root (paths are runtime arguments, not skill files).
   `check-input <material-dir>` passes mechanical checks and prints the human
   checklist (one line: "images.json 含 N 张图：请逐张勾选 A/B/C").

2. **Present the table** (decision #35). Fill `templates/annotation-template.html`
   with the images/v1 manifest and open it. One row per image — `#imgIndex`,
   thumbnail, surrounding context, and an A/B/C single-choice column:

   | imgIndex | 缩略图 | 上下文 | A 丢弃 | B 保留 | C 转表格 |
   |---|---|---|---|---|---|
   | 2 | <img…> | 装饰分隔图 | ○ | ○ | ○ |
   | 4 | <img…> | 关系图 | ○ | ○ | ○ |
   | 5 | <img…> | 表格 | ○ | ○ | ○ |

3. **Capture decisions** (decision #35 — widget-first retired):
   - **Sole path**: fill `templates/annotation-template.html` with the
     `images.json` manifest, open it for the Human, and have the Human tick
     A/B/C and click **Export**. The exported string is the durable hand-off;
     the human pastes it into chat. Do NOT attempt to read checkbox state back
     from a widget or DOM — E2E `TC-A8-02` proved agent-side reads return
     nothing (DOM state is invisible to the agent; screenshots/refresh lose it).
   - **Format**: compact string keyed by imgIndex, e.g. `A:2,9 B:4,41 C:5`.
     The template itself blocks export while any index is unannotated; the
     agent re-checks coverage on receipt. Any index not mentioned is
     **unannotated → stop and ask**, never guess.
   - `show_widget` may still be used to *display* the table, but it carries no
     state and is never the authoritative capture path.

4. **Apply the three actions** (Q8: the product is the source itself, not an
   annotations file). `orchestrate` applies them mechanically after the image
   gate releases — the Human/Agent already made the judgment; the orchestrator
   only copies bytes and inserts the decided text (never pre-labels/auto-transcribes):
   - **A 丢弃**: omit — no asset copy, no body reference (pre-existing refs removed).
   - **B 保留**: copy the image bytes from the manifest's `thumb` path into
     `material/.orchestrate-assets/`, then `ingest --assets` lands them in
     `source-raw/<slug>.assets/`; insert markdown reference `![图N]` targeting
     `../../source-raw/<slug>.assets/img-N.ext` before the image's original
     position (the `context` after-part anchor, usually a caption).
   - **C 转表格**: agent transcribes the table into an `img-N.md` file in the
     material dir's `transcriptions/` folder; the Human reviews it. The orchestrator
     inserts the reviewed table into the body; the original image is NOT kept
     (decision #33). Missing bytes/transcription blocks with exit 2 — no silent skip.

   The annotated body is written to a `fulltext.annotated.md` file in the material
   dir (the original `fulltext.md` is untouched, so re-entry is idempotent) and
   becomes the input to
   `ingest --emit-raw`, which lands `source-raw/<slug>.raw.md` (source layer, #30).
   Decisions, transcriptions, staging and the annotated copy all live in the
   material dir (bundle-external) and are discarded with it — only the resulting
   source/artifact (including B-class assets) enters the bundle.

5. **Continue the normal chain**: `ingest --from-raw` / `curate` → `audit` →
   `verify`. Note `--from-raw` never touches annotations (decision #31): the
   applied result is already inside the source.

## Invariants to preserve

- No AI **deciding A/B/C**; no `suggested_label` driving the decision (Q3, amended 2026-12-22).
- No persisted A/B/C annotations file, no new entry type (Q8). The one permitted
  frontmatter field is `x-zj-image-semantics` on B-class source entries, and only
  after Human confirmation (see amendment above).
- Unannotated images block the run — never silently default (Q7 fallback rule).
- C-class transcription always passes a Human review gate (decision #33).
- Templates (`templates/annotation-template.html`, `templates/review-template.html`)
  are agent-presented, self-contained HTML (no CDN); they are guidance, not a
  machine-checked interface. The machine-checked part is the `images.json`
  schema in `check-input`. `show_widget` is a display aid only — it carries no
  state and is never the authoritative capture path (#35, TC-A8-02).
- **Retired**: decision #32's Q4=A "widget-first with chat fallback" is
  superseded by #35 after E2E TC-A8-02/TC-A10-01 proved DOM checkbox state is
  unreadable by the agent. Editable textarea + exported decisions/corrections
  is the sole durable path. All other #32 clauses (Human-only, no persisted
  annotations, product folded into source-raw) remain in force.
