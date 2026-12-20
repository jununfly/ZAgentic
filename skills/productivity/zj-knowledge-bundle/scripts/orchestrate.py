#!/usr/bin/env python3
"""orchestrate — sequence the six public actions into a default ingestion chain
with two mandatory Human/Agent gates (design decision #36).

Chain (all steps are subprocess calls on the real CLI seams):
    check-input -> [image gate] -> ingest --emit-raw -> [model gate]
    -> curate -> verify -> audit -> rebuild_index

Gates are MECHANICAL checks that a Human/Agent step happened; they never do the
semantic work (no AI pre-labeling, no auto-modeling — decisions #15/#26/#32/#35):
  * image gate: <material>/images.json, when present and non-empty, requires a
    decision string in <material>/image-decisions.txt covering every imgIndex
    (format `A:2,9 B:4 C:5`). The decision string stays bundle-external and is
    discarded with the material dir (decision #32: annotations not persisted).
  * model gate: the bundle must hold an entry carrying `x-zj-opm` whose
    `sources[].id` equals `src-<slug>` — source attribution, no persisted
    baseline (decision #36 / Q7-A).

Exit codes (decision #20/#28): 0 = chain complete; 1 = audit validation failure
(propagated); 2 = mechanical failure or blocked gate. A blocked gate emits a
`<path>: <problem> -> <fix>` hint and NEVER the `ERROR:` token (audit alone owns
it). Idempotent: every run re-scans state; already-landed artifacts are reused.

No network, no writes to the bundle beyond what the six actions themselves write.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
# Reuse ingest's slug derivation as the single source of truth (design #36):
# the model gate checks src-<slug>, so orchestrate and ingest MUST derive the
# identical slug from the same URL. Runtime-closure safe: same script dir.
sys.path.insert(0, str(SCRIPTS))
from ingest import slug_from_url  # noqa: E402

try:
    import yaml  # fail loud on missing PyYAML, like _core.py (never silent degrade)
except ModuleNotFoundError as exc:  # pragma: no cover - environment-dependent
    sys.stderr.write("error: PyYAML is required by zj-knowledge-bundle\n")
    raise SystemExit(2) from exc


# --- gates ------------------------------------------------------------------
def _image_gate(material: Path) -> str | None:
    """Return a fix hint if the image gate blocks; None if released."""
    manifest = material / "images.json"
    if not manifest.is_file():
        return None  # text-only article: no images to annotate (#32)
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return f"{manifest}: images.json unreadable ({exc}) -> regenerate a valid images/v1 manifest"
    images = data.get("images") if isinstance(data, dict) else None
    if not isinstance(images, list) or not images:
        return None  # empty manifest is a legal text-only article
    wanted = {img.get("imgIndex") for img in images if isinstance(img, dict)}

    decisions = material / "image-decisions.txt"
    if not decisions.is_file():
        return (
            f"{decisions}: missing image annotation decisions -> "
            "annotate every imgIndex in images.json as A/B/C and export the "
            "decision string (e.g. 'A:2,9 B:4 C:5') to this file"
        )
    text = decisions.read_text(encoding="utf-8").strip()
    covered: set = set()
    for token in text.split():
        if ":" not in token:
            continue
        letter, _, nums = token.partition(":")
        if letter.strip().upper() not in ("A", "B", "C"):
            continue
        for n in nums.split(","):
            n = n.strip()
            if n.isdigit():
                covered.add(int(n))
    missing = sorted(wanted - covered, key=str)
    if missing:
        return (
            f"{decisions}: image annotation incomplete, missing imgIndex {missing} -> "
            "add A/B/C decisions for every imgIndex and re-export the string"
        )
    return None


def _model_gate(root: Path, src_id: str) -> str | None:
    """Return a fix hint if the model gate blocks; None if released."""
    for p in sorted(root.rglob("*.md")):
        rel = p.relative_to(root)
        if p.name in ("index.md", "log.md") or any(x.startswith(".") for x in rel.parts):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        m = re.match(r"^---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
        if not m:
            continue
        fm = None
        try:
            fm = yaml.safe_load(m.group(1))
        except Exception:
            fm = None
        if not isinstance(fm, dict) or "x-zj-opm" not in fm:
            continue
        sources = fm.get("sources") or []
        if isinstance(sources, dict):
            sources = [sources]
        if any(isinstance(s, dict) and s.get("id") == src_id for s in sources):
            return None
    return (
        f"{root}: no OPM model attributed to {src_id} -> "
        "model this article into object/process entries with x-zj-opm and a "
        "sources[].id matching this article, then re-run orchestrate"
    )


# --- subprocess seam --------------------------------------------------------
def _run(script: str, *args: str) -> int:
    """Run one action CLI, stream its output, return its exit code."""
    path = SCRIPTS / script
    if not path.is_file():
        print(f"orchestrate: CLI seam {script} missing -> install the skill fully", file=sys.stderr)
        return 2
    proc = subprocess.run([sys.executable, str(path), *args], capture_output=True, text=True)
    if proc.stdout:
        print(proc.stdout, end="" if proc.stdout.endswith("\n") else "\n")
    if proc.stderr:
        print(proc.stderr, end="" if proc.stderr.endswith("\n") else "\n", file=sys.stderr)
    return proc.returncode


def main() -> int:
    try:
        ap = argparse.ArgumentParser(prog="orchestrate")
        ap.add_argument("--repo-root", required=True)
        ap.add_argument("--material-dir", required=True)
        ap.add_argument("--url", required=True)
        ap.add_argument("--slug")
        ns = ap.parse_args()

        root = Path(ns.repo_root).resolve()
        material = Path(ns.material_dir).resolve()
        if not root.is_dir():
            print("--repo-root: not a directory -> pass an existing bundle root", file=sys.stderr)
            return 2
        if not material.is_dir():
            print("--material-dir: not a directory -> pass the material dir", file=sys.stderr)
            return 2
        slug = ns.slug or slug_from_url(ns.url)

        print(f"orchestrate: chain start (slug={slug})")
        # Step 1: mechanical preflight
        rc = _run("check_input.py", str(material))
        if rc != 0:
            return rc

        # Gate 1: image annotation (Human-only; we only check the decision string)
        hint = _image_gate(material)
        if hint:
            print(f"orchestrate: GATE image blocked -> {hint}", file=sys.stderr)
            return 2

        # Step 2: land source + artifact (check-input already validated fulltext exists/non-empty)
        fulltext = material / "fulltext.md"
        rc = _run("ingest.py", "--repo-root", str(root), "--url", ns.url,
                  "--fulltext", str(fulltext), "--slug", slug, "--emit-raw")
        if rc != 0:
            return rc

        # Gate 2: OPM modeling (Human/Agent-only; we only check attribution)
        hint = _model_gate(root, f"src-{slug}")
        if hint:
            print(f"orchestrate: GATE model blocked -> {hint}", file=sys.stderr)
            return 2

        # Steps 3-6: derived rendering, verification, audit, cache
        for script in ("curate.py", "verify.py", "audit.py", "rebuild_index.py"):
            rc = _run(script, "--repo-root", str(root))
            if rc != 0:
                return rc

        print("orchestrate: chain complete")
        return 0
    except Exception as exc:
        print(f"orchestrate runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
