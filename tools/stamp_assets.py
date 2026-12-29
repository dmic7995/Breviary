#!/usr/bin/env python3
"""
stamp_assets.py: give the site's scripts and styles a version, so a browser's cached page always
loads the scripts that belong to it.

GitHub Pages lets browsers keep files for a while, and iPhones keep pages longer still. Without a
version, an old cached index.html can run with newer scripts (or the reverse) and stop on the seal.
This hashes docs/*.js, styles.css and fonts.css together and writes ?v=<hash> on every reference to
them: the <link>/<script> tags in index.html and the import paths inside the modules.

Run it after changing any script or style, before committing:  python3 tools/stamp_assets.py
"""
import hashlib, re
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
ASSETS = sorted(DOCS.glob("*.js")) + [DOCS / "styles.css", DOCS / "fonts.css"]
STRIP = re.compile(r"\?v=[0-9a-f]+")

def body(p):  # content without its own version stamps, so the hash is stable
    return STRIP.sub("", p.read_text(encoding="utf-8"))

h = hashlib.sha256("".join(body(p) for p in ASSETS).encode()).hexdigest()[:10]
names = "|".join(re.escape(p.name) for p in ASSETS)
ref = re.compile(rf'(["\'](?:\./)?(?:{names}))(?:\?v=[0-9a-f]+)?(["\'])')
for p in [DOCS / "index.html", *DOCS.glob("*.js")]:
    t = p.read_text(encoding="utf-8")
    n = ref.sub(lambda m: f"{m.group(1)}?v={h}{m.group(2)}", t)
    if n != t:
        p.write_text(n, encoding="utf-8")
print(f"assets stamped v={h}")
