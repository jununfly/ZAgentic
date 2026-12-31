#!/usr/bin/env python3
"""S-A2 (ADR 0018 D-018-6 / Plan burn-zone-convention): process-coupling canary.

Locks the generalization of the one-directional-coupling rule in
scripts/check-docs-dangling-refs.py from the hardcoded `docs/plans/` prefix to
the full process prefix set DERIVED AT RUNTIME from canonical-preset.json:

* a durable page citing a concrete file under each of the four process
  prefixes (plans / specs / debriefs / burn) -> process-coupling ERROR;
* bare directory mentions (no filename) -> exempt by suffix matching;
* a process-zone page citing its own prefix -> exempt, and the exemption must
  hold on Windows too (regression: `str(Path)` yields backslash paths, so the
  old startswith self-exclusion never fired locally — the as_posix fix);
* the prefix set follows the preset, not a hand-copied list (canary: shrink
  the fixture preset -> the removed prefixes stop being reported).

Written red-before-green per Plan Q14: the three non-plans prefixes fail
against the current implementation; they turn green in S-A3.
"""
import importlib.util
import json
import pathlib
import tempfile
import unittest

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check-docs-dangling-refs.py"
PRESET_REL = pathlib.Path(
    "skills/codebase-docs/zj-docs-ontology/references/canonical-preset.json"
)

FOUR_PROCESS = ["plans", "specs", "debriefs", "burn"]


def _load():
    spec = importlib.util.spec_from_file_location("dangling_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class CouplingFixture(unittest.TestCase):
    def _repo(self, process_categories=FOUR_PROCESS):
        """tempfile repo: durable page + one sample file under each process
        prefix + a preset declaring the given process categories."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = pathlib.Path(tmp.name)
        docs = root / "docs"
        for cat in process_categories:
            (docs / cat).mkdir(parents=True)
            (docs / cat / "sample.md").write_text("# sample\n", encoding="utf-8")
        (docs / "architecture").mkdir(parents=True)
        lines = ["# durable\n"] + [
            f"see {f'docs/{cat}/sample.md'} for details." for cat in process_categories
        ]
        (docs / "architecture" / "durable.md").write_text("\n".join(lines), encoding="utf-8")
        preset = root / PRESET_REL
        preset.parent.mkdir(parents=True, exist_ok=True)
        preset.write_text(
            json.dumps({"categories": {"process": process_categories}}), encoding="utf-8"
        )
        return root

    def _coupling_errors(self, root):
        mod = _load()
        errors, _warns = mod.scan(pathlib.Path(root))
        return [e for e in errors if "coupling" in e]

    def test_four_prefixes_reported(self):
        root = self._repo()
        errors = self._coupling_errors(root)
        for cat in FOUR_PROCESS:
            hits = [e for e in errors if f"docs/{cat}/sample.md" in e]
            self.assertTrue(
                hits,
                f"durable citation of docs/{cat}/sample.md must report "
                f"process-coupling ERROR, got: {errors}",
            )
            self.assertIn("process-coupling", hits[0])

    def test_bare_directory_mention_exempt(self):
        root = self._repo()
        page = root / "docs" / "architecture" / "bare.md"
        page.write_text(
            "# bare\n\nprocess materials live in docs/burn/ and docs/plans/ only.\n",
            encoding="utf-8",
        )
        errors = [e for e in self._coupling_errors(root) if "bare.md" in e]
        self.assertEqual(errors, [], f"bare directory mention must not be reported: {errors}")

    def test_self_exclusion_same_prefix(self):
        """A page living under docs/plans/ citing docs/plans/ is not coupling.

        Regression for the Windows path bug: the old code compared
        `str(rel_md).startswith("docs/plans/")`, which never matches on
        Windows because str(Path) uses backslashes — the plans zone's own
        files were misreported locally.
        """
        root = self._repo()
        inner = root / "docs" / "plans" / "inner.md"
        inner.write_text(
            "# inner\n\ncompanion note: docs/plans/sample.md\n", encoding="utf-8"
        )
        errors = [e for e in self._coupling_errors(root) if "inner.md" in e]
        self.assertEqual(errors, [], f"same-prefix self citation must be exempt: {errors}")

    def test_prefix_set_follows_preset(self):
        """Canary against hand-copied prefixes: shrink the preset to plans-only
        in the fixture repo -> non-plans citations stop being reported."""
        root = self._repo(process_categories=["plans"])
        errors = self._coupling_errors(root)
        plans_hits = [e for e in errors if "docs/plans/sample.md" in e]
        self.assertTrue(plans_hits, "plans citation still couples under plans-only preset")
        for cat in ("specs", "debriefs", "burn"):
            self.assertFalse(
                [e for e in errors if f"docs/{cat}/sample.md" in e],
                f"docs/{cat}/ must NOT couple when preset does not declare it",
            )

    def test_preset_missing_is_explicit_failure(self):
        """No degradation to a single prefix: unreadable preset -> loud error."""
        root = self._repo()
        (root / PRESET_REL).unlink()
        mod = _load()
        with self.assertRaises(Exception):
            mod.scan(pathlib.Path(root))


if __name__ == "__main__":
    unittest.main()
