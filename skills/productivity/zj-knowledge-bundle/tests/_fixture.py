#!/usr/bin/env python3
"""Shared test fixture: a temporary EXTERNAL git repository acting as a bundle.

The design's single test seam is the four CLI actions driven via subprocess.
Each test builds a fresh bundle here, mutates it to set up one assertion theme,
then invokes a CLI action and checks observable behavior only (exit code,
stdout status, files written). No internal function calls or private state.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_DIR / "scripts"

CONFIG_NAME = ".zj-knowledge-bundle.json"
GRAPH_NAME = "opm-finished-products/graph.opm.yaml"


def git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=str(repo), capture_output=True, text=True)


class BundleFixture:
    """A throwaway external git repository with a minimal valid bundle."""

    def __init__(self, root: Path, *, init_git: bool = True):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        if init_git:
            git(self.root, "init", "-q")
            git(self.root, "config", "user.email", "test@example.org")
            git(self.root, "config", "user.name", "Test")

    # --- persisted artifacts -------------------------------------------------
    def write_config(self, *, schema_version: int = 2, topics: list[str] | None = None):
        data = {"schema_version": schema_version, "topics": topics or ["topic-a"]}
        (self.root / CONFIG_NAME).write_text(json.dumps(data), encoding="utf-8")

    def write_index(self, *, okf_version: str = "0.3"):
        (self.root / "index.md").write_text(
            f"---\nokf_version: {okf_version}\n---\n\n# Bundle index\n", encoding="utf-8"
        )

    def write_entry(
        self,
        rel: str,
        *,
        body: str = "An entry.\n",
        okf: dict | None = None,
        opm: dict | None = None,
        generated_at: str = "2026-12-12T09:00:00Z",
        verified: list | None = None,
        extra_top_field: str | None = None,
    ) -> Path:
        head: dict = {"type": "entity"}
        if okf:
            head.update(okf)
        head["generated"] = {"at": generated_at, "by": "zj-knowledge-bundle/curate"}
        if verified is not None:
            head["verified"] = verified
        if opm is not None:
            head["x-zj-opm"] = opm
        if extra_top_field:
            head[extra_top_field] = "x"
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        fm = json.dumps(head, ensure_ascii=False)
        path.write_text(f"---\n{fm}\n---\n\n{body}", encoding="utf-8")
        return path

    def write_graph(self, data: dict):
        path = self.root / GRAPH_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            import yaml  # anaconda3 python has PyYAML
        except ModuleNotFoundError:  # pragma: no cover - environment-dependent
            path.write_text(json.dumps(data), encoding="utf-8")
            return
        path.write_text(
            yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8"
        )

    def standard(self, *, kind: str = "object"):
        """Write a minimal valid bundle: config + index + experiment + one object + empty graph."""
        self.write_config()
        self.write_index()
        # S1: a valid bundle carries the meta-layer experiment declaration.
        (self.root / "experiment.yaml").write_text(
            "target: test-bundle\ncondition: deterministic-replay\nraw_ref: topic-a/entities/foo\n",
            encoding="utf-8",
        )
        self.write_entry(
            "topic-a/entities/foo.md",
            opm={"kind": kind, "id": "topic-a/entities/foo",
                 "opd_id": "topic-a/opds/root", "states": ["draft", "confirmed"]},
        )
        self.write_graph({"edges": [], "opds": [
            {"id": "topic-a/opds/root", "parent_id": None, "members": ["topic-a/entities/foo"]}
        ]})

    # --- CLI seam ------------------------------------------------------------
    def run(self, action: str, *args: str, expect_code: int | None = None):
        script = SCRIPTS / f"{action}.py"
        # Red-state guard: the CLI seam itself must exist. Without this, a
        # missing script yields exit 2 and empty stdout, which makes
        # assertNotIn(x, stdout) pass spuriously — a fake green. Every test
        # must be red before implementation (design §5.4).
        assert script.is_file(), (
            f"CLI seam {script.name} not implemented yet — this is the red state"
        )
        proc = subprocess.run(
            [sys.executable, str(script), "--repo-root", str(self.root), *args],
            capture_output=True, text=True,
        )
        if expect_code is not None:
            assert proc.returncode == expect_code, (
                f"{action} {args}: expected exit {expect_code}, got {proc.returncode}\n"
                f"stdout={proc.stdout}\nstderr={proc.stderr}"
            )
        return proc


def new_fixture(*, init_git: bool = True) -> tuple[tempfile.TemporaryDirectory, BundleFixture]:
    tmp = tempfile.TemporaryDirectory(prefix="zj-kb-")
    return tmp, BundleFixture(Path(tmp.name), init_git=init_git)
