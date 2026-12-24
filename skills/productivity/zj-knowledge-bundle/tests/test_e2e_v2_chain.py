#!/usr/bin/env python3
"""E2E chain test (finding 6 / task 4): the v2 image pipeline across CLI seams.

Unlike the per-script unit tests, this drives the real command chain end to end
and asserts the SEAMS hold: the manifest emitted by build_images_manifest is
accepted by check-input; the annotated body lands as raw+fulltext via ingest;
and the bundle still passes audit. This is the gap F4 identified — unit-green
does not prove the pieces compose.

Chain: source.html -> build_images_manifest -> images.json -> check-input
       -> annotated body -> ingest --emit-raw -> audit
Every step is a subprocess on the real CLI. No network, no sips, no internal
function calls. Offline and deterministic.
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


def run(script: str, *args: str):
    p = SCRIPTS / script
    assert p.is_file(), f"CLI seam {script} missing — red state"
    return subprocess.run([sys.executable, str(p), *args], capture_output=True, text=True)


class TestE2EV2Chain(unittest.TestCase):
    def _html(self, path: Path) -> None:
        path.write_text(
            "<html><body>"
            "<p>第一段正文。</p>"
            '<img style="width:100px" data-src="https://x/1.png" alt="a">'
            "<p>第二段正文。</p>"
            '<img data-src="https://x/2.png" alt="b">'
            '<img src="https://x/plain.png" alt="no-data-src">'
            "<p>结尾。</p>"
            "</body></html>",
            encoding="utf-8",
        )

    def test_01_full_chain_manifest_to_audit(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            bundle = BundleFixture(root / "bundle")
            bundle.standard()
            material = root / "material"
            material.mkdir()

            # Step 1: local HTML -> images/v1 manifest (only data-src counted)
            html = material / "source.html"
            self._html(html)
            manifest = material / "images.json"
            p1 = run("build_images_manifest.py", str(html), "--out", str(manifest))
            assert p1.returncode == 0, p1.stderr
            data = json.loads(manifest.read_text(encoding="utf-8"))
            assert data["schema"] == "images/v1"
            assert [x["imgIndex"] for x in data["images"]] == [1, 2]  # plain src skipped

            # Step 2: check-input accepts the emitted manifest (seam: schema handoff)
            run("check_input.py", str(material))
            # fulltext.md is written by the generic fetch tool; supply it here
            (material / "fulltext.md").write_text(
                "# 全文\n\n正文一。\n\n![a](assets/thumb/img-1.png)\n\n正文二。\n\n![b](assets/thumb/img-2.png)\n",
                encoding="utf-8",
            )
            p2 = run("check_input.py", str(material))
            assert p2.returncode == 0, p2.stderr
            assert "2 张图" in p2.stdout, p2.stdout  # manifest count reaches the checklist
            # Decision #35: the gate advisory must route to the canonical template
            # and forbid chat-typed decisions (seam between check-input and the
            # Human annotation step — not covered by the manifest-count assert).
            assert "annotation-template.html" in p2.stdout, p2.stdout
            assert "禁止" in p2.stdout and "打字" in p2.stdout, p2.stdout

            # Step 3: annotated body -> ingest --emit-raw (seam: raw+fulltext landing).
            # Asset refs use Layout B path (../../source-raw/<slug>.assets/...), NOT
            # assets/... which resolves against entry dir (TC-A4-03). We place
            # real placeholder assets so audit sees no broken bundle-internal link.
            assets = bundle.root / "source-raw" / "e2e.assets" / "thumb"
            assets.mkdir(parents=True, exist_ok=True)
            for n in (1, 2):
                (assets / f"img-{n}.png").write_bytes(b"\x89PNG\r\n\x1a\n")
            body = material / "annotated-body.md"
            body.write_text(
                "---\ntype: source-raw\n---\n\n# 全文\n\n正文一。\n\n"
                "![a](../../source-raw/e2e.assets/thumb/img-1.png)\n\n正文二。\n\n"
                "![b](../../source-raw/e2e.assets/thumb/img-2.png)\n",
                encoding="utf-8",
            )
            p3 = run("ingest.py", "--repo-root", str(bundle.root), "--url",
                     "https://x.example/post", "--fulltext", str(body),
                     "--slug", "e2e", "--emit-raw")
            assert p3.returncode == 0, p3.stderr
            assert (bundle.root / "opm-finished-products" / "topic-a" / "e2e.fulltext.md").is_file()
            assert (bundle.root / "source-raw" / "e2e.raw.md").is_file()

            # Step 4: audit still passes with the two new source-layer entries
            p4 = run("audit.py", "--repo-root", str(bundle.root))
            assert p4.returncode == 0, (p4.stderr, p4.stdout)
            assert "checked" in p4.stdout.lower(), p4.stdout

    def test_02_no_data_src_chain_yields_empty_manifest_and_no_image_prompt(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            material = root / "material"
            material.mkdir()
            html = material / "source.html"
            html.write_text("<html><body><p>纯文本，含‘图’字但无图片</p></body></html>", encoding="utf-8")
            manifest = material / "images.json"
            p1 = run("build_images_manifest.py", str(html), "--out", str(manifest))
            assert p1.returncode == 0, p1.stderr
            assert json.loads(manifest.read_text(encoding="utf-8"))["images"] == []
            (material / "fulltext.md").write_text("一段足够长的正文，没有任何图片引用。" * 12, encoding="utf-8")
            p2 = run("check_input.py", str(material))
            assert p2.returncode == 0, p2.stderr
            # the old heuristic fired on the word 图; with a real empty manifest
            # the advisory must not claim images are present (TC-A2-01 seam)
            assert "含图片引用" not in p2.stdout, p2.stdout

    def test_03_offline_invariant_across_chain(self):
        # Every script in the chain must be import-clean of network modules.
        import ast
        banned = {"urllib", "requests", "socket", "http", "sips"}
        for name in ("build_images_manifest.py", "check_input.py", "ingest.py"):
            tree = ast.parse((SCRIPTS / name).read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        assert a.name.split(".")[0] not in banned, f"{name}: {a.name}"
                elif isinstance(node, ast.ImportFrom) and node.module:
                    assert node.module.split(".")[0] not in banned, f"{name}: {node.module}"
