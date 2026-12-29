#!/usr/bin/env python3
"""The structured front matter and indices of Pars Hiemalis (data/front_matter/hiemalis.json).

Each entry is one printed page (or one table that runs over two pages: "to") made of blocks:
h heading · p paragraph · n numbered rubric · list · table · sig signatures.
"""
import json
import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "data" / "front_matter" / "hiemalis.json"


def load():
    return json.loads(SRC.read_text(encoding="utf-8"))["sections"]


def plain(blocks):
    """The text of an entry without markup, for matching and search."""
    out = []
    for b in blocks:
        if "t" in b:
            out.append((b["n"] + " " if "n" in b else "") + b["t"])
        out.extend(b.get("items", []))
        out.extend(" ".join(c for c in r if c != "^") for r in b.get("rows", []))
        if "cap" in b:
            out.append(b["cap"])
    return re.sub(r"\{[rch]:|\}", "", "\n".join(out))
