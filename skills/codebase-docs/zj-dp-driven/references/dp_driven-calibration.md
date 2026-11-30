# dp_driven calibration (§9.1)

Ratified-target page for the §9 metrics. This is the **owner-side evidence page** the skill
ships: when a §9 threshold is `calibrated: true`, the numbers and the evidence strength behind
them live here — a consumer holding the install can always check what their targets are based
on, instead of trusting a bare flag. It implements §9.1 layers ⑤ (Human ratification) and
⑥ (write-back) of the calibration rollup mechanism designed in
`docs/designs/zj-dp-driven-skill-design.md` §9.1 (reviewer context, not shipped).

## What ships and what never ships

* **Ships**: pooled aggregate statistics, per-tier sample counts, the ratified values below,
  and the decision log. Aggregates only — averaged over runs by pooling *counts*.
* **Never ships**: per-export rows, export fingerprints, raw consumer data. Raw exports are
  received out-of-band (standing intake issue), stay in the process zone, and are deleted after
  rollup; they never enter git (§5.4).

## Pipeline position

```
consumer:  metrics export --anonymous        (① emit — the only export path, anonymized)
   ↓ out-of-band (a human ships it; the skill never transmits, §5.4)
standing intake issue                       (② transport)
   ↓
process zone, not git                       (③ receive — raw exports die here after rollup)
   ↓
metrics rollup EXPORT...                    (④ pool — counts, never per-run percentages;
   ↓                                          sample = distinct fingerprints; never writes thresholds)
HUMAN ratifies or revises a Target          (⑤ this page — the only place a value becomes official)
   ↓ same PR: edit the JSON block + the CALIBRATION_* constants in dp_driven_metrics.py
report() reads the build-time copy          (⑥ runtime reads only its own constants)
```

Lock: `ratified_drift()` (in `dp_driven_metrics.py`, exercised by
`tests/test_dp_driven_rollup.py`) compares the JSON block below against the code constants.
If they disagree, the suite is red — the page and the constants move in the same PR, never
separately.

## Tier conditions (closed set, §9.1)

Sample size = **distinct export fingerprints** (content-hash dedup; deliberately conservative —
two consumers running identical-shaped runs yield one fingerprint, and we under-count evidence
rather than double-weight it). Raw received count is reported alongside, never used as N.

| Tier | Semantics | Members | `calibrated: true` requires |
|---|---|---|---|
| **A — establish a band** | no prior allowed (§9: `threshold: null`); first data only *describes* | `token_per_effort`, `orchestration_rounds` | ≥ 2 distinct fingerprints with that datum; ratified values are labelled *descriptive, not acceptance criteria* |
| **B — test the seed** | field data may confirm or revise the initial estimate; revision is a Human decision, logged below | `cohesion_hit_rate` (≥ 80%), `settlement_trigger_rate` (≤ 10%) | ≥ 3 distinct fingerprints **and** pooled denominator ≥ 10 (a thin-sample 80% means nothing) |
| **C — confirm an invariant** | a violation is a **bug report**, never a threshold relaxation | `reflow_correctness` (= 100%) | ≥ 1 distinct fingerprint with zero pooled violations; any violation goes to the defect channel and the threshold does not move |

Missing datum is an allowed state, not a zero: `token_per_effort` depends on the consumer
running `metrics record --type token`; runs without it contribute to no numerator or
denominator, and tier A lagging never blocks B/C ratification.

## How to ratify (owner runbook)

1. Collect exports from the intake issue into the process zone.
2. `metrics rollup a.json b.json ...` — read the pooled block and the per-tier `readiness`.
3. If a tier is ready, decide (as the Human) whether to adopt, revise, or hold each target.
4. In the same PR: update the JSON block below **and** the `CALIBRATION_KEY` /
   `CALIBRATION_RATIFIED` constants in `dp_driven_metrics.py`, add a `decision_log` entry.
   The suite must stay green (`ratified_drift` empty).
5. Keep the released page aggregate-only. Never paste an export or fingerprint here.

## Ratified state

```json
{
  "schema": "dp-driven-calibration-ratified/v1",
  "key": null,
  "ratified": {},
  "decision_log": []
}
```

* `key` — the calibration key the code constants must equal; `null` until the first
  ratification. `report()` shows `calibrated: true` only when this is non-null **and**
  `ratified` is non-empty.
* `ratified` — metric key → `{"threshold": <number|null>, "direction": "<gte|lte|eq|null>"}`.
  Only metrics whose tier condition is met may appear here; adding one outside its tier is a
  contract violation the tests reject.
* `decision_log` — one entry per ratification decision (append-only, Human-written):
  `{"date": "<YYYY-MM-DD>", "metric": "<key>", "action": "<adopt|revise|hold>",
    "value": <number|null>, "tier": "<A|B|C>",
    "evidence": "<distinct fingerprints, pooled denominator, rollup output summary>"}`.

## Honesty boundary

`calibrated: true` in `metrics report` means **a Human ratified this value** — it never means
"the field data met the tier". Tier readiness is computed by `metrics rollup`; whether the
Human followed it is recorded in `decision_log`. The report cannot certify data quality the
skill never observed.
