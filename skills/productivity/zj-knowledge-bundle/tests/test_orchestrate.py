#!/usr/bin/env python3
"""Tests for the `orchestrate` action (design decision #36, process orchestration).

Contract under test:
- orchestrate sequences the six public actions via subprocess CLI seams;
- two mandatory Human/Agent gates block downstream work:
    * images — released by a decision string in <material>/image-decisions.txt
      covering every imgIndex of images.json (format `A:2,9 B:4 C:5`);
    * model  — released by a bundle entry carrying x-zj-opm whose sources[].id
      equals src-<slug> (source attribution, no persisted baseline);
- gates never do the semantic work (no AI pre-labeling, no auto-modeling);
- blocked = exit 2 + fix hint, NO `ERROR:` token (decision #20/#28);
- idempotent re-entry: running again with gates satisfied exits 0;
- state is never persisted inside the bundle (no new frontmatter fields).

Every test drives the real CLI via subprocess; no internal function calls.
Red state: orchestrate.py does not exist yet.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _fixture import BundleFixture

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"
ORCHESTRATE = SCRIPTS / "orchestrate.py"
URL = "https://x.example/post"
SLUG = "article"
SRC_ID = f"src-{SLUG}"


def run_orchestrate(bundle: BundleFixture, material: Path, *args: str):
    assert ORCHESTRATE.is_file(), "orchestrate.py missing — this is the red state"
    proc = subprocess.run(
        [sys.executable, str(ORCHESTRATE), "--repo-root", str(bundle.root),
         "--material-dir", str(material), "--url", URL, "--slug", SLUG, *args],
        capture_output=True, text=True,
    )
    return proc


def make_material(material: Path, *, image_indices: list[int] | None,
                  decisions: str | None = None) -> None:
    material.mkdir(parents=True, exist_ok=True)
    (material / "fulltext.md").write_text(
        "# 全文\n\n" + "正文内容，" * 60 + "\n", encoding="utf-8"
    )
    if image_indices is not None:
        images = []
        for i in image_indices:
            thumb_rel = f"assets/thumb{i}.png"
            tp = material / thumb_rel
            tp.parent.mkdir(parents=True, exist_ok=True)
            # A tiny but real image file: B-class decisions copy this into the bundle.
            tp.write_bytes(b"\x89PNG\r\n\x1a\n" + b"x" * 128)
            # context's after-part is a real anchor in fulltext.md so apply can
            # locate the image's original position (mirrors build_images_manifest).
            images.append({"imgIndex": i, "url": f"https://x/{i}.png",
                           "context": f"ctx {i} | 正文内容", "thumb": thumb_rel})
        data = {"schema": "images/v1", "images": images}
        (material / "images.json").write_text(json.dumps(data), encoding="utf-8")
    if decisions is not None:
        (material / "image-decisions.txt").write_text(decisions, encoding="utf-8")


def add_model_node(bundle: BundleFixture) -> None:
    """A modeled OPM node attributed to this article's source id."""
    bundle.write_entry(
        "ai-native/entities/modeled.md",
        okf={"sources": [{"id": SRC_ID, "url": URL}]},
        opm={"kind": "object", "id": "ai-native/entities/modeled",
             "opd_id": "ai-native/opds/root"},
    )
    bundle.write_graph({"edges": [], "opds": [
        {"id": "ai-native/opds/root", "parent_id": None,
         "members": ["ai-native/entities/modeled"]},
    ]})


class TestOrchestrateGates(unittest.TestCase):
    def test_01_image_gate_blocks_without_decisions(self):
        """images.json present, no decision string -> exit 2, image hint,
        ingest not run (no source entry landed)."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1, 2])

            p = run_orchestrate(bundle, material)
            self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))
            self.assertIn("image", (p.stdout + p.stderr).lower())
            self.assertNotIn("ERROR:", p.stdout + p.stderr)  # only audit owns ERROR:
            self.assertFalse((bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").exists())

    def test_02_image_gate_blocks_on_partial_decisions(self):
        """Decision string covering only imgIndex 1 of [1,2] -> still blocked."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1, 2], decisions="A:1")

            p = run_orchestrate(bundle, material)
            self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))
            self.assertFalse((bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").exists())

    def test_03_image_gate_releases_then_model_gate_blocks(self):
        """Complete decisions -> ingest lands, but no modeled node -> model gate blocks."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1, 2], decisions="A:1 B:2")

            p = run_orchestrate(bundle, material)
            self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))
            self.assertIn("model", (p.stdout + p.stderr).lower())
            # ingest ran before the model gate
            self.assertTrue((bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").is_file())
            self.assertTrue((bundle.root / "source-raw" / f"{SLUG}.raw.md").is_file())

    def test_04_full_chain_when_both_gates_satisfied(self):
        """Decisions complete + modeled node -> full chain, exit 0."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            add_model_node(bundle)
            material = root / "material"
            make_material(material, image_indices=[2, 9], decisions="A:2 B:9")

            p = run_orchestrate(bundle, material)
            self.assertEqual(p.returncode, 0, (p.stdout, p.stderr))
            self.assertIn("curated", p.stdout)   # curate ran
            self.assertIn("checked", p.stdout)   # audit ran
            self.assertIn("rebuilt", p.stdout)   # rebuild_index ran
            self.assertTrue((bundle.root / "source-raw" / f"{SLUG}.raw.md").is_file())

    def test_05_text_only_material_skips_image_gate(self):
        """No images.json -> image gate auto-skips; model gate still applies."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=None)

            p = run_orchestrate(bundle, material)
            self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))
            self.assertIn("model", (p.stdout + p.stderr).lower())
            self.assertNotIn("image-decisions", (p.stdout + p.stderr).lower())
            self.assertTrue((bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").is_file())


class TestOrchestrateIdempotence(unittest.TestCase):
    def test_06_rerun_with_gates_satisfied_is_idempotent(self):
        """Same command twice -> both exit 0, no duplicate/error (gates re-scanned)."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            add_model_node(bundle)
            material = root / "material"
            make_material(material, image_indices=[1], decisions="B:1")

            p1 = run_orchestrate(bundle, material)
            self.assertEqual(p1.returncode, 0, (p1.stdout, p1.stderr))
            p2 = run_orchestrate(bundle, material)
            self.assertEqual(p2.returncode, 0, (p2.stdout, p2.stderr))
            # still exactly one pair of source entries (no duplication)
            self.assertEqual(len(list((bundle.root / "source-raw").glob(f"{SLUG}.raw*.md"))), 1)
            self.assertEqual(
                len(list((bundle.root / "opm-finished-products" / "topic-a").glob(f"{SLUG}.fulltext*.md"))), 1
            )

    def test_07_no_state_written_inside_bundle(self):
        """Gate state is never persisted into the bundle tree."""
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=None)
            add_model_node(bundle)

            before = {p.relative_to(bundle.root) for p in bundle.root.rglob("*")
                      if p.is_file() and ".git" not in p.parts}
            run_orchestrate(bundle, material)
            after = {p.relative_to(bundle.root) for p in bundle.root.rglob("*")
                     if p.is_file() and ".git" not in p.parts}
            # only the six actions' own artifacts may appear — no orchestration state
            new = after - before
            self.assertFalse([p for p in new if "orchestrat" in str(p).lower()], new)


class TestOrchestrateApply(unittest.TestCase):
    """Decision #32/#35 step 4: the image gate's decisions must actually be
    APPLIED before ingest. Gate coverage alone is a fake green — B-class must
    copy the image into the bundle and add a relative body reference, A must
    not, C must require an agent-produced/Human-reviewed transcription.
    """

    def _run_with(self, material: Path, bundle: BundleFixture, decisions: str):
        add_model_node(bundle)
        (material / "image-decisions.txt").write_text(decisions, encoding="utf-8")
        return run_orchestrate(bundle, material)

    def test_11_b_decision_copies_asset_and_adds_body_reference(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1])

            p = self._run_with(material, bundle, "B:1")
            self.assertEqual(p.returncode, 0, (p.stdout, p.stderr))
            asset = bundle.root / "source-raw" / f"{SLUG}.assets" / "img-1.png"
            self.assertTrue(asset.is_file(), "B-class image must be copied into the bundle")
            body = (bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").read_text(encoding="utf-8")
            self.assertIn(f"![图1](../../source-raw/{SLUG}.assets/img-1.png)", body)

    def test_12_a_decision_drops_image(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1])

            p = self._run_with(material, bundle, "A:1")
            self.assertEqual(p.returncode, 0, (p.stdout, p.stderr))
            self.assertFalse((bundle.root / "source-raw" / f"{SLUG}.assets" / "img-1.png").exists())
            body = (bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").read_text(encoding="utf-8")
            self.assertNotIn("![图1]", body)

    def test_13_c_decision_without_transcription_blocks(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1])

            p = self._run_with(material, bundle, "C:1")
            self.assertEqual(p.returncode, 2, (p.stdout, p.stderr))
            self.assertIn("transcription", (p.stdout + p.stderr).lower())
            self.assertNotIn("ERROR:", p.stdout + p.stderr)
            self.assertFalse((bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").exists())

    def test_14_c_decision_with_transcription_inserts_table_no_original_image(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1])
            td = material / "transcriptions"
            td.mkdir(parents=True, exist_ok=True)
            (td / "img-1.md").write_text("| 列A | 列B |\n| --- | --- |\n| x | y |\n", encoding="utf-8")

            p = self._run_with(material, bundle, "C:1")
            self.assertEqual(p.returncode, 0, (p.stdout, p.stderr))
            body = (bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").read_text(encoding="utf-8")
            self.assertIn("| 列A | 列B |", body)
            self.assertNotIn("![图1]", body)
            self.assertFalse((bundle.root / "source-raw" / f"{SLUG}.assets" / "img-1.png").exists())

    def test_15_apply_is_idempotent_no_duplicate_references(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            make_material(material, image_indices=[1])
            self._run_with(material, bundle, "B:1")
            p2 = self._run_with(material, bundle, "B:1")
            self.assertEqual(p2.returncode, 0, (p2.stdout, p2.stderr))
            body = (bundle.root / "opm-finished-products" / "topic-a" / f"{SLUG}.fulltext.md").read_text(encoding="utf-8")
            self.assertEqual(body.count("![图1]"), 1)


class TestOrchestrateSlugParity(unittest.TestCase):
    def test_09_slug_derivation_matches_ingest(self):
        """orchestrate must derive the same slug as ingest.slug_from_url (#36).

        A URL with a query string, uppercase and underscore: a model attributed
        with the source id ingest would produce (src-<ingest-slug>) must release
        the gate. The old orchestrate derivation (lowercase + hyphens, query
        kept) produced a different slug, so the gate never released.
        ingest.slug_from_url is the independent authority here (the spec says
        'match ingest'), not the code under test.
        """
        # Make ingest.slug_from_url importable (independent oracle).
        sys.path.insert(0, str(SCRIPTS))
        from ingest import slug_from_url  # type: ignore
        tricky_url = "https://x.example/Post_A?utm=1"
        expected_slug = slug_from_url(tricky_url)  # oracle = ingest's own function
        self.assertEqual(expected_slug, "Post_A")  # pin the oracle's known-good value
        src_id = f"src-{expected_slug}"

        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            # Human models the article using the source id ingest would assign.
            bundle.write_entry(
                "ai-native/entities/modeled.md",
                okf={"sources": [{"id": src_id, "url": tricky_url}]},
                opm={"kind": "object", "id": "ai-native/entities/modeled",
                     "opd_id": "ai-native/opds/root"},
            )
            bundle.write_graph({"edges": [], "opds": [
                {"id": "ai-native/opds/root", "parent_id": None,
                 "members": ["ai-native/entities/modeled"]},
            ]})
            material = root / "material"
            make_material(material, image_indices=None)

            # No --slug: orchestrate derives it. Must match ingest's slug.
            proc = subprocess.run(
                [sys.executable, str(ORCHESTRATE), "--repo-root", str(bundle.root),
                 "--material-dir", str(material), "--url", tricky_url],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, (proc.stdout, proc.stderr))
            # The landed artifact carries the same slug.
            self.assertTrue((bundle.root / "opm-finished-products" / "topic-a" / f"{expected_slug}.fulltext.md").is_file())
            self.assertTrue((bundle.root / "source-raw" / f"{expected_slug}.raw.md").is_file())


class TestOrchestrateFailLoud(unittest.TestCase):
    def test_10_model_gate_fails_loud_without_pyyaml(self):
        """Orchestrate must fail loud when PyYAML is unavailable, not silently
        degrade to yaml=None (which makes the model gate permanently block with
        a misleading 'no OPM model' hint). Static seam: the source must not carry
        the silent-degradation pattern and must import yaml at module level like
        _core.py does (SystemExit(2) + stderr on missing dependency).
        """
        import ast
        src = ORCHESTRATE.read_text(encoding="utf-8")
        tree = ast.parse(src)
        # No `except ModuleNotFoundError: yaml = None` silent fallback.
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id == "yaml" \
                            and isinstance(node.value, ast.Constant) and node.value.value is None:
                        self.fail("orchestrate.py silently sets yaml=None — must fail loud")
        # Module-level `import yaml` present (fail-loud via _core-style import),
        # possibly inside a module-level try/except (the fail-loud pattern itself).
        def module_imports(body):
            found = []
            for n in body:
                if isinstance(n, ast.Import):
                    found.extend(alias.name for alias in n.names)
                elif isinstance(n, ast.Try):
                    found.extend(module_imports(n.body))
            return found
        self.assertIn(
            "yaml", module_imports(tree.body),
            "orchestrate.py must import yaml at module level (fail loud on missing dep)",
        )


class TestOrchestrateOffline(unittest.TestCase):
    def test_08_no_network_imports(self):
        """orchestrate must stay platform-neutral / offline like every other action."""
        import ast
        banned = {"urllib", "requests", "socket", "http", "sips"}
        tree = ast.parse(ORCHESTRATE.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    self.assertNotIn(a.name.split(".")[0], banned, a.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                self.assertNotIn(node.module.split(".")[0], banned, node.module)


if __name__ == "__main__":
    unittest.main()
