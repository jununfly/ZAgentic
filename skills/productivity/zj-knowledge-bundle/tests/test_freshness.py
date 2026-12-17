#!/usr/bin/env python3
"""Slice #3 (decision #22): wall-clock freshness.

`stale_after` is a duration from `generated.at`; an entry is `not-fresh` once
`generated.at + stale_after < now`. Unparseable values are not fresh; missing /
empty values stay fresh (no freshness claim made). This test drives the
`freshness()` internal function directly with an injected `now` — a deliberate
exception to the fixture's "CLI seam only" rule: wall-clock evaluation cannot
be made deterministic through CLI inputs, and decision #21/R6 forbids adding a
`--now` public flag. The seam here is the injected `now` parameter, not a CLI arg.
"""
from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))
import _core as C  # noqa: E402

NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)


def fm(generated: str | None, stale_after):
    head = {}
    if generated is not None:
        head["generated"] = {"at": generated}
    if stale_after is not None:
        head["stale_after"] = stale_after
    return head


class WallClockFreshness(unittest.TestCase):
    # #22 core: 2024 + 30d is stale by 2026.
    def test_01_expired_entry_is_not_fresh(self):
        self.assertEqual(
            C.freshness(fm("2024-01-01T00:00:00Z", "30d"), now=NOW), "not-fresh"
        )

    def test_02_within_window_is_fresh(self):
        self.assertEqual(
            C.freshness(fm("2026-12-10T00:00:00Z", "30d"), now=NOW), "fresh"
        )

    def test_03_unparseable_is_not_fresh(self):
        self.assertEqual(C.freshness(fm("2026-12-10T00:00:00Z", "nonsense"), now=NOW), "not-fresh")

    def test_04_missing_or_empty_is_fresh(self):
        for v in (None, "", []):
            self.assertEqual(C.freshness(fm("2024-01-01T00:00:00Z", v), now=NOW), "fresh")

    def test_05_stale_after_without_generated_is_not_fresh(self):
        # A freshness claim with no start point cannot be honored.
        self.assertEqual(C.freshness(fm(None, "30d"), now=NOW), "not-fresh")

    def test_06_all_duration_units(self):
        # d/w/m(h)/h all parse; m = 30 days, w = 7 days, h = hours.
        cases = [
            ("2026-12-15T00:00:00Z", "10d", "fresh"),   # -> 12-25 > 12-16
            ("2026-12-15T00:00:00Z", "2w", "fresh"),    # 14d -> 12-29 > 12-16
            ("2026-12-15T00:00:00Z", "1m", "fresh"),    # 30d -> 01-14 > 12-16
            ("2026-12-15T00:00:00Z", "1h", "not-fresh"),  # 1h -> already past
        ]
        for gen, stale, expect in cases:
            self.assertEqual(C.freshness(fm(gen, stale), now=NOW), expect, (gen, stale))

    def test_07_now_is_injectable_no_wall_clock_dependency(self):
        # Same entry flips purely by injected now — proves no hidden clock read.
        f = fm("2026-01-01T00:00:00Z", "30d")
        early = datetime(2026, 1, 10, tzinfo=timezone.utc)
        late = datetime(2026, 3, 1, tzinfo=timezone.utc)
        self.assertEqual(C.freshness(f, now=early), "fresh")
        self.assertEqual(C.freshness(f, now=late), "not-fresh")

    def test_08_default_now_is_wall_clock(self):
        # verify path calls freshness without now; an old entry must still be stale.
        self.assertEqual(C.freshness(fm("2020-01-01T00:00:00Z", "1d")), "not-fresh")


class YamlTimestampRegression(unittest.TestCase):
    """Regression (2026-12-17, zagentic-kb AINMM ingest): yaml.safe_load
    auto-converts an UNQUOTED ISO timestamp into a datetime object, but _dt()
    only accepted str and returned None — so freshness()/current_events()
    falsely reported not-fresh/unverified for every hand-written entry whose
    `at:` was unquoted (fail-closed, but a wrong verdict). The fix makes _dt
    accept datetime instances. Bidirectional: red before fix, green after."""

    UNQUOTED = (
        "---\n"
        "type: entity\n"
        "generated:\n"
        "  at: 2026-12-16T20:33:57+08:00\n"
        "stale_after: 365d\n"
        "verified:\n"
        "  - scheme: \"human:\"\n"
        "    id: human:reviewer-1\n"
        "    at: 2026-12-16T21:00:00+08:00\n"
        "---\n"
        "\n# body\n"
    )

    def test_09_unquoted_iso_timestamp_is_fresh(self):
        parsed, _ = C.parse_fm(self.UNQUOTED)
        # The YAML loader must actually be the culprit: the value came back
        # as a datetime instance, not a str (precondition of the bug).
        self.assertIsInstance(parsed["generated"]["at"], datetime)
        self.assertEqual(
            C.freshness(parsed, now=datetime(2026, 12, 17, tzinfo=timezone.utc)),
            "fresh",
        )

    def test_10_unquoted_verified_event_is_current(self):
        parsed, _ = C.parse_fm(self.UNQUOTED)
        evs = C.current_events(parsed)
        self.assertEqual(len(evs), 1, "verified event with unquoted at must stay current")

    def test_11_trust_tier_elevates_through_datetime_events(self):
        parsed, _ = C.parse_fm(self.UNQUOTED)
        self.assertEqual(C.trust_tier(parsed), "human-reviewed")

    def test_12_string_path_still_works(self):
        # The str path is untouched by the fix — quoted timestamps stay parseable.
        f = fm("2026-12-10T00:00:00Z", "365d")
        self.assertEqual(C.freshness(f, now=datetime(2026, 12, 17, tzinfo=timezone.utc)), "fresh")


if __name__ == "__main__":
    unittest.main()
