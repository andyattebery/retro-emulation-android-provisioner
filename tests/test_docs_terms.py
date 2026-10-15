"""The docs use each core term in one sense (docs/spec.md, Terms). This test greps the docs for the phrasings
that were dropped when the terms were settled on 2026-10-14, so that they can't creep back."""

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"

# dropped phrasing -> the term that replaced it
DROPPED = {
    r"the key's place": "key path",
    r"shared setting": "setting",
    r"stored list": "stored scan",
    r"by-hand step": "instruction",
    r"auto-map": "detects the pad",
    r"the user's earlier": "the earlier project",
    r"a later plan": "a later revision",
    r"each layer\b": "each tier",
    r"system picker": "Android's folder picker",
    r"system's grant": "Android's grant table",
    r"`choices`": "`moved_by`",
    r"\.<key>\.": "<app> or <core>",
    r"systems\.<id>|^\s*<id>:": "<system>",
}


def test_the_docs_use_the_settled_terms():
    hits = []
    for path in sorted(DOCS.rglob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for dropped, replacement in DROPPED.items():
                if re.search(dropped, line, re.IGNORECASE):
                    hits.append(f"{path.relative_to(DOCS.parent)}:{number}: {dropped!r} -> {replacement}")
    assert hits == [], "\n".join(hits)
