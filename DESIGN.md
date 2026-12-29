# Breviary — Design Constitution

Synthesized from `Cursus` (*Rubricated Liturgical Printing*) and `Tempus` (*Candlelit Vellum* & *Mensura Parchment*): calm, smooth, uncluttered, easy on the eyes.

## Dual-Mode Palette
- **Candlelit Vellum (Dark):** Ground `#15110D`, Surface `#1E1812`, Tint `#272017`, Ink `#EFE6D5`, Muted `#AFA08B`, Dim `#7C6F5F`, Border `#3E3226`, Rubric `#E05A5D`, Gilt `#D4AE5A`, Sage `#6EB884`, Info `#71ADD6`.
- **Mensura Parchment (Light):** Ground `#F7F0DE`, Surface `#FBF7ED`, Tint `#F0E6CF`, Ink `#22190F`, Muted `#6B5D4E`, Dim `#8B7B69`, Border `#D9CBAE`, Rubric `#A11A1E`, Gilt `#866A2A`, Sage `#2B633C`, Info `#2E6B94`.

## Typography & Reading Comfort
- **Editorial Serif:** `Bitter`, `Georgia`, serif for Latin prayers, psalms, hymns, and rubrics (`64ch` max measure, `1.68` line-height).
- **UI & Tabular Numerals:** `Roboto` / system sans + `Fira Mono` (`font-variant-numeric: tabular-nums`) for dates, page numbers, and badges.

## Motion & Accessibility (`Preset A — Quiet Polish`)
- Zero artificial `setTimeout` latency; use `document.startViewTransition` with smooth WAAPI crossfade fallback (`180–220ms`, `cubic-bezier(0.22, 1, 0.36, 1)`).
- Instant pointer-down feedback (`scale(0.97)` over `100ms ease-out`, `touch-action: manipulation`).
- Honor `@media (prefers-reduced-motion: reduce)` and `@media (prefers-reduced-transparency: reduce)`.
