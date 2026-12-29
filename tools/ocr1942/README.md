# tools/ocr1942: reading the 1942 scans

The steps and gates are in `data/recertification/ocr_1942/DIGITIZATION.md`, and the results in `FINDINGS.md`. Set `OCR1942_WORK` to a scratch folder (the default is `/tmp/ocr2`); the scripts pass their intermediate pickles through it.

Run the scripts in this order:

| Script | Where | What it does |
|---|---|---|
| `extract.py`, `cols.py` | Mac (needs pdftotext) | Text layer, split per page into columns and lines → `pars-*.json` |
| `grade.py` | here | Excludes the 2011 printouts, grades pages on unknown words and word order → `colgrade.pkl`, `inserts.pkl` |
| `align.py` | here | Aligns pages with Divinum Officium's Latin, measures word accuracy, learns corrections → `align.pkl` |
| `repair_eval.py` | here | Builds the learned repair table and checks it → `repairs.pkl` |
| `locate.py` | here | Printed-page map, every unknown word by column and line → `printed.pkl`, `locs/*.csv.gz` |
| `pilot.py`, `pilot_eval.py` | here | Tesseract 5 re-read of a page range by column, red-ink detection, accuracy against alignment and hand truth |
| `build1939.py` | here | Divinum Officium Office shards under the 1939 rubrics, for the edition register |
| `prayable.py` | here | Searches each day's and Hour's parts in the 1942 text → `located_*.csv.gz` |
| `register.py` | here | Compares the 1939 and 1954 readings, day by day and part by part → `edition_register.csv` |
