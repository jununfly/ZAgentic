# Image annotation workflow (decision #32/#33)

This is an **agent-side procedure**, not a CLI action. The skill owns the
`images.json` schema (bundle-contract §Images manifest) and validates it via
`check-input`; the actual A/B/C judgment is a Human act (decision #26). The
agent's job is to present the image list in a way a Human can decide quickly,
capture the decisions, and apply them before `ingest --emit-raw`.

## Why Human-only (do not reintroduce AI pre-labeling)

zj's ruling: AI image-semantics labeling has low ROI and recall/precision keeps
hitting a ceiling — doing it partially is worse than not doing it. So there is
**no `suggested_label` field**; the Human decides every image. C-class table
transcription (below) is the only AI-assisted step, because structured
extraction ≠ semantic classification.

## The procedure

1. **Material ready**: generic tool produced a clean `fulltext.md` + an
   `images.json` manifest + an `assets/` directory, all in a material directory
   **outside** the bundle root (paths are runtime arguments, not skill files).
   `check-input <material-dir>` passes mechanical checks and prints the human
   checklist (one line: "images.json 含 N 张图：请逐张勾选 A/B/C").

2. **Present the table** (Q4=A). Render an inline interactive widget (agent's
   `show_widget`): a table with one row per image — `#imgIndex`, thumbnail,
   surrounding context, and an A/B/C single-choice column:

   | imgIndex | 缩略图 | 上下文 | A 丢弃 | B 保留 | C 转表格 |
   |---|---|---|---|---|---|
   | 2 | <img…> | 装饰分隔图 | ○ | ○ | ○ |
   | 4 | <img…> | 关系图 | ○ | ○ | ○ |
   | 5 | <img…> | 表格 | ○ | ○ | ○ |

3. **Capture decisions** (Q7: try-then-fallback):
   - **Preferred**: use a widget with real checkboxes + a "copy decisions" action;
     read the human's勾选 result back if the environment supports widget→agent
     return. Test this once; do not assume.
   - **Fallback** (if widget return is unsupported): the human answers in chat
     with a compact string keyed by imgIndex, e.g.
     `A:2,9 B:4,41 C:5`. The agent parses it; any index not mentioned is
     **unannotated → stop and ask**, never guess.

4. **Apply the three actions** to produce the annotated source (Q8: the
   annotation's product is the source itself, not an annotations file):
   - **A 丢弃**: omit the image entirely — no asset copy, no body reference.
   - **B 保留**: copy the image into `assets/`, keep a relative markdown image
     reference in the body at its original position.
   - **C 转表格**: AI transcribes the table image into a markdown table; the
     Human reviews the transcription before it is written into the body. The
     original image is NOT kept (decision #33).

   The cleaned, annotated body becomes the input to `ingest --emit-raw`, which
   lands `sources/<slug>.raw.md` (the source layer, decision #30). The temporary
   annotation decisions live only in the material dir (bundle-external) and are
   discarded with it — **nothing annotation-related enters the bundle** beyond
   the resulting source/artifact.

5. **Continue the normal chain**: `ingest --from-raw` / `curate` → `audit` →
   `verify`. Note `--from-raw` never touches annotations (decision #31): the
   applied result is already inside the source.

## Invariants to preserve

- No AI semantic labeling; no `suggested_label` (Q3).
- No persisted annotations file, no new entry type, no frontmatter field (Q8).
- Unannotated images block the run — never silently default (Q7 fallback rule).
- C-class transcription always passes a Human review gate (decision #33).
- Widget is an agent capability, not a skill contract — this file is guidance,
  not a machine-checked interface. The machine-checked part is `images.json`
  schema in `check-input`.
