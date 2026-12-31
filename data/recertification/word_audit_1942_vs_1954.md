# Word-by-Word Audit: 1942 Breviarium Romanum (`BRV-1942`) vs. 1954 Divino Afflatu (`BRV-1954`)

- **Generated:** `2026-12-31T16:36:53Z`
- **Method:** `difflib.SequenceMatcher` word-by-word comparison against 1954 Divino Afflatu reference texts (`sources/divinum-officium/web/www/horas/Latin/Psalterium/`)
- **Policy:** Strictly comparative audit (zero silent 1954 substitution into 1942).

## Surface Layer Summary

| Layer | Prayers Audited | Zero-OCR-Error Prayers | Reference Words | OCR Corruptions | Accent Slips | Valid 1942 Diffs |
|---|---:|---:|---:|---:|---:|---:|
| `corpus_1942` | 45 | 45 | 2198 | **0** | 1 | 30 |
| `docs_hours` | 38 | 38 | 1655 | **0** | 0 | 23 |
| `office_1942` | 41 | 41 | 1984 | **0** | 0 | 24 |

- **Raw line anomalies across `corpus_1942/Ordinarium/*.json`:** `4`

## Layer: `corpus_1942`

### `BRV-1954-H00-020` — Ante_Post · Oratio post Officium: Sacrosanctae (p. 35) (`0` OCR, `1` accent)
- *[Accent]* 1954: `Vírginis` vs 1942: `Virginis`

## Layer: `docs_hours`

## Layer: `office_1942`

