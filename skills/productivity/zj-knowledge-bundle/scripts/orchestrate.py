#!/usr/bin/env python3
"""orchestrate — sequence the six public actions into a default ingestion chain
with two mandatory Human/Agent gates (design decision #36).

Chain (all steps are subprocess calls on the real CLI seams):
    check-input -> [image gate] -> ingest --emit-raw -> [model gate]
    -> curate -> verify -> audit -> rebuild_index

Gates are MECHANICAL checks that a Human/Agent step happened; they never do the
semantic work (no AI deciding A/B/C, no auto-modeling — decisions #15/#26/#32/#35;
amended 2026-12-22: AI may DRAFT B-class image descriptions in scratch, but the
Human confirms them into x-zj-image-semantics — the gate never auto-confirms):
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
import shutil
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
def _decision_map(text: str) -> dict[int, str]:
    """Parse an exported A/B/C decision string into {imgIndex: letter}."""
    out: dict[int, str] = {}
    for token in text.split():
        if ":" not in token:
            continue
        letter, _, nums = token.partition(":")
        letter = letter.strip().upper()
        if letter not in ("A", "B", "C"):
            continue
        for n in nums.split(","):
            n = n.strip()
            if n.isdigit():
                out[int(n)] = letter
    return out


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
    covered = set(_decision_map(decisions.read_text(encoding="utf-8")))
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


# --- apply Human's A/B/C decisions (decision #32/#35 step 4) ----------------
def _anchor_index(lines: list[str], context: str) -> int | None:
    """Locate the image's original position in the cleaned body.

    images/v1 `context` is `<text before> | <text after>` from the same HTML;
    the after-part is the visible text right below the image (often a caption).
    Match it against the cleaned md with whitespace normalised. Returns the
    line index to insert BEFORE, or None (caller falls back to end-of-body).
    """
    after = context.split("|")[-1] if "|" in context else context
    key = re.sub(r"\s+", "", after).strip()[:24]
    if not key:
        return None
    for i, line in enumerate(lines):
        if key in re.sub(r"\s+", "", line):
            return i
    return None


def _apply_images(material: Path, slug: str) -> tuple[Path, Path] | str:
    """Apply the exported decisions to produce an annotated fulltext + assets.

    Returns (annotated_md, staging_assets_dir), or a fix hint string on a
    mechanical failure (e.g. a B image missing from the material dir, or a C
    transcription not yet produced/reviewed). All state stays in the material
    dir (bundle-external); the original fulltext.md is never modified, so
    re-entry is idempotent. The semantic judgment stays Human/Agent: this
    function only copies bytes and inserts what the Human already decided.
    """
    manifest = material / "images.json"
    decisions_file = material / "image-decisions.txt"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        decisions = _decision_map(decisions_file.read_text(encoding="utf-8"))
        lines = (material / "fulltext.md").read_text(encoding="utf-8").splitlines()
    except (OSError, json.JSONDecodeError) as exc:
        return f"{manifest}: annotated material unreadable ({exc}) -> regenerate material and decisions"

    staging = material / ".orchestrate-assets"
    if staging.is_dir():  # idempotent rebuild (no rmtree: safe-delete shim)
        for f in staging.rglob("*"):
            if f.is_file():
                f.unlink()
    else:
        staging.mkdir(parents=True, exist_ok=True)

    inserts: list[tuple[int, str]] = []
    for img in data.get("images") or []:
        if not isinstance(img, dict):
            continue
        idx = img.get("imgIndex")
        action = decisions.get(idx)
        if action is None:  # the gate already blocked this case; defensive
            continue
        if action == "A":
            # Drop any pre-existing reference for this image (no asset copy).
            lines = [ln for ln in lines if f"![图{idx}]" not in ln]
            continue
        if action == "B":
            thumb = img.get("thumb") or ""
            src = (material / thumb) if thumb else None
            if src is None or not src.is_file():
                return (f"{src or material / thumb}: B-class image missing -> "
                        "re-download the image into the material dir before orchestrate")
            ext = src.suffix or ".png"
            name = f"img-{idx}{ext}"
            shutil.copyfile(src, staging / name)
            payload = f"![图{idx}]({slug}/assets/{name})"
        else:  # C — transcription is agent-produced and Human-reviewed, not AI-auto
            tf = material / "transcriptions" / f"img-{idx}.md"
            if not tf.is_file():
                return (f"{tf}: C-class transcription missing -> agent transcribes the "
                        "table, Human reviews it, then write the markdown table to this file")
            payload = tf.read_text(encoding="utf-8").rstrip()
        pos = _anchor_index(lines, img.get("context") or "")
        if pos is None:
            print(f"orchestrate: image {idx} anchor not found in fulltext -> appended at end",
                  file=sys.stderr)
            pos = len(lines)
        inserts.append((pos, payload))

    for pos, payload in sorted(inserts, key=lambda x: x[0], reverse=True):
        lines.insert(pos, payload)
    annotated = material / "fulltext.annotated.md"
    annotated.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return annotated, staging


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

        # Step 2: apply Human's A/B/C decisions (#32/#35 step 4), then land source.
        # check-input already validated fulltext exists/non-empty; the annotated
        # copy is what ingest consumes, so B assets and C tables really land.
        annotated = material / "fulltext.md"
        assets: Path | None = None
        if (material / "images.json").is_file():
            applied = _apply_images(material, slug)
            if isinstance(applied, str):
                print(f"orchestrate: GATE image apply blocked -> {applied}", file=sys.stderr)
                return 2
            annotated, assets = applied
        ingest_args = ["--repo-root", str(root), "--url", ns.url,
                       "--fulltext", str(annotated), "--slug", slug, "--emit-raw"]
        if assets is not None:
            ingest_args += ["--assets", str(assets)]
        rc = _run("ingest.py", *ingest_args)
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
