#!/usr/bin/env python3
"""Contract tests for the bounded architecture documentation validator."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = SKILL_ROOT / "tests" / "fixtures"
MODULE_PATH = SKILL_ROOT / "scripts" / "validate_architecture_docs.py"
SPEC = importlib.util.spec_from_file_location("architecture_validator", MODULE_PATH)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VALIDATOR
SPEC.loader.exec_module(VALIDATOR)
sys.path.insert(0, str(SKILL_ROOT / "scripts"))
import concept_map as CM  # noqa: E402  (tests the concept-map B schema module directly)


class ArchitectureValidatorTest(unittest.TestCase):
    def codes(self, fixture: str) -> set[str]:
        diagnostics, _, _ = VALIDATOR.validate(FIXTURES / fixture)
        return {item.code for item in diagnostics}

    def test_accepts_minimal_and_multiview_handbooks(self) -> None:
        self.assertEqual(self.codes("valid-minimal"), set())
        self.assertEqual(self.codes("valid-multiview"), set())

    def test_accepts_a_lazy_architecture_category(self) -> None:
        self.assertEqual(self.codes("valid-lazy"), set())

    def test_rejects_duplicate_authority_and_source_drift(self) -> None:
        self.assertIn("AUTHORITY_ID_DUPLICATE", self.codes("invalid-duplicate-authority"))
        self.assertIn("SOURCE_TARGET_MISSING", self.codes("invalid-source-drift"))

    def test_rejects_unaccepted_adr(self) -> None:
        self.assertIn("ADR_UNACCEPTED", self.codes("invalid-adr"))

    def test_never_reads_process_or_fixture_payloads(self) -> None:
        diagnostics, reads, _ = VALIDATOR.validate(FIXTURES / "read-boundary")
        self.assertEqual(diagnostics, [])
        self.assertFalse(any(path.endswith("docs/plans/active.md") for path in reads))
        self.assertFalse(any(path.endswith("fixtures/payload.json") for path in reads))


class RoleDeclarationTest(unittest.TestCase):
    """issue #275 Fix 4 (L4) — the contract entry is the map's explicit
    `role:` declaration, never a path substring.

    The old judgment (`"/architecture/" in path`) forced the primary contract
    onto any page whose path contained the substring, so a supporting derived
    view landed under an `/architecture/` directory hit an ERROR wall of
    prefix, doc-kind, and authority-id failures it could not escape. The entry
    decision now lives where the map already binds authority: on the map entry
    itself. Undeclared pages fail open with a signal — declaration-missing is
    "information to add", not an "error fact" — and the signal is detected
    without reading the page, because the bounded-read contract (the
    read-boundary fixture) forbids opening pages outside the declared entries.
    """

    def run_validator(self, fixture: str):
        return VALIDATOR.validate(FIXTURES / fixture)

    def codes(self, fixture: str) -> set[str]:
        return {item.code for item in self.run_validator(fixture)[0]}

    def errors(self, fixture: str) -> set[str]:
        return {item.code for item in self.run_validator(fixture)[0] if not item.signal}

    def signals(self, fixture: str) -> set[str]:
        return {item.code for item in self.run_validator(fixture)[0] if item.signal}

    def test_a_declared_supporting_view_is_fully_exempt(self) -> None:
        # Regression for the #275 repro: under the substring judgment this
        # derived view (no ta- prefix, non-architecture doc-kind) triggered
        # the primary-contract ERROR wall. With `role: supporting` declared,
        # nothing fires.
        self.assertEqual(self.codes("role-supporting"), set())

    def test_an_undeclared_architecture_page_fails_open_with_a_signal(self) -> None:
        # The undeclared page carries no front matter at all, so applying the
        # primary contract would produce PAGE_KIND_INVALID and
        # PAGE_AUTHORITY_INVALID. Fail-open: zero errors, one reminder signal.
        self.assertEqual(self.errors("role-undeclared"), set())
        self.assertEqual(self.signals("role-undeclared"), {"PAGE_ROLE_UNDECLARED"})

    def test_the_undeclared_signal_is_detected_without_reading_the_page(self) -> None:
        reads = self.run_validator("role-undeclared")[1]
        self.assertFalse(any(path.endswith("ta-legacy-mirror.md") for path in reads))

    def test_a_page_role_in_frontmatter_is_rejected_as_out_of_map(self) -> None:
        # map entry level is the only legal declaration position; a page-side
        # `page-role:` residue is a second source of truth and must be named.
        self.assertIn("ROLE_DECLARATION_OUT_OF_MAP", self.signals("role-out-of-map"))
        self.assertEqual(self.errors("role-out-of-map"), set())
        self.assertNotIn("PAGE_ROLE_UNDECLARED", self.codes("role-out-of-map"))

    def test_signal_only_findings_do_not_fail_the_exit_code(self) -> None:
        # L7 boundary: the role scan is an audit surface, not a gate. A run
        # whose only finding is a declaration-missing signal must still exit 0.
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / "role-undeclared")],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn("signal PAGE_ROLE_UNDECLARED", proc.stdout)


ADR_PRIMARY = "adr-primary-in-map"


class PrimaryAuthorityBindingTest(unittest.TestCase):
    """issue #367 — `role: primary` is the ontology authority-binding
    declaration, not an architecture-view selector. The same field is shared
    with zj-docs-ontology, where an ADR is legitimately the durable authority.
    Only pages whose declared doc-kind is in the architecture family receive
    the view contract; a primary ADR stays clean and keeps its authority checks.
    """

    def validate(self, fixture: str = ADR_PRIMARY):
        return VALIDATOR.validate(FIXTURES / fixture)

    def codes(self, fixture: str = ADR_PRIMARY) -> set[str]:
        return {item.code for item in self.validate(fixture)[0]}

    def test_a_primary_adr_in_the_map_is_clean(self) -> None:
        # Before the fix: PAGE_KIND_INVALID + PAGE_NAME_PREFIX + 5x
        # PAGE_CONTRACT_MISSING + PAGE_PROCESS_HEADING, and exit 1.
        self.assertEqual(set(), self.codes())

    def test_the_primary_adr_is_actually_read(self) -> None:
        # Green must not mean "silently skipped".
        _, reads, _ = self.validate()
        self.assertTrue(
            any(path.endswith("docs/zj-adr/0001-canonical-decision.md") for path in reads),
            reads,
        )

    def test_the_real_architecture_view_is_still_checked(self) -> None:
        # The exemption is by kind, not a wholesale switch-off of the validator.
        with mutated_fixture(ADR_PRIMARY) as repo:
            page = repo / "docs" / "architecture" / "ta-overview.md"
            page.write_text(page.read_text(encoding="utf-8").replace("## Question\n", ""))
            self.assertIn("PAGE_CONTRACT_MISSING", {item.code for item in VALIDATOR.validate(repo)[0]})

    def test_authority_binding_still_fires_for_a_primary_adr(self) -> None:
        # Dropping the view contract may not drop the authority layer: the ADR
        # is still a primary authority page and must carry an authority-id.
        with mutated_fixture(ADR_PRIMARY) as repo:
            adr = repo / "docs" / "zj-adr" / "0001-canonical-decision.md"
            adr.write_text(
                adr.read_text(encoding="utf-8").replace("authority-id: docs.adr.canonical-decision\n", "")
            )
            self.assertIn("AUTHORITY_ID_MISSING", {item.code for item in VALIDATOR.validate(repo)[0]})

    def test_an_unknown_primary_doc_kind_is_still_rejected(self) -> None:
        # The exemption is for *known* non-architecture kinds, not for a missing
        # or misspelled kind. PAGE_KIND_INVALID must stay reachable.
        with mutated_fixture(ADR_PRIMARY) as repo:
            adr = repo / "docs" / "zj-adr" / "0001-canonical-decision.md"
            adr.write_text(
                adr.read_text(encoding="utf-8").replace("doc-kind: adr", "doc-kind: not-a-kind")
            )
            self.assertIn("PAGE_KIND_INVALID", {item.code for item in VALIDATOR.validate(repo)[0]})

    def test_an_unknown_architecture_family_kind_is_still_rejected(self) -> None:
        # A kind that claims the architecture family but is absent from the
        # derived domain must not become a free pass. This also keeps the
        # shared-conventions canary able to detect a hardcoded kind enum.
        with mutated_fixture(ADR_PRIMARY) as repo:
            adr = repo / "docs" / "zj-adr" / "0001-canonical-decision.md"
            adr.write_text(
                adr.read_text(encoding="utf-8").replace(
                    "doc-kind: adr", "doc-kind: architecture-canary-ish"
                )
            )
            self.assertIn("PAGE_KIND_INVALID", {item.code for item in VALIDATOR.validate(repo)[0]})

    def test_the_fixture_exits_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / ADR_PRIMARY)],
            capture_output=True, text=True,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)


NAMING = "invalid-page-naming"
STABLE_CONTROL = "docs/architecture/ta-catalog.md"
EXTERNAL = "valid-external-layout"


class PageNamingTest(unittest.TestCase):
    """#49 — a mapped architecture page must carry a stable name.

    Stable means: prefixed `ta-` / `ba-` / `pa-`, lowercase and hyphenated,
    and free of dates, commit shas, versions, and temporary-status words. A
    name that encodes *when* it was written or *how current* it is will rot
    the first time the page is revised.
    """

    def diagnostics(self, fixture: str):
        return VALIDATOR.validate(FIXTURES / fixture)[0]

    def codes_for(self, path: str, fixture: str = NAMING) -> set[str]:
        return {item.code for item in self.diagnostics(fixture) if item.path == path}

    def test_rejects_a_date_stamped_name(self) -> None:
        self.assertIn("PAGE_NAME_DATE", self.codes_for("docs/architecture/ta-overview-2026-09-10.md"))

    def test_rejects_a_commit_sha_name(self) -> None:
        self.assertIn("PAGE_NAME_DATE", self.codes_for("docs/architecture/ta-flow-9f3c1ab.md"))

    def test_rejects_a_missing_prefix(self) -> None:
        self.assertIn("PAGE_NAME_PREFIX", self.codes_for("docs/architecture/overview.md"))

    def test_rejects_a_name_that_is_not_lowercase_hyphenated(self) -> None:
        self.assertIn("PAGE_NAME_SHAPE", self.codes_for("docs/architecture/ta-Checkout_Flow.md"))

    def test_rejects_version_and_temporary_status_names(self) -> None:
        self.assertIn("PAGE_NAME_VERSION_OR_STATUS", self.codes_for("docs/architecture/ta-catalog-v2.md"))
        self.assertIn("PAGE_NAME_VERSION_OR_STATUS", self.codes_for("docs/architecture/ta-catalog-draft.md"))

    def test_leaves_the_stable_control_page_alone(self) -> None:
        self.assertEqual(set(), self.codes_for(STABLE_CONTROL))

    def test_adds_no_naming_diagnostics_to_valid_fixtures(self) -> None:
        for fixture in ("valid-minimal", "valid-multiview", "valid-lazy", EXTERNAL):
            codes = {item.code for item in self.diagnostics(fixture) if item.code.startswith("PAGE_NAME")}
            self.assertEqual(set(), codes, fixture)


class ExternalLayoutTest(unittest.TestCase):
    """#52 — the validator must survive a repository shaped unlike this one.

    The other valid fixtures all share ZAgentic's layout, so green on them only
    proves self-consistency. `valid-external-layout` has no `docs/` tree at all,
    keeps its map at `handbook/map.md`, and nests architecture pages one level
    deeper. Two things have to hold: the layout produces no diagnostics, and the
    pages are still genuinely checked — otherwise "no diagnostics" would just
    mean "nothing was looked at".
    """

    def mutated(self):
        """A throwaway copy, so a probe never edits the fixture in place."""
        return mutated_fixture()

    def codes_in(self, root: Path) -> set[str]:
        return {item.code for item in VALIDATOR.validate(root)[0]}

    def test_accepts_a_repository_without_a_docs_tree(self) -> None:
        diagnostics, reads, metadata = VALIDATOR.validate(FIXTURES / EXTERNAL)
        self.assertEqual([], diagnostics)
        self.assertEqual("explicit-pointer", metadata["origin"])
        self.assertEqual("handbook/map.md", metadata["map"])
        joined = "\n".join(reads)
        for page in ("ta-billing-engine", "pa-inference-router", "ba-tenant-model"):
            self.assertIn(page, joined)  # green must not mean "silently skipped"

    def test_unmapped_pages_are_never_read(self) -> None:
        """An unstable draft name and a date-stamped note are not the
        validator's business until the map claims them."""
        _, reads, _ = VALIDATOR.validate(FIXTURES / EXTERNAL)
        joined = "\n".join(reads)
        self.assertNotIn("drafts/ta-checkout-v2", joined)
        self.assertNotIn("notes/meeting-2026-01-02", joined)

    def test_the_layout_is_checked_not_skipped(self) -> None:
        """Drop a required view section: the contract diagnostic must appear."""
        with self.mutated() as repo:
            page = repo / "handbook" / "architecture" / "subsystems" / "ta-billing-engine.md"
            page.write_text(page.read_text().replace("## Responsibility\nx\n", ""))
            self.assertIn("PAGE_VIEW_CONTRACT_MISSING", self.codes_in(repo))

    def test_mapping_an_unstable_name_is_what_fails(self) -> None:
        """The negative control: the draft page is only wrong once the map points at it."""
        with self.mutated() as repo:
            map_path = repo / "handbook" / "map.md"
            map_path.write_text(
                map_path.read_text()
                + "- [Checkout draft](architecture/drafts/ta-checkout-v2.md) — role: primary; authority-id: nimbus.flow.checkout\n"
            )
            self.assertIn("PAGE_NAME_VERSION_OR_STATUS", self.codes_in(repo))


@contextlib.contextmanager
def mutated_fixture(name: str = EXTERNAL):
    """A throwaway copy of a fixture, so a probe never edits it in place."""
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        shutil.copytree(FIXTURES / name, repo)
        yield repo


class InlinePathShapeTest(unittest.TestCase):
    """T7 / ticket:8 — Source map inline code is a path candidate only when it
    looks like a path. Descriptive symbols (function names, authority-ids, bare
    filenames, trailing-slash directory tokens) are prose, never paths.
    """

    DESCRIPTIVE = (
        ".scratch/",
        "domain.md",
        "domain-docs.md",
        "build_node_ir",
        "build_rollup",
        "ratified_drift",
        "design.human-coding-with-ai-best-practices",
        "design.human-coding-with-ai-screening-criteria",
    )

    PATHS = (
        "../designs/foo.md",
        "../../personal/zj-edit-article/agents",
        "./SKILL.md",
        "docs/agreements/foo.md",
    )

    def test_descriptive_symbols_are_not_path_candidates(self) -> None:
        for value in self.DESCRIPTIVE:
            with self.subTest(value=value):
                self.assertEqual([], VALIDATOR.INLINE_PATH_RE.findall(f"`{value}`"))

    def test_real_relative_paths_are_still_candidates(self) -> None:
        for value in self.PATHS:
            with self.subTest(value=value):
                self.assertEqual([value], VALIDATOR.INLINE_PATH_RE.findall(f"`{value}`"))


SOURCE_MAP_PAGE = "handbook/architecture/subsystems/ta-billing-engine.md"
PAGE_RELATIVE = "../../../src/billing/engine.rs"
ROOT_RELATIVE = "src/billing/engine.rs"
ESCAPING = "../../../../../src/billing/engine.rs"


class LinkBaseTest(unittest.TestCase):
    """#67 — one base, pinned rather than left to be inferred.

    Every relative path in a handbook resolves from the directory holding the
    file that writes it. Until #67 the `## Source map` was the exception and
    resolved from the repository root; the exception was invisible, because the
    entries written Markdown's way — 86 of them in this repository's own
    handbook — resolved outside the root and were dropped with no diagnostic at
    all. The section was never checked and the exit code still said 0.

    So each test resolves the same target both ways and asserts which spelling
    lands on the file. Asserting "the fixture is clean" is not enough: that
    passes under either base.
    """

    def codes_in(self, root: Path) -> set[str]:
        return {item.code for item in VALIDATOR.validate(root)[0]}

    def test_source_map_paths_resolve_from_the_page(self) -> None:
        root = (FIXTURES / EXTERNAL).resolve()
        page = root / SOURCE_MAP_PAGE
        resolved = dict(VALIDATOR.source_paths(root, page, page.read_text(encoding="utf-8")))
        self.assertEqual(root / "src" / "billing" / "engine.rs", resolved[PAGE_RELATIVE])

    def test_root_relative_spelling_is_what_fails(self) -> None:
        """The other spelling still resolves — to a path *under the page* — so
        a Source map written the old way is reported, not silently ignored."""
        with mutated_fixture() as repo:
            page = repo / SOURCE_MAP_PAGE
            page.write_text(page.read_text().replace(PAGE_RELATIVE, ROOT_RELATIVE))
            self.assertIn("SOURCE_TARGET_MISSING", self.codes_in(repo))

    def test_this_repository_source_maps_are_actually_resolved(self) -> None:
        """The control that #67 was about. This handbook was green before it
        too; what was missing is that its Source map entries resolved to files.
        A green exit code cannot tell those apart, so count the entries."""
        repo = handbook_repo()
        if repo is None:
            self.skipTest("not running inside a handbook repository")
        unresolved: list[str] = []
        checked = 0
        for page in sorted((repo / "docs").rglob("*.md")):
            text = page.read_text(encoding="utf-8")
            for value, target in VALIDATOR.source_paths(repo, page, text):
                checked += 1
                if target is None or not target.exists():
                    unresolved.append(f"{page.relative_to(repo).as_posix()}: {value}")
        self.assertGreater(checked, 0)
        self.assertEqual([], unresolved)

    def test_a_target_that_escapes_the_repository_is_reported(self) -> None:
        """#69 — a path climbing past the root cannot mean anything, and it used
        to be dropped in silence: `path_from` returns None for it and the loop
        skipped None. The message distinguishes it from a stale path, because
        the fixes differ — one is "the file moved", the other "this was never
        right"."""
        with mutated_fixture() as repo:
            page = repo / SOURCE_MAP_PAGE
            page.write_text(page.read_text().replace(PAGE_RELATIVE, ESCAPING))
            codes = self.codes_in(repo)
            self.assertIn("SOURCE_TARGET_OUTSIDE", codes)
            self.assertNotIn("SOURCE_TARGET_MISSING", codes)

    def test_an_external_reference_is_not_an_escape(self) -> None:
        """A Source map may cite a stable external reference. It also reaches
        `path_from` as None, so collapsing the two would turn every external
        citation into a defect."""
        with mutated_fixture() as repo:
            page = repo / SOURCE_MAP_PAGE
            before = page.read_text()
            after = before.replace(f"`{PAGE_RELATIVE}`", "[spec](https://example.com/spec)")
            self.assertNotEqual(before, after, "the edit did not apply; this would pass unedited")
            page.write_text(after)
            # Guard against the edit being invisible to the parser: an autolink
            # (`<https://…>`) is not matched by LINK_RE, so a test built on one
            # would assert "no diagnostics" against a Source map the validator
            # never read. Prove the entry is seen before asserting it is clean.
            self.assertIn(
                "https://example.com/spec",
                [value for value, _ in VALIDATOR.source_paths(repo.resolve(), page, after)],
            )
            self.assertEqual(set(), self.codes_in(repo))

    def test_map_links_resolve_from_the_map(self) -> None:
        with mutated_fixture() as repo:
            map_path = repo / "handbook" / "map.md"
            map_path.write_text(
                map_path.read_text().replace(
                    "(architecture/subsystems/ta-billing-engine.md)",
                    "(handbook/architecture/subsystems/ta-billing-engine.md)",
                )
            )
            self.assertIn("MAP_LINK_BROKEN", self.codes_in(repo))


class ArchitectureMapTest(unittest.TestCase):
    """An architecture-map is navigation, not a view; the exemption is by kind."""

    def map_repo(self):
        return mutated_fixture("valid-minimal")

    def add_page(self, repo: Path, kind: str, body: str) -> None:
        arch = repo / "docs" / "architecture"
        (arch / "README.md").write_text(
            f"---\ndoc-kind: {kind}\nauthority: primary\n"
            "authority-id: architecture.map.test\n---\n\n" + body,
            encoding="utf-8",
        )
        map_path = repo / "docs" / "README.md"
        map_path.write_text(
            map_path.read_text(encoding="utf-8")
            + "- [Architecture map](architecture/README.md) — role: primary; authority-id: architecture.map.test\n",
            encoding="utf-8",
        )

    def test_navigation_map_is_exempt_from_view_contracts(self) -> None:
        with self.map_repo() as repo:
            self.add_page(repo, "architecture-map", "# Map\n\n## Categories\n\n- x\n")
            codes = {item.code for item in VALIDATOR.validate(repo)[0]}
            self.assertEqual(set(), codes)

    def test_a_view_declaring_readme_name_is_still_checked(self) -> None:
        with self.map_repo() as repo:
            self.add_page(repo, "architecture-overview", "# Overview\n")
            codes = {item.code for item in VALIDATOR.validate(repo)[0]}
            self.assertIn("PAGE_NAME_PREFIX", codes)


def handbook_repo() -> Path | None:
    """The nearest ancestor that is both a repo and carries a `docs/` tree.

    A fixed `parents[N]` breaks the moment the skill is copied into
    `~/.codex/skills/…`, where the same index lands on `$HOME` and the
    validator dutifully fails on someone's home directory.
    """
    for parent in Path(__file__).resolve().parents:
        if (parent / ".git").exists() and (parent / "docs").is_dir():
            return parent
    return None


class CommandLineTest(unittest.TestCase):
    """Exit codes live at the CLI seam; the in-process seam cannot see them."""

    def exit_code(self, *args: str) -> int:
        return subprocess.run(
            [sys.executable, str(MODULE_PATH), *args], capture_output=True, text=True
        ).returncode

    def test_naming_fixture_exits_nonzero(self) -> None:
        self.assertNotEqual(0, self.exit_code(str(FIXTURES / NAMING)))

    def test_valid_fixture_exits_zero(self) -> None:
        self.assertEqual(0, self.exit_code(str(FIXTURES / "valid-minimal")))

    def test_external_layout_exits_zero(self) -> None:
        self.assertEqual(0, self.exit_code(str(FIXTURES / EXTERNAL)))

    def test_this_repository_stays_green(self) -> None:
        """The real handbook is the control: a naming rule that fires on
        today's pages is too strict to ship."""
        repo = handbook_repo()
        if repo is None:
            self.skipTest("no repo with a docs/ tree above this skill copy")
        self.assertEqual(0, self.exit_code(str(repo)))


class InlinedConventionsBindingTest(unittest.TestCase):
    """The validator's value domains must come from the inlined block, not a
    hardcoded copy. These assertions pin the read→use wiring so a hardcoded
    enum cannot creep back in unnoticed."""

    def test_domains_match_inlined_block(self) -> None:
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.search(
            r"<!-- BASE_RULES_START -->.*?```json\n(.*?)\n```.*?<!-- BASE_RULES_END -->",
            text, re.S,
        )
        self.assertIsNotNone(match, "BASE_RULES block missing from SKILL.md")
        core = json.loads(match.group(1))["core"]
        expected_kinds = {k for k in core["doc-kind"]["values"] if k.startswith("architecture-")}
        expected_maps = {k for k in core["doc-kind"]["values"] if k == "architecture-map"}
        self.assertEqual(expected_kinds, VALIDATOR.VALID_ARCHITECTURE_KINDS)
        self.assertEqual(expected_maps, VALIDATOR.MAP_KINDS)
        self.assertEqual(set(core["doc-kind"]["values"]), VALIDATOR.VALID_DOC_KINDS)
        self.assertEqual(set(core["authority"]["values"]), VALIDATOR.VALID_AUTHORITIES)
        rules = {r["id"]: r for r in core["naming-syntax-core"]["rules"]}
        self.assertEqual(set(rules["no-status"]["tokens"]), VALIDATOR.NAME_STATUS_TOKENS)

    def test_canary_kind_in_inline_block_is_accepted(self) -> None:
        """A fake architecture kind present in the domain must be accepted —
        the only way that happens is the validator reading the inline block."""
        text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        match = re.search(
            r"<!-- BASE_RULES_START -->.*?```json\n(.*?)\n```.*?<!-- BASE_RULES_END -->",
            text, re.S,
        )
        payload = json.loads(match.group(1))
        payload["core"]["doc-kind"]["values"].append("architecture-canary-test")
        rendered = (
            "<!-- BASE_RULES_START -->\n```json\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
            + "\n```\n<!-- BASE_RULES_END -->"
        )
        with tempfile.TemporaryDirectory() as td:
            tmp_skill = Path(td) / "skill"
            scripts = tmp_skill / "scripts"
            scripts.mkdir(parents=True)
            (tmp_skill / "SKILL.md").write_text(rendered, encoding="utf-8")
            shutil.copy(MODULE_PATH, scripts / MODULE_PATH.name)
            code = (
                "import sys; sys.path.insert(0, r'" + str(scripts) + "'); "
                "import validate_architecture_docs as v; "
                "print('CANARY_OK' if 'architecture-canary-test' in v.VALID_ARCHITECTURE_KINDS else 'CANARY_MISS')"
            )
            result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
            self.assertIn("CANARY_OK", result.stdout, result.stderr)


class GreenfieldTest(unittest.TestCase):
    """D4 — a repository with no documentation map is a legitimate cold start,
    aligned with ontology (docs_governance.py:651 returns "greenfield"; has_error
    short-circuits :1457-1459), not a MAP_MISSING ERROR. validate() must emit no
    diagnostics, carry origin "greenfield", and exit 0 at the CLI seam."""

    def test_greenfield_produces_no_diagnostics(self) -> None:
        diags, _, metadata = VALIDATOR.validate(FIXTURES / "greenfield")
        self.assertEqual([], [d.code for d in diags])
        self.assertEqual("greenfield", metadata["origin"])

    def test_greenfield_exits_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / "greenfield")],
            capture_output=True, text=True,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)


class MapLinkBrokenSeverityTest(unittest.TestCase):
    """D3 — a broken architecture map link is a local "cannot open this page"
    consequence, not a gate. It must stay a signal (the global broken-link ERROR
    belongs to ontology docs_governance.py:676), so it cannot fail the exit code."""

    def test_broken_map_link_is_signal_not_error(self) -> None:
        with mutated_fixture() as repo:
            map_path = repo / "handbook" / "map.md"
            map_path.write_text(
                map_path.read_text(encoding="utf-8").replace(
                    "(architecture/subsystems/ta-billing-engine.md)",
                    "(architecture/subsystems/does-not-exist.md)",
                ),
                encoding="utf-8",
            )
            diags = VALIDATOR.validate(repo)[0]
            broken = [d for d in diags if d.code == "MAP_LINK_BROKEN"]
            self.assertTrue(broken, "expected a MAP_LINK_BROKEN diagnostic")
            self.assertTrue(all(d.signal for d in broken), "MAP_LINK_BROKEN must be a signal")


class ArchitectureUnmappedLetThroughTest(unittest.TestCase):
    """Stage-2 let-through: a map with zero entry links but existing
    docs/architecture/ pages is no longer an ERROR here — coverage is owned by
    ontology UNMAPPED_PAGE (signal). Pins that architecture emits nothing (in
    particular no MAP_ARCHITECTURE_EMPTY) and exits 0."""

    def test_unmapped_pages_are_let_through(self) -> None:
        codes = {item.code for item in VALIDATOR.validate(FIXTURES / "architecture-unmapped")[0]}
        self.assertEqual(set(), codes)
        self.assertNotIn("MAP_ARCHITECTURE_EMPTY", codes)

    def test_unmapped_let_through_exits_zero(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / "architecture-unmapped")],
            capture_output=True, text=True,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)


class ConsistencyTest(unittest.TestCase):
    """PR-A — B\\C consistency. A concept whose code anchor no architecture page
    cites in its Source map is under-documented (CONSIST_UNDOC, signal). The C\\B
    direction needs the page-side concept convention (D5) and ships in PR-B."""

    def _diags(self, fixture: str):
        return VALIDATOR.consistency((FIXTURES / fixture).resolve(), VALIDATOR.Reader())

    def test_b_minus_c_emits_undoc_signal(self) -> None:
        undoc = [d for d in self._diags("consistency") if d.code == "CONSIST_UNDOC"]
        self.assertEqual({"dangling-edge"}, {d.path for d in undoc})
        self.assertTrue(all(d.signal for d in self._diags("consistency")))

    def test_anchored_concept_covered_by_a_page_is_not_reported(self) -> None:
        self.assertNotIn("billing-owner", {d.path for d in self._diags("consistency")})

    def test_no_concept_map_is_not_an_error(self) -> None:
        self.assertEqual([], self._diags("valid-minimal"))


class ConceptMapTest(unittest.TestCase):
    """PR-A — concept-map B: deterministic render/parse, idempotency, closed
    concept-kind vocabulary (the eight maintenance-triggers)."""

    def test_render_parse_roundtrip(self) -> None:
        cmap = CM.ConceptMap((CM.ConceptNode("a", "durable-owner", "f.rs"),), (("a", "b"),))
        self.assertEqual(cmap, CM.parse(CM.render(cmap)))

    def test_render_parse_roundtrip_with_owner_and_edges(self) -> None:
        cmap = CM.ConceptMap(
            (CM.ConceptNode("a", "durable-owner", "f.rs", "architecture.a"),
             CM.ConceptNode("b", "extension-seam", None, None)),
            (("a", "b"),),
        )
        self.assertEqual(cmap, CM.parse(CM.render(cmap)))

    def test_render_is_byte_stable_regardless_of_input_order(self) -> None:
        a = CM.ConceptNode("a", "durable-owner", None)
        z = CM.ConceptNode("z", "lifecycle-rule", None)
        self.assertEqual(CM.render(CM.ConceptMap((a, z), ())), CM.render(CM.ConceptMap((z, a), ())))

    def test_hand_edit_is_detected_as_stale(self) -> None:
        cmap = CM.ConceptMap((CM.ConceptNode("a", "durable-owner", "f.rs"),), ())
        text = CM.render(cmap)
        self.assertFalse(CM.is_stale(text, cmap))
        self.assertTrue(CM.is_stale(text.replace("durable-owner", "lifecycle-rule"), cmap))

    def test_unknown_concept_kind_is_rejected(self) -> None:
        rendered = CM.render(CM.ConceptMap((CM.ConceptNode("x", "not-a-trigger", None),), ()))
        with self.assertRaises(ValueError):
            CM.parse(rendered)

    def test_find_cycle_nodes(self) -> None:
        self.assertEqual((), CM.find_cycle_nodes((("a", "b"), ("b", "c"))))  # DAG
        self.assertEqual(("a", "b"), CM.find_cycle_nodes((("a", "b"), ("b", "a"))))  # 2-cycle
        self.assertEqual(("x",), CM.find_cycle_nodes((("x", "x"),)))  # self-loop
        self.assertEqual((), CM.find_cycle_nodes((("a", "b"), ("b", "ghost"))))  # dangling endpoint folded as vertex, no cycle


class ConsistencyOrphanTest(unittest.TestCase):
    """PR-B — C\\B: a page's `concepts:` citing an id absent from B -> ORPHAN signal
    (status echoed as context, never exempt). B\\C (PR-A) stays unchanged (join Y)."""

    def _diags(self):
        return VALIDATOR.consistency((FIXTURES / "consistency").resolve(), VALIDATOR.Reader())

    def test_orphan_claim_emits_signal(self) -> None:
        orphan = [d for d in self._diags() if d.code == "CONSIST_ORPHAN_DOC_CLAIM"]
        self.assertEqual({"docs/architecture/ta-billing.md"}, {d.path for d in orphan})
        self.assertTrue(all(d.signal for d in orphan))
        self.assertIn("ghost-router", orphan[0].message)
        self.assertIn("status:target", orphan[0].message)

    def test_declared_concept_present_in_b_is_not_orphaned(self) -> None:
        messages = " ".join(d.message for d in self._diags() if d.code == "CONSIST_ORPHAN_DOC_CLAIM")
        self.assertNotIn("billing-owner", messages)

    def test_b_c_undoc_still_holds_with_d5_present(self) -> None:
        undoc = {d.path for d in self._diags() if d.code == "CONSIST_UNDOC"}
        self.assertEqual({"dangling-edge"}, undoc)


class FormatterTest(unittest.TestCase):
    """PR-B — formatter(A): code `@concept:` markers -> closed-world, idempotent B."""

    def _repo(self, tmp: Path) -> Path:
        (tmp / "src").mkdir(parents=True)
        (tmp / "src" / "a.py").write_text("# @concept: durable-owner alpha\n", encoding="utf-8")
        (tmp / "src" / "b.rs").write_text("// @concept: effect-policy beta --anchor=src/b.rs:42\n", encoding="utf-8")
        (tmp / "docs").mkdir()  # excluded from the A-scan domain
        (tmp / "docs" / "x.py").write_text("# @concept: lifecycle-rule gamma\n", encoding="utf-8")
        return tmp

    def test_format_concepts_closed_world_and_domain(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cmap = CM.format_concepts(self._repo(Path(td)), VALIDATOR.Reader())
            by_id = {n.id: n for n in cmap.nodes}
            self.assertEqual({"alpha", "beta"}, set(by_id))  # gamma under docs/ excluded
            self.assertEqual("src/b.rs:42", by_id["beta"].anchor)
            self.assertEqual("src/a.py", by_id["alpha"].anchor)

    def test_formatter_is_idempotent_and_stable(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = self._repo(Path(td))
            r1 = CM.render(CM.format_concepts(repo, VALIDATOR.Reader()))
            r2 = CM.render(CM.format_concepts(repo, VALIDATOR.Reader()))
            self.assertEqual(r1, r2)
            self.assertFalse(CM.is_stale(r1, CM.parse(r2)))

    def test_unknown_kind_marker_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text("# @concept: not-a-trigger zeta\n", encoding="utf-8")
            self.assertEqual((), CM.format_concepts(repo, VALIDATOR.Reader()).nodes)

    def test_part_of_edges_and_owner(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text(
                "# @concept: durable-owner parent --owner=architecture.p\n"
                "# @concept: extension-seam child --owner=architecture.c --part-of=parent,dangling\n",
                encoding="utf-8",
            )
            cmap = CM.format_concepts(repo, VALIDATOR.Reader())
            by_id = {n.id: n for n in cmap.nodes}
            self.assertEqual({"parent", "child"}, set(by_id))
            self.assertEqual("architecture.p", by_id["parent"].owner)
            self.assertEqual("architecture.c", by_id["child"].owner)
            # (child, parent) kept; (child, dangling) dropped — dangling end is not a node (closed-world)
            self.assertEqual((("child", "parent"),), cmap.edges)

    def test_same_line_multiple_markers_all_captured(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text(
                "# @concept: durable-owner x --owner=architecture.x @concept: durable-owner y --part-of=x\n",
                encoding="utf-8",
            )
            cmap = CM.format_concepts(repo, VALIDATOR.Reader())
            self.assertEqual({"x", "y"}, {n.id for n in cmap.nodes})
            self.assertEqual((("y", "x"),), cmap.edges)

    def test_multiple_valid_parents_kept(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td)
            (repo / "src").mkdir()
            (repo / "src" / "a.py").write_text(
                "# @concept: durable-owner p1\n"
                "# @concept: durable-owner p2\n"
                "# @concept: durable-owner child --part-of=p1,p2\n",
                encoding="utf-8",
            )
            cmap = CM.format_concepts(repo, VALIDATOR.Reader())
            # both valid parents kept as distinct edges (set-dedup, sorted); multi-parent is supported
            self.assertEqual((("child", "p1"), ("child", "p2")), cmap.edges)


class OwnerMismatchTest(unittest.TestCase):
    """§10 — owner (code-declared ownership, an A-face fact distinct from the D2 index)
    vs the page that actually externalizes it. A concept whose --owner page does not
    declare it -> CONSIST_OWNER_MISMATCH (signal). Orthogonal to UNDOC (anchor) and
    ORPHAN (id); join Y is untouched."""

    def _diags(self):
        return VALIDATOR.consistency((FIXTURES / "consistency").resolve(), VALIDATOR.Reader())

    def test_owner_claim_not_externalized_by_page_emits_signal(self) -> None:
        mismatch = [d for d in self._diags() if d.code == "CONSIST_OWNER_MISMATCH"]
        self.assertEqual({"loose-policy"}, {d.path for d in mismatch})
        self.assertTrue(all(d.signal for d in mismatch))
        self.assertIn("architecture.subsystem.billing", mismatch[0].message)

    def test_owner_whose_page_externalizes_concept_is_not_reported(self) -> None:
        mismatch = {d.path for d in self._diags() if d.code == "CONSIST_OWNER_MISMATCH"}
        self.assertNotIn("billing-owner", mismatch)  # ta-billing declares billing-owner:implemented

    def test_all_consistency_signals_never_gate_exit(self) -> None:
        self.assertTrue(all(d.signal for d in self._diags()))


class ConceptCycleTest(unittest.TestCase):
    """§10 — edges well-formedness: a part-of graph must be a DAG; a cycle -> CONCEPT_CYCLE
    (signal, B-internal, NOT a B<->C CONSIST_* direction). Cross-owner edges are
    deliberately never reported (composition may legally cross ownership)."""

    def _cycle(self):
        return VALIDATOR.consistency((FIXTURES / "consistency-cycle").resolve(), VALIDATOR.Reader())

    def test_two_node_cycle_reports_both_nodes(self) -> None:
        cyc = [d for d in self._cycle() if d.code == "CONCEPT_CYCLE"]
        self.assertEqual({"a", "b"}, {d.path for d in cyc})
        self.assertTrue(all(d.signal for d in cyc))

    def test_cycle_fixture_isolates_the_signal(self) -> None:
        # page cites both anchors and declares both ids, so UNDOC/ORPHAN/OWNER stay empty
        self.assertEqual({"CONCEPT_CYCLE"}, {d.code for d in self._cycle()})

    def test_base_fixture_has_no_cycle(self) -> None:
        diags = VALIDATOR.consistency((FIXTURES / "consistency").resolve(), VALIDATOR.Reader())
        self.assertNotIn("CONCEPT_CYCLE", {d.code for d in diags})

    def test_each_fixture_emits_exactly_its_designed_codes(self) -> None:
        # Closure, tightened from a `codes <= allowed` upper bound (which passed even
        # when a signal silently disappeared — empty is a subset) to a per-fixture
        # EXACT set. Each fixture must emit precisely the codes it was hand-built to
        # trigger and nothing else, so a lost CONSIST_*/CONCEPT_CYCLE check, a
        # spurious extra, or an untested fifth code all turn the run red.
        expected = {
            "consistency": {"CONSIST_UNDOC", "CONSIST_ORPHAN_DOC_CLAIM", "CONSIST_OWNER_MISMATCH"},
            "consistency-cycle": {"CONCEPT_CYCLE"},
            # B present + map discoverable, yet fully consistent -> the empty set,
            # pinned as a real no-drift result (test_no_concept_map_is_not_an_error
            # covers the distinct no-B early return).
            "consistency-clean": set(),
        }
        for fixture, want in expected.items():
            diags = VALIDATOR.consistency((FIXTURES / fixture).resolve(), VALIDATOR.Reader())
            codes = {d.code for d in diags}
            self.assertEqual(want, codes, f"{fixture} emitted {codes}, expected {want}")
            # design invariant (section 4): the consistency surface is signal-only, never an error
            self.assertTrue(all(d.signal for d in diags), f"{fixture} produced a non-signal")
        # across the three fixtures every documented code is actually reachable — a
        # dropped producer cannot hide behind a single-fixture subset check.
        reachable = set().union(*expected.values())
        self.assertEqual(
            {"CONSIST_UNDOC", "CONSIST_ORPHAN_DOC_CLAIM", "CONSIST_OWNER_MISMATCH", "CONCEPT_CYCLE"},
            reachable,
        )


class ConceptMapArtifactPrefixTest(unittest.TestCase):
    """Glossary "`tacm-` page-prefix": the concept-map B artifact prefix is
    deliberately OUTSIDE the ta-/ba-/pa- content-page family. This pins the split so
    the declared `SKILL.md` extensions entry is not mistaken for an inert mistake —
    and so no one "fixes" the review smell by folding `tacm-` into the content-page
    naming gate, which would wrongly subject the model artifact to view rules."""

    def test_tacm_is_not_recognized_as_a_content_page_prefix(self) -> None:
        # A `tacm-` name must be rejected by the content-page naming rule — exactly
        # why the B artifact is never published as a map content page. The control
        # (a real content prefix) proves the gate is wired, not vacuously empty.
        self.assertIn(
            "PAGE_NAME_PREFIX", {code for code, _ in VALIDATOR.naming_diagnostics("tacm-map")}
        )
        self.assertNotIn(
            "PAGE_NAME_PREFIX", {code for code, _ in VALIDATOR.naming_diagnostics("ta-map")}
        )

    def test_the_artifact_is_consumed_by_consistency_not_the_naming_gate(self) -> None:
        # In the shipped fixture `tacm-map.md` is NOT a map entry, so validate() never
        # routes it through the content-page naming gate, while consistency() consumes
        # it via CONCEPT_MAP_FILE. Both halves of the boundary: artifact reached,
        # content gate not applied.
        rel = VALIDATOR.CONCEPT_MAP_FILE  # docs/architecture/tacm-map.md
        self.assertTrue(rel.endswith("tacm-map.md"))
        naming_paths = {
            d.path
            for d in VALIDATOR.validate(FIXTURES / "consistency")[0]
            if d.code.startswith("PAGE_NAME")
        }
        self.assertNotIn(rel, naming_paths)  # never naming-checked as a content page
        codes = {
            d.code
            for d in VALIDATOR.consistency((FIXTURES / "consistency").resolve(), VALIDATOR.Reader())
        }
        self.assertIn("CONSIST_UNDOC", codes)  # the B artifact was parsed -> reached by its path


class ConceptMapMalformedTest(unittest.TestCase):
    """Guard (zj-tdd): an unparseable concept-map B — unclosed fence, absent block,
    or invalid JSON, all of which collapse to one `parse` ValueError — must degrade
    to a clean signal, never crash `--consistency` with an unhandled traceback. The
    malformed code is an input-integrity precondition, mutually exclusive with the
    four drift signals (none of them is computable without a parsed B)."""

    def _diags(self):
        return VALIDATOR.consistency((FIXTURES / "consistency-malformed").resolve(), VALIDATOR.Reader())

    def test_malformed_b_returns_a_signal_instead_of_raising(self) -> None:
        codes = {d.code for d in self._diags()}  # must not raise
        self.assertEqual({"CONCEPT_MAP_MALFORMED"}, codes)
        self.assertTrue(all(d.signal for d in self._diags()))

    def test_malformed_b_leaks_no_drift_signal(self) -> None:
        drift = {"CONSIST_UNDOC", "CONSIST_ORPHAN_DOC_CLAIM", "CONSIST_OWNER_MISMATCH", "CONCEPT_CYCLE"}
        self.assertEqual(set(), drift & {d.code for d in self._diags()})

    def test_malformed_b_does_not_gate_the_cli_exit(self) -> None:
        # the fixture's content page is fully valid, so a non-zero exit can only
        # come from the B guard — proving the crash is gone and it stays advisory
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / "consistency-malformed"), "--consistency"],
            capture_output=True, text=True,
        )
        self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
        self.assertIn("signal CONCEPT_MAP_MALFORMED", proc.stdout)


class FormatConceptsWriteGuardTest(unittest.TestCase):
    """Write-side counterpart to the read guard. `--format-concepts` used to
    blind-print `cm.render(cm.format_concepts(...))` and `return 0`, so a render-level
    regression (e.g. the closing fence / CONCEPT_MAP_END dropped) shipped an
    intact-looking-but-unreadable B — which the read path would then crash on. The fix
    self-verifies the block before emit (re-applies _BLOCK_RE + json.loads + parse) and
    fails loudly (exit 1, no partial stdout) when it is not intact. The input side is
    deliberately not the seam: format_concepts drops unknown kinds, so only a regression
    can produce a bad block, and these tests drive one via a render patch."""

    def _patch_render_to_drop_close(self):
        """Return (restore, corrupt): `corrupt` reproduces the render regression where
        the block keeps its opening ```json fence but loses the closing fence +
        CONCEPT_MAP_END marker. It closes over the real `render` so patching does not
        recurse, and exactly mirrors the END-dropped case the read guard also rejects."""
        orig = CM.render

        def corrupt(cmap: "CM.ConceptMap") -> str:
            return orig(cmap).replace("\n```\n<!-- CONCEPT_MAP_END -->", "\n")

        return orig, corrupt

    def test_render_verified_accepts_a_well_formed_block(self) -> None:
        cmap = CM.ConceptMap((CM.ConceptNode("a", "durable-owner", "f.rs", "x.y"),), (("a", "b"),))
        block = CM.render_verified(cmap)
        self.assertIsNotNone(CM._BLOCK_RE.search(block))  # readable by the reader contract
        self.assertEqual(cmap, CM.parse(block))

    def test_render_verified_rejects_a_corrupt_render(self) -> None:
        cmap = CM.ConceptMap((CM.ConceptNode("a", "durable-owner", "f.rs"),), ())
        orig, corrupt = self._patch_render_to_drop_close()
        CM.render = corrupt
        try:
            with self.assertRaises(ValueError):
                CM.render_verified(cmap)  # must fail before the block is emitted
        finally:
            CM.render = orig

    def test_format_concepts_cli_fails_loud_on_corrupt_render(self) -> None:
        # seam: the public --format-concepts path, run in-process so a render patch
        # reaches it; the old blind version printed a block and exited 0 (fake green).
        repo = FIXTURES / "consistency"  # has src/billing/engine.rs with @concept markers
        orig, corrupt = self._patch_render_to_drop_close()
        CM.render = corrupt
        stdout = io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout):
                rc = VALIDATOR.format_concepts_cli(repo)
        finally:
            CM.render = orig
        self.assertNotEqual(0, rc, "a corrupt render must not exit 0")
        self.assertNotIn("CONCEPT_MAP_START", stdout.getvalue())  # no partial block shipped

    def test_format_concepts_cli_emits_a_verified_block(self) -> None:
        # positive CLI control: untouched render -> exit 0 and a closed, parseable block
        proc = subprocess.run(
            [sys.executable, str(MODULE_PATH), str(FIXTURES / "consistency"), "--format-concepts"],
            capture_output=True, text=True,
        )
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertIn("CONCEPT_MAP_START", proc.stdout)
        self.assertIsNotNone(CM._BLOCK_RE.search(proc.stdout))  # what CI will store is readable


if __name__ == "__main__":
    unittest.main()
