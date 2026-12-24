#!/usr/bin/env python3
"""E2E chain for the scale + multimodal work (P0-P7).

Unit tests prove each new script works alone; this proves the PIECES COMPOSE
across real CLI seams (same philosophy as test_e2e_v2_chain.py). Every step is a
subprocess on the real CLI. No internal function calls, no network, deterministic.

Chains covered:
  C1 multimodal ingest:   csv -> multiformat -> ingest -> audit(cache) -> index -> query
  C2 image semantics:     AI draft -> Human confirm -> audit -> query (searchable)
  C3 reproducibility:     derived rebuild -> byte-equal -> canary clean; OPD inject -> red
  C4 incremental audit:   prime -> add doc -> audit(cache) byte-equal to full audit
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _fixture import BundleFixture  # noqa: E402


def run(script: str, *args: str):
    p = SCRIPTS / script
    assert p.is_file(), f"CLI seam {script} missing — red state"
    return subprocess.run([sys.executable, str(p), *args], capture_output=True, text=True)


class TestE2EScaleChain(unittest.TestCase):
    # ---------- C1: multimodal ingest ----------
    def test_c1_csv_ingest_to_query_chain(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            material.mkdir()

            csv = material / "data.csv"
            csv.write_text("name,type,desc\nalpha,object,first entity\nbeta,process,second entity\n", encoding="utf-8")
            fulltext = material / "fulltext.md"
            p1 = run("multiformat.py", "--input", str(csv), "--out", str(fulltext))
            assert p1.returncode == 0, p1.stderr
            assert "alpha" in fulltext.read_text(encoding="utf-8")

            p2 = run("ingest.py", "--repo-root", str(bundle.root), "--url",
                     "https://x.example/data", "--fulltext", str(fulltext), "--slug", "data", "--emit-raw")
            assert p2.returncode == 0, p2.stderr
            assert (bundle.root / "opm-finished-products" / "topic-a" / "data.fulltext.md").is_file()

            p3 = run("audit.py", "--repo-root", str(bundle.root))
            assert p3.returncode == 0, (p3.stderr, p3.stdout)
            assert "checked" in p3.stdout.lower()

            p4 = run("query.py", "--root", str(bundle.root), "--rebuild", "text:alpha")
            assert p4.returncode == 0, p4.stderr
            hits = json.loads(p4.stdout)
            assert any("data" in h["id"] for h in hits), p4.stdout

    # ---------- C2: image semantics ----------
    def test_c2_image_semantics_draft_confirm_search(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            scratch = root / "material"
            scratch.mkdir()

            # AI draft (never lands in source)
            p1 = run("image_semantics.py", "--root", str(bundle.root), "--img", "2",
                     "--draft-scratch", str(scratch), "--caption", "draft caption")
            assert p1.returncode == 0, p1.stderr
            draft = scratch / "image-semantics-draft-2.json"
            assert draft.is_file()

            # Human confirm -> lands in source
            target_id = "topic-a/entities/foo"
            p2 = run("image_semantics.py", "--root", str(bundle.root), "--img", "2",
                     "--draft-scratch", str(scratch), "--confirm",
                     "--caption", "needlephrase 水位图", "--description", "双11压测",
                     "--category", "content", "--reviewed-by", "human:zj", "--target-id", target_id)
            assert p2.returncode == 0, p2.stderr

            # audit still passes with the confirmed field
            p3 = run("audit.py", "--repo-root", str(bundle.root))
            assert p3.returncode == 0, (p3.stderr, p3.stdout)

            # searchable via index (the description layer's whole point)
            p4 = run("query.py", "--root", str(bundle.root), "--rebuild", "text:needlephrase")
            assert p4.returncode == 0, p4.stderr
            hits = json.loads(p4.stdout)
            assert target_id in [h["id"] for h in hits], p4.stdout

    def test_c2_unconfirmed_draft_never_lands(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            scratch = root / "material"
            scratch.mkdir()
            run("image_semantics.py", "--root", str(bundle.root), "--img", "3",
                "--draft-scratch", str(scratch), "--caption", "draft")
            # confirm WITHOUT reviewed_by -> exit non-zero, source untouched
            p = run("image_semantics.py", "--root", str(bundle.root), "--img", "3",
                    "--draft-scratch", str(scratch), "--confirm",
                    "--caption", "x", "--target-id", "topic-a/entities/foo")
            assert p.returncode != 0, "unconfirmed draft must be refused"
            assert "reviewed_by" in p.stderr, p.stderr
            # source has no semantics field
            src = bundle.root / "topic-a" / "entities" / "foo.md"
            assert "x-zj-image-semantics" not in src.read_text(encoding="utf-8")

    # ---------- C3: reproducibility ----------
    def test_c3_reproducible_clean_and_red(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            # clean -> all green
            p1 = run("reproducible.py", "--root", str(bundle.root), "--check", "all")
            assert p1.returncode == 0, p1.stderr
            report = json.loads(p1.stdout)
            assert report["ok"] and report["canary"]

            # inject OPD edge into authority via CLI seams (ingest source) -> red
            src = bundle.root / "topic-a" / "entities" / "foo.md"
            import yaml
            text = src.read_text(encoding="utf-8")
            m = __import__("re").match(r"^---\n(.*?)\n---(?:\n|$)", text, __import__("re").DOTALL)
            fm = json.loads(m.group(1)) if m.group(1).strip().startswith("{") else (yaml.safe_load(m.group(1)) or {})
            fm["edges"] = [{"source": "a", "target": "b"}]
            new_fm = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False).rstrip("\n")
            src.write_text(f"---\n{new_fm}\n---\n{text[m.end():]}", encoding="utf-8")
            p2 = run("reproducible.py", "--root", str(bundle.root), "--check", "canary")
            assert p2.returncode != 0, "OPD in authority must fail the canary"
            assert "E_OPD_IN_AUTHORITY" in p2.stderr, p2.stderr

    # ---------- C4: incremental audit ----------
    def test_c4_incremental_audit_byte_equal_to_full(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            # prime audit (builds parse cache)
            p1 = run("audit.py", "--repo-root", str(bundle.root))
            assert p1.returncode == 0, p1.stderr
            # full audit via --no-cache (authority direct)
            p2 = run("audit.py", "--repo-root", str(bundle.root), "--no-cache")
            assert p2.returncode == 0, p2.stderr
            # cached audit must report the same checked count (byte-equal semantics)
            checked_cached = [l for l in p1.stdout.splitlines() if l.startswith("checked:")]
            checked_full = [l for l in p2.stdout.splitlines() if l.startswith("checked:")]
            assert checked_cached == checked_full, (p1.stdout, p2.stdout)

            # add one new doc, re-audit cached -> checked increments by 1
            (bundle.root / "topic-a" / "entities" / "new.md").write_text(
                "---\n{\"type\": \"entity\"}\n---\n\nNew entry.\n", encoding="utf-8"
            )
            p3 = run("audit.py", "--repo-root", str(bundle.root))
            assert p3.returncode == 0, p3.stderr
            n_before = int(checked_full[0].split(":")[1])
            n_after = int([l for l in p3.stdout.splitlines() if l.startswith("checked:")][0].split(":")[1])
            assert n_after == n_before + 1, (n_before, n_after)


if __name__ == "__main__":
    unittest.main()
