# Breviary — 1942 Roman Breviary (Pre-1955)

Digitized corpus, column-de-interleaved Markdown & `< 400 KB` JSON shards, Pre-1955 Canonical Hour skeletons (`ordinary/` + `propers/`), and `ordotools` daily office assembler.

## Structure
- `hours/<Hour>/ordinary/` — Fixed skeleton for each of the 8 Canonical Hours (`Matins`, `Lauds`, `Prime`, `Terce`, `Sext`, `None`, `Vespers`, `Compline`) with `[[...]]` variable slots.
- `hours/<Hour>/propers/` — Indexed variable daily/seasonal propers (`propers-index.json`) for `ordotools` calendar assembly.
- `volumes/` — Digitized, column-de-interleaved, post-OCR-repaired Markdown for `pars-hiemalis`, `pars-verna`, `pars-aestiva`, `pars-autumnalis`.
- `data/content/` — Sharded `< 400 KB` JSON pages categorized by liturgical hour and division.
- `data/recertification/` — Verification & language-continuity audit (`manifest.json`, `scan_report.json`).
- `tools/` — Extraction (`extract_breviary.swift`), repair/categorization (`repair_and_categorize.py`), skeleton builder (`build_hour_skeletons.py`), verifier (`verify_breviary.py`), and `ordotools` assembler (`assemble_office.py`).
