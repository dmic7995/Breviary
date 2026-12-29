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

A third ground, **Lamp**, is warm and low in blue light for the night Office: ground #1b1611, ink #ead9bb, ink-2 #cdb995, mute #a38f71, rubric #e58e6a, rule #3a3026, enamel #2a221a → #18130d. Its stars show at 60%. On Night and Lamp the *Mark as prayed* button is a soft rubric tint rather than a bright pill. The browser's theme colour follows the ground.

- **Grounds.** Auto follows the system setting. Day, Lamp and Night can be set in the settings sheet and are stored as `brv-ground`. The ground is chosen before first paint.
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

## 5. The RCI seal

The seal of the Institutum Catholicum Romanum follows the house rule from `scan-to-classical-pdf`: full strength on the title, a faint 6–8% watermark inside the frame.

- **Asset.** One transparent cut (`docs/assets/rci-seal-640.webp`, plus a 160px copy for small sizes) is used as a CSS mask, so it takes each ground's ink colour. `rci-seal-ink.webp` is a black copy for print.
- **Corner.** The home mark in the bar, at 32px and 88% ink, top left: visible on every screen and out of the way.
- **Watermark.** Inside the dial's sub-dial, behind the Hour's Latin name: 0.56R across, 7% on Day and 8.5% on Night and Lamp. It never sits behind the prayer text on screen.
- **Device.** At the colophon, 64px at 75%, like a printer's device.
- **Print.** Full strength above the Hour's title, replacing the red cross. A centred 5.2-inch watermark at 7% repeats on every page.

## 6. Motion

- **Curves.** `--ease-out` cubic-bezier(.16,1,.3,1) for nearly everything, and `--ease-glide` cubic-bezier(.32,.72,0,1), the iOS sheet curve, for the bar and the phone sheet. Taps carry no momentum, so nothing bounces (`apple-design`). Presses respond on press: 80ms down, 160ms back.
- **Durations** (from the `review-animations` audit). Lens 420ms, page turn 180ms out and 380ms in, date roll 280ms, desktop popover 200ms from its trigger, phone sheet 500ms. Ink floods a prayed Hour over 750ms and lifts in 220ms when undone. Keyboard shortcuts change Hours and days with no animation.
- **The authored moment.** Opening another Hour: the lens glides to the station on a spring, the centre name settles, and the page turns softly (View Transition: the old text lifts and blurs, the new rises from 14px).
- **On load.** The double frame and the day arc draw themselves.
- **Changing day.** The date rolls in the direction of travel, and the feast title cross-fades.
- **Changing ground.** The new ground opens as a circle from the control that was tapped.
- **Gestures** (`gestures`, lead). Swipe the text sideways to move between Hours. It tracks the finger 1:1, rubber-bands at 20% past Matins and Compline, commits past 28% of the width or on a flick, and snaps back in 260ms. The phone sheet drags down to dismiss on distance or flick, and rubber-bands upward.
- **Reduced motion.** `prefers-reduced-motion` keeps cross-fades and colour changes and drops all movement. `prefers-reduced-transparency` replaces the glass with solid grounds.

## 7. Behaviour

- **Opening.** The site opens on today, clamped to the data range, at the Hour due now. The URL hash keeps the date and Hour (`#2026-12-28/Prime`).
- **Keys.** ← → change the day, 1–8 open an Hour, P marks it prayed, F toggles Choir focus, Esc leaves focus.
- **Choir focus.** It hides the dial, margin and colophon. The bar slides away and returns when you scroll up.
- **Print.** Prints the Hour alone in red and black, whatever ground is on screen.
- **Keep the screen awake.** An option in the sheet, using the Screen Wake Lock API, and re-acquired when you return to the page. Shown only where the browser supports it.
- **Continue where you stopped.** The reading position is saved per date and Hour (the last 24). On returning to an unprayed Hour, a quiet pill under its title offers to jump back.
- **Layout stability.** The dial reserves its height in CSS before the script runs, and the loading state holds 70vh.

## 7b. Home: the clock of the Hours (`docs/horarium.js`)

- **Opening.** The RCI seal breathes in the centre of the ground (3 s cycle, scale .965–1.02) until the data and fonts are in, for at least 1.3 s. It then fades over 1.2 s, the clock comes in from blur over 1.6 s, and the day's lines rise in turn. With reduced motion there is no breathing and the change is a plain fade.
- **Dashboard question.** "Which Hour is due, and how much of today is done?" (`dashboard-design`).
- **Dashboard layout.** One screen: the clock, then the date (‹ date ›, Today), then the office of the day by rank: the feast in Bodoni with its rank, colour and season, then each commemoration in red italic. Below them is *Pray ⟨Hour⟩*. Words are names and numbers only.
- **The clock.** The eight Hours sit evenly round a full dial: Sext at the top (noon), Vespers at the right horizon (sunset), Matins at the foot (midnight), Prime at the left horizon (sunrise). The angle maps piecewise to the time each Hour is typically prayed: Lauds 4:30, Prime 6:30, Terce 9, Sext 12, None 15, Vespers 18, Compline 21, Matins 0.
- **Rings.** The double frame and a ring of eight segments, one filled per Hour prayed. 48 chapter ticks, and a red mark at the present time when today is shown. The centre shows the Hour's Latin name, its English name with "due" or "prayed", and *n*/8. Behind the centre, the RCI seal at 5%.
- **The sky** (canvas). The zenith and horizon follow the selector's time: night, dawn, day and dusk, from the day's liturgical scheme. The sun rides with the selector by day and a crescent moon by night, on a track outside the centre words. About 170 seeded stars twinkle, and seven stylised asterisms (Cygnus, Lyra, Cassiopeia, Orion, Ursa Major, Corona, Crux) wheel about a pole, each brightest near its own hour. The words on the dial switch between dark and light ink by the sky's luminance.
- **Selector.**
  - A glass lens on the station ring, driven by a critically damped spring (ω 11 for the mouse, 22 for a finger, 7.5 at rest), so it settles without overshoot and can always be interrupted.
  - It leans into the nearest Hour within about 42% of a slot.
  - A mouse anywhere on the page steers it, and a click inside the dial opens that Hour. After 2.6 s without movement it returns to the chosen Hour.
  - A finger drags it round the dial, and on release it snaps to an Hour. A tap on a station opens that Hour.
  - Tab follows the order of the day, Matins to Compline.
  - The idle sky redraws at about 20 fps.
- **Liturgical schemes** (`data-lit`, from `ai-skills-library/docs/color-schemes.md`):

  | Liturgical colour | Scheme |
  |---|---|
  | Green | Emerald Nocturne, with Green / Bordeaux / Beige by day |
  | Red | Ruby |
  | Violet | Amethyst |
  | White | Cognac / Cabinet |
  | Rose | Ruby, softened (derived) |
  | Black | Ruby's matte black, silver (derived) |

  The day zenith colours are derived. A faint wash of the scheme's signature colour lies behind the clock.
- **Scenes.** `body[data-scene]` is loading, dash or hour. Opening an Hour pushes `#date/Hour`, and Back returns to the dial. The page turns with a View Transition: the dial lifts and blurs away as the Hour rises, and reverses on the way back. The Hour fills the screen, with a back-to-clock button and a full-screen toggle wherever the Fullscreen API exists. Escape returns to the dial.

## 8. The ordo: ordotools dictates the Office

The calendar and each day's Office come from [ordotools](https://github.com/ordotools/ordotools) (Divino Afflatu rubrics, before 1955), built by `tools/build_ordo_calendar.py` into `docs/data/calendar.json`. The liturgical year runs from Advent I 2026 to the Saturday before Advent 2027. `tools/check_ordo_calendar.py` pins known days.

- **Day header.** The feast as ordotools settles it (occurrence, concurrence), its rank written out in full, its colour, and the commemorations in red italic.
- **Ordo block.** Under each Hour's opener: what the day requires of that Hour, in Latin with an English gloss. Each line carries numbered citation pills (24px) that open the paragraph in *Additiones et Variationes* (DA) or the *Rubricae Generales* (RG), in Latin and English, with the 1942 *Pars Hiemalis* page where it was found. It is collapsible, and the choice is remembered (`brv-ordo`).
- **What the ordo changes:**
  - psalter day at Lauds, the Little Hours and Compline (scheme A: Sunday, DA Tit. I, n. 2; B: the weekday, DA Tit. I, nn. 1, 3);
  - Vespers, I or II, of which office, and with which commemorations; psalms of Saturday, Sunday, the weekday, or "de Festo" (a note, since the Proper and Common psalms are not yet in this edition);
  - the feast's own antiphons noted on festive days;
  - the Athanasian Creed after Prime's psalms;
  - Sunday or ferial Preces, given as a rubric (text not yet in this edition);
  - the Suffrage;
  - Compline of Sunday or of the weekday;
  - the seasonal hymn doxology replacing the last stanza (RG Tit. XX, nn. 4–8);
  - the changed third versicle in Prime's short responsory;
  - Prime's chapter, ferial or festal.
- **Texts.** Doxologies, versicles and the *Quicumque* are in `docs/data/office_texts.json`, from Divinum Officium (MIT).

### Coverage and correlation

- **Files.** `docs/data/calendar/<YYYY>.json` holds one liturgical year (Advent I of YYYY to the eve of the next), and `index.json` lists them with the span covered. The reader fetches only the year it needs, and the next year three weeks before the end of the current one. Links beyond the span are clamped to its last day.
- **Rolling window.** `tools/build_ordo_calendar.py` defaults to the year before the current one through four years ahead, and never drops years it built earlier.
- **Independent check.** `tools/liturgical_algorithm.py` computes the temporal cycle from first principles, with no ordotools inside. It follows the Gregorian epact computus of the 1942 *Pars Hiemalis*, "De anno et ejus partibus" (pp. 15–17), and its *Tabula Paschalis nova reformata* (pp. 20–21). It adds the 1913–1944 movable feasts in force until 1955.
- **Correlation.** `tools/correlate_calendar.py` compares that computation with ordotools day by day over 25 years. It requires 100% on Easter and the Tabula anchors and on the movable feasts, and reports Sundays and season colours. The report is in `data/recertification/calendar_correlation.md`.
- **Workflow.** `.github/workflows/calendar-coverage.yml` runs monthly: it correlates, builds, checks and opens a pull request, from a pinned ordotools commit.

### The whole Office

- **Source.** Every Hour, Matins to Compline, is set in full from Divinum Officium's own engine (`officium.pl`, MIT) under the rubrics *Divino Afflatu – 1954*: incipit, hymn with its seasonal doxology, psalms of the day with their antiphons, chapter, responsories, Preces, prayer, commemorations, Suffrage, the Martyrology at Prime, the nine lessons of Matins with absolutions and blessings, the *Te Deum*, and the conclusion to the last blessing and the final antiphon of Our Lady.
- **Build.** `tools/build_office_texts.py --do <clone>` runs the engine for each day and Hour, turns the page into typed blocks (part, rubric, ℣/℟, psalm heading, numbered verse, line, break) and keeps each repeated line once per month: `docs/data/office/<YYYY-MM>.json`, about 1.3 MB a month, about 0.3 MB over the wire. The monthly workflow keeps thirteen months ahead, from a pinned engine commit.
- **Check.** `data/recertification/office_vs_ordotools.json` compares each day's office in the engine with ordotools' calendar: 396 of 396 days agree from December 2026 to December 2027 (two differ only in spelling: Zephrini/Zephyrini, Sylvestri/Silvestri).
- **Reader.** The Ordo block stays at the head. Parts follow the engine's own divisions; Matins adds its Nocturns and the *Te Deum* to the margin index. Rubrics are small red italic; lesson titles centred red italic with the reference beneath; verse numbers sit quietly in the margin (hidden under 520px); hymn lines are set as stanzas. Only `<i>`/`<b>` with known classes survive from the shards; everything else is shown as text. Where no shard exists the Hour is assembled from the Ordinary and Psalter as before, and says so.

### The text as a breviary prints it

- **Common prayers signified:** *Pater noster…*, *Ave María…* and *Credo…*, set in italic with a red initial, never in full.
- **Repeats written once:** a versicle and response said several times in a row (the threefold *Deus in adjutorium* after the Martyrology, the doubled opening of the short responsory) appear once, with a red bracket and the count in Latin and figures (*ter*, 3×).
- **The Martyrology folds:** it is a disclosure within the Hour, open by default. The choice is remembered (`brv-mart`), and following the index to it opens it.

### The point cloud (`cloud.js`, on the GPU)

- **24,000 points** (from 340), drawn as WebGL2 point sprites on a canvas over the sky (shader-dev: stateless particles, sharp Gaussian dots). Each point carries its start offset, velocity and start time. The vertex shader evaluates the critically damped spring in closed form (ω 8.5), so nothing is stepped on the CPU per frame. The CPU re-aims the points only when the Hour or the day's emblem changes.
- **Night:** a few bright stars, many faint ones, a Milky Way band across the pole and the constellations, all wheeling with the selector. Blended additively. The constellation lines stay on the 2D sky, drawn between their nodes' evaluated positions.
- **Day:** emblems are sampled at 480 px. About 30% of the points lie on the outlines and the rest on a jittered grid inside, shuffled, so any count is an even subset.
- **Without WebGL2** (or after a lost context), one point in eight is drawn on the 2D sky from the same model.

### The point cloud, as first built (`horarium.js`)

- **Each Hour's figure:** about 340 points form a figure for each Hour. For night Hours they are that Hour's stars and constellations. For day Hours they are gilt motes streaming in seven rays from the sun's quarter of the dial. Dusk mixes the two.
- **The switch:** when the chosen Hour changes (hover, drag, tap or keyboard), every point flies to the new figure on a critically damped spring of about 0.7 s, with no overshoot. They set off in a wave outward from the chosen station. In flight each point dims to half with a short streak behind it, and it brightens as it lands. Constellation lines follow their nodes. Colours turn from starlight to gold.
- **Rules followed:** ui-motion-catalog S11, adapted to the dial. In choreograph's terms the cloud is the lead, the sky colours support it, and the centre words keep their quick swap.
- **Interruption:** a new choice mid-flight redirects the points from where they are. Dragging still wheels the figure about the pole (stars) or the centre (motes).
- **Reduced motion:** the figure changes in place, with no flight.

### The day's emblem (`emblems.js`)

- **By day the motes form an emblem.** At Prime, Terce, Sext and None the cloud gathers into the emblem of the day's saint or feast, instead of rays of light. Vespers takes half emblem and half stars. The night Hours keep their stars.
- **Drawing and sampling:** each emblem is drawn in colour on a 200 px canvas and sampled with Poisson spacing: about four in ten points on the outlines, the rest filling the shape. Each point keeps its colour, so the drops are red, the stems green and the blades steel. Pale colours deepen toward gold on a light sky so they stay visible. The emblem stays upright, and dragging wheels only the stars.
- **Choosing the emblem:** it is read from the Latin title of the day's office (ordotools), abbreviations included (ECD, PM, PpMm, VM, Abb, App, Arch), with ordinals ("Diei V") and "B. M. V." kept from passing for V(irgin) or M(artyr). A saint with two attributes shows both side by side.
  - mitre for bishops and abbots; tiara for popes; biretta for confessors; lilies for virgins and St Joseph
  - a crown dripping blood for martyrs; crossed swords for soldier saints; a sword for St Paul and St Michael; keys for St Peter
  - a book for apostles, evangelists and doctors; wings for the angels; twelve stars and a crowned M for Our Lady
  - the star for Christmastide and Epiphany; the dove for Pentecost and its octave; the triangle for Trinity; chalice and Host for Corpus Christi; the Heart for the Sacred Heart
  - the crown of thorns from Septuagesima to Passiontide; a radiant cross otherwise
- **Checked** over every feast of 2027.

### The hand (`horarium.js`)

- **The hand:** a baroque gilt hand keeps the present time (today only). It has a pierced cathedral body, a lozenge, a pair of C-scrolls, a fleur-spade tip and a ringed counterweight, with the sun (6:00 to 18:00) or a crescent moon at its boss. Hand vocabulary from `horological`.
- **The bubble:** as an Hour comes due, the spade's outline (128 points) moves point by point onto a circle around that station. It is whole within 5 minutes of the Hour and gone by 25 minutes, and it breathes gently while whole. Gilt crossfades into glass as it swells, and the neck draws back. It follows the clock, so it unfolds in real time.
- **Centre words:** they sit above and below the boss, with a halo of the sky's colour so they read over the hand.
- **The glass lens** now appears only when an Hour is chosen by hand. The canvas no longer draws a luminary.

### Filling the screen, whatever the device

- **Reading size follows the screen:** `--read-fluid: clamp(18px, 11.5px + .56vw + .62vh, 48px)`. That is about 19px on a phone, 23–24px on an iPad, 25px on a laptop, 35px at 2560 and 46px at 4K. The text-size buttons are now a step from that (−4 to +8, "Auto" at 0, stored as `brv-size-step`).
- **Reader columns:** no fixed maximum. The text column is `34 × --read` wide. The index columns and gutters grow with the window (`clamp(200px, 15vw, 360px)`), and the side padding follows the viewport.
- **Dashboard:** on tall screens (phones, iPads upright) the clock takes the width and the day sits below it. On wide screens (≥640px, aspect ≥5:4) the clock and the day sit side by side, under the date strip, and the clock fills the height (up to 1600px). Short landscape screens get a slimmer layout.
- **The clock** is a size container: its lettering and discs use `cqi`, and under 340px it keeps only the initials.
- **Big displays:** `--uiz` (1.3 at ≥1900px, 1.75 at ≥2800px) zooms the bar, the sheet, the strip, the buttons and the index, and scales the interface text in the reader, so the chrome keeps pace with the text.
- **Checked** at 390×844, 844×390, 820×1180, 1180×820, 1440×900, 2560×1440 and 3840×2160: no overflow, and the dashboard fits on every screen.

### Loading safely

- **Versioned assets:** every script and stylesheet is versioned (`?v=<hash>`, written by `tools/stamp_assets.py`) on the `<link>`/`<script>` tags and on the module imports, so a page the browser cached always loads the scripts that belong to it. **Run `python3 tools/stamp_assets.py` after changing any script or style, before committing.**
- **Older cached pages:** the clock creates the layers it needs (`.hz-hand`, `.hz-cloud`) if an older page lacks them.
- **Watchdog:** an inline script in `index.html` turns the seal into a message with **Reload** (a fresh, cache-bypassing load) and **Open anyway** if the breviary has not opened after 8 s or start-up throws.

## 9. Known data issues

Fixed: the old `calendar.json` mislabelled feasts because the builder picked raw entries without ordotools' occurrence rules. Fixed: proper psalms, antiphons, Preces and Matins are now in the whole Office (see above). Still open: an English column alongside the Latin.
