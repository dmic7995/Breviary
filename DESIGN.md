---
world: horarium
replaces: candlelit-vellum (agy, 2026)
mode: read
seed: seed:7303c1a88975ec43
reference: Calibre 370 (glass controls, gliding lens, spring press, enamel dial)
---

# Breviarium Romanum — Horarium

The site is a reader for the 1942 Roman Breviary. Its frame is the cloister's dial of Hours; its column is the printed page in red and black. The frame shows where the Church's day stands and which Hour is due; the column is calm, large and faithful to the book.

## 1. World

- **Horarium dial.** A half-dial on the horizon with the eight Hours as enamel discs, Matins to Compline, marked by their initials (M L P T S N V C, all distinct). A double rule in rubric red frames the dial, echoing the double-ruled border of the printed page. Chapter ticks sit between the Hours. Inside, a sub-dial holds the open Hour's Latin name.
- **Sun and moon.** When today is open, a sun bead (gold) or a crescent moon (18:00–06:00) rides an inner track at the present time. A gnomon shadow runs to it, and a red arc shows how much of the day has passed. Bead times: Matins 04:00, Lauds 06:00, Prime 07:00, Terce 09:00, Sext 12:00, None 15:00, Vespers 17:30, Compline 20:30.
- **Stations.** The open Hour carries the glass lens and a red initial. A prayed Hour fills with ink: the disc floods from its centre and the ink then ripples outward. The Hour due now has a small red point above it.
- **The page.** Each Hour opens under a red double rule, with a small cross, the Latin title in spaced red capitals (AD PRIMAM) and an English line beneath. Parts (Incipit, Hymnus, Psalmi, Capitulum, Oratio) are headed in red small capitals. There are no cards and no side bars.

## 2. Colors

| Token | Dies (limestone, day) | Nox (slate, night) |
|---|---|---|
| --ground | #efe9dd | #121418 |
| --ink | #1d1a16 | #e9e3d5 |
| --ink-2 | #463f36 | #c3bba9 |
| --mute | #675f53 | #9a917f |
| --rubric | #a3271d | #e47b6d |
| --rule | #d6ccb9 | #2b2e35 |
| enamel face | #fbf8f1 → #e9e1d0 | #1f2229 → #121419 |

- **Grounds.** Auto follows the system setting. Day and Night can be set in the settings sheet and are stored as `brv-ground`. The ground is chosen before first paint.
- **Night sky.** Under Nox, faint seeded stars show in the dial and a few twinkle slowly.
- **Contrast.** Body and rubrics pass WCAG 2.2 AA on both grounds. `prefers-contrast: more` darkens the secondary text and the rules.
- **Liturgical colour.** It shows as a dot beside the day's line (white, red, green, violet, rose, black). The calendar's `purple` maps to violet.

## 3. Typography

| Role | Face | Use |
|---|---|---|
| Frame | Bodoni Moda | Title, dial, Hour openers, part heads. The modern roman of 20th-century Roman breviaries; Calibre's display face |
| Column | Source Serif 4 | Reading text, with optical sizing; default 19px on phones and 20px from 700px; adjustable 16–25px (`brv-size`) |
| Interface | Inter | Controls and secondary lines (Calibre's UI face) |

- **Fonts.** All self-hosted in `docs/assets/fonts` under the SIL Open Font License, declared in `docs/fonts.css`.
- **Latin.** Set `lang="la"` with `font-feature-settings: "locl" 0` so u stays u, as printed. The interface is `lang="en"`.
- **Marks.** ℣ ℟ are red; mediant asterisks are red; rubrics are red italic; *Ant.* is red small caps.
- **Hymns.** Set in stanzas; the hymn and the Marian antiphon open with a three-line rubricated initial.
- **Psalms.** Each verse hangs at 1.1em; every psalm closes with the full Gloria Patri.

## 4. Components

- **Bar.** 56px plus the safe area: seal, title and settings. Once the dial scrolls away, the title gives way to a running head in red italic (Hour and feast), as in the printed book. A 2px red line under the bar shows progress through the Hour.
- **Column.** Measure 34em. From 1100px a margin index of the Hour's parts sits on the left and follows the reading.
- **Finis.** After the Hour: a double-rule ornament, *Mark ⟨Hour⟩ as prayed* (stored on this device as `brv-prayed`) and *Next: ⟨Hour⟩*. Scanned propers, the Ordinary pages and the Divinum Officium outline sit in quiet disclosures below.
- **Settings sheet.** A popover, not a modal: a bottom sheet on phones and an anchored panel from 700px. It holds the ground, text size, the Office or front-matter view, Choir focus and Print.
- **Front matter.** Set as the book's index (titles, Latin titles, page ranges), with search inside each section. The dial steps aside there.

## 5. Motion

- **Curves.** `--ease-out` cubic-bezier(.16,1,.3,1) for settling, `--ease-spring` cubic-bezier(.34,1.4,.64,1) for presses and the lens, and `--ease-glide` cubic-bezier(.32,.72,0,1) for the bar and sheet.
- **The authored moment.** Opening another Hour: the lens glides to the station on a spring, the centre name settles, and the page turns softly (View Transition: the old text lifts and blurs, the new rises from 14px).
- **On load.** The double frame and the day arc draw themselves.
- **Changing day.** The date rolls in the direction of travel, and the feast title cross-fades.
- **Changing ground.** The new ground opens as a circle from the control that was tapped.
- **Reduced motion.** `prefers-reduced-motion` removes all of it. `prefers-reduced-transparency` replaces the glass with solid grounds.

## 6. Behaviour

- **Opening.** The site opens on today, clamped to the data range, at the Hour due now. The URL hash keeps the date and Hour (`#2026-12-28/Prime`).
- **Keys.** ← → change the day, 1–8 open an Hour, P marks it prayed, F toggles Choir focus, Esc leaves focus.
- **Choir focus.** It hides the dial, margin and colophon. The bar slides away and returns when you scroll up.
- **Print.** Prints the Hour alone in red and black.

## 7. Known data issues (not design)

`docs/data/calendar.json` mislabels several days in this range: Christmas Day appears as a feria, 22–24 December as white "Proprium De Tempore" ferias, 20 December (a Sunday) as the Vigil of St Thomas, and 28–29 December as ferias. The design shows whatever the calendar says; fix the data in `tools/` separately.
