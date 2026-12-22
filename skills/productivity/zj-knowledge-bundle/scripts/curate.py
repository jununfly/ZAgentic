#!/usr/bin/env python3
"""curate — regenerate derived OPL/Mermaid renderings from structured definitions.

For every entry carrying x-zj-opm, replace its derived block with the template
output (opm-contract.md). Hand-edited renderings are overwritten, never trusted.
The graph file (edges/opds) is the authority and is not modified here.

exit 0 = success; exit 2 = runtime exception (business failure -> 2, no ERROR:).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _core as C
import graph_adj


def main():
    try:
        root = C.main_entry("curate")
        graph = C.load_graph(root)
        # P2: build adjacency once (O(E)); render_derived_fast is byte-equal to
        # C.render_derived (locked by test_graph_adj), so output is unchanged.
        adj = graph_adj.build(graph)
        count = 0
        for e in C.entries(root):
            if "x-zj-opm" not in e["fm"]:
                continue
            text = e["path"].read_text(encoding="utf-8")
            m = __import__("re").match(r"^---\n(.*?)\n---(?:\n|$)(.*)$", text, __import__("re").DOTALL)
            if not m:
                continue
            fm_text, body = m.group(1), m.group(2)
            user_body, _ = C.split_derived(body)
            # Strip hand-edited rendering artifacts from the user body: OPL
            # sentences, @@ markers and mermaid fences belong only in the
            # derived block (design §8 / opm-contract derived-rendering rule).
            cleaned = [
                line for line in user_body.splitlines()
                if not (C.OPL_LINE_RE.match(line) or "@@" in line or "```mermaid" in line)
            ]
            user_body = "\n".join(cleaned)
            derived = graph_adj.render_derived_fast(e, graph, adj)
            # strip() (not rstrip()) so leading blank lines cannot accumulate:
            # split_derived keeps the body's leading newlines, and the template
            # below already supplies exactly one blank line after the frontmatter.
            e["path"].write_text(
                f"---\n{fm_text}\n---\n\n{user_body.strip()}\n\n{derived}",
                encoding="utf-8",
            )
            count += 1
        print(f"curated: {count} entry(ies)")
        return 0
    except Exception as exc:
        print(f"curate runtime exception: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
