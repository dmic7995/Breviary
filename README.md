# Breviarium Romanum (1942) — Pre-1955 Roman Breviary

[![OCR 1942 Gate](https://github.com/dmic7995/Breviary/actions/workflows/ocr-1942-gate.yml/badge.svg)](https://github.com/dmic7995/Breviary/actions/workflows/ocr-1942-gate.yml)
[![Calendar Coverage](https://github.com/dmic7995/Breviary/actions/workflows/calendar-coverage.yml/badge.svg)](https://github.com/dmic7995/Breviary/actions/workflows/calendar-coverage.yml)
![Corpus Pages](https://img.shields.io/badge/1942%20Scans-5%2C375%20%2F%205%2C375%20pages-8b2635)
![Serial IDs](https://img.shields.io/badge/BRV--1942%20IDs-1%2C018%20unique%20%C2%B7%200%20collisions-2f5d50)
![Calendar Coverage](https://img.shields.io/badge/Ordotools%202025--2030-2%2C191%20%2F%202%2C191%20days%20(100%25)-3b5998)

A complete, scan-native digitization and modular liturgical assembly engine for the **1942 *Breviarium Romanum*** (*Divino Afflatu*, pre-1955 rubrics), paired with a static dual-edition web reader (**1942 Scanned** · **1954 Divinum Officium Reference** · **Side-by-Side Compare**), an `ordotools`-driven calendar engine, and a deterministic **1,018-ID `BRV-1942` serial architecture** linking every day of the liturgical year to its exact Hour skeletons, Office Profiles, and scanned book pages.

> **Source Integrity Principle:** The 1942 edition is assembled directly from the 5,375 digitized pages of the four 1942 *Breviarium Romanum* volumes (with bound-in post-1942 supplements and inserts explicitly tagged). Divinum Officium (1954) is never silently substituted into the 1942 text; it is kept strictly as a selectable comparison edition and structural side reference.

---

## Table of Contents

- [At a Glance](#at-a-glance)
- [The `BRV-1942` Serial ID System](#the-brv-1942-serial-id-system)
  - [6 Self-Sorting Namespaces](#6-self-sorting-namespaces)
  - [Detailed Taxonomy Reference (Expandable)](#detailed-taxonomy-reference)
- [Modular Office Profiles & Per-Hour Slot Combinations](#modular-office-profiles--per-hour-slot-combinations)
- [How Every Calendar Day Networks to Its IDs & Scans](#how-every-calendar-day-networks-to-its-ids--scans)
  - [End-to-End Resolution Architecture](#end-to-end-resolution-architecture)
  - [5-Step Daily Resolution Flow](#5-step-daily-resolution-flow)
  - [Concrete Walkthrough: Regular Weekday Double vs. Holy Week Tenebræ](#concrete-walkthrough-regular-weekday-double-vs-holy-week-tenebræ)
- [1942 Scan Digitization & Audit Metrics](#1942-scan-digitization--audit-metrics)
- [Dual-Edition Web Reader & Proofing Workbench](#dual-edition-web-reader--proofing-workbench)
- [Repository Layout](#repository-layout)
- [Installation](#installation)
- [Usage & Pipeline Commands](#usage--pipeline-commands)
- [Contributing](#contributing)
- [License & Provenance](#license--provenance)

---

## At a Glance

| Pillar | What It Provides | Authoritative Location |
|---|---|---|
| **1942 Scanned Corpus** | All 4 volumes (*Hiemalis, Verna, Aestiva, Autumnalis*), 5,375 / 5,375 pages, de-interleaved, OCR-repaired, and structured by liturgical division | [`corpus_1942/`](corpus_1942/index.json) |
| **`BRV-1942` Serial Registry** | 1,018 globally unique, self-sorting serial IDs across Hours, Office Profiles, Psalter, Tempora, Sancti, Commune, and Supplements | [`corpus_1942/registry/`](corpus_1942/registry/REGISTRY.md) · [`docs/data/registry/`](docs/data/registry/index.json) |
| **Calendar Authority** | 6 full liturgical years (`2025`–`2030`, 2,191 days) computed by `ordotools` under pre-1955 *Divino Afflatu* rubrics with `DA`/`RG` citations | [`docs/data/calendar/`](docs/data/calendar/index.json) |
| **Dual-Edition Horarium Site** | Static GitHub Pages reader (`1942` / `1954` / `Compare`), mechanical Horarium dial with live moonphase, 24,000-point WebGL2 emblems, and OCR proofing workbench | [`docs/index.html`](docs/index.html) · [`docs/proofing.html`](docs/proofing.html) |

---

## The `BRV-1942` Serial ID System

Every structural slot, Office Profile, Psalter block, Temporal day, Sanctoral feast, Common class, and bound-in Supplement is addressed by a single canonical serial grammar:

```text
BRV-1942-<DOMAIN><SUBGROUP>-<COORDINATE>[.<SUBSLOT>]
```

Rather than arbitrary auto-incrementing database keys, **every coordinate encodes liturgical order directly**, so IDs sort chronologically/liturgically by string comparison, remain permanently stable when new commemorations or supplements are added, and can be decoded at a glance.

### 6 Self-Sorting Namespaces

| Namespace | Pattern | Count | Coordinate Meaning | Example Serial ID | Registry File |
|---|---|---:|---|---|---|
| **Hours & Slots** (`H`) | `BRV-1942-H<00..08>-<NNN>[.<NN>]` | **9 Hours · 131 slots/subslots** | `H00`=Ante/Post, `H01`=Matins … `H08`=Compline; steps of `10` (`010, 020…`) in recitation order; `x5` slots (`035, 045, 065, 075, 085, 095, 105`) for macroscopic overrides; `.01..07` for sub-parts (Nocturn lessons, 5 psalms, Prime chapter) | `BRV-1942-H01-060.05`<br>*(Matins → Noct. I → Lectio I & Resp. I)* | [`hours_skeleton.json`](corpus_1942/registry/hours_skeleton.json) |
| **Office Profiles** (`PRF`) | `BRV-1942-PRF-<000..014>[E\|P]` | **17 profiles** *(5 macroscopic overrides)* | `000`=Baseline (weekday Double); `001..009, 012, 013`=modular cycling; `010, 010P, 011, 012E, 014`=structural overrides | `BRV-1942-PRF-011`<br>*(Sacrum Triduum / Tenebræ)* | [`office_profiles.json`](corpus_1942/registry/office_profiles.json) |
| **Weekly Psalter** (`P`) | `BRV-1942-P<01..07>-H<01..08>` | **56 blocks** *(7 days × 8 Hours)* | `P01`=Dominica, `P02`=Feria II … `P07`=Sabbato paired with Hour code `H01..H08` | `BRV-1942-P04-H02`<br>*(Feria IV Lauds Psalter)* | [`psalterium_registry.json`](corpus_1942/registry/psalterium_registry.json) |
| **Temporal Propers** (`T`) | `BRV-1942-T<01..07>-<WWD>` | **487 canonical days** | Season `T01`–`T07` + week/cluster `WW` + day digit (`0`=Sun, `2..7`=Mon–Sat, `8`=Vigil); `T07-420..467`=Resumed Epiphany weeks; `T07-901..920`=Sept Ember / Christ King / Sat B.M.V. | `BRV-1942-T05-065`<br>*(Lent/Passion → Wk 6 → Feria V = Maundy Thursday)* | [`tempora_propers.json`](corpus_1942/registry/tempora_propers.json) |
| **Sanctoral Propers** (`S`) | `BRV-1942-S<01..12>-<DD><N>` | **296 entries** | Calendar-encoded: `S01..S12`=Jan–Dec, `DD`=`01..31`, `N`=`0` primary feast (`1..9` secondary/octave on the same date) | `BRV-1942-S11-300`<br>*(Nov 30, primary: S. Andreæ Apostoli)* | [`sancti_propers.json`](corpus_1942/registry/sancti_propers.json) |
| **Commune & Supplements** (`C` / `SUP`) | `BRV-1942-C<01..12>` & `SUP-<001..003>` | **12 Commons + 3 Supplements** | `C01`=Apostles … `C09`=B.M.V. … `C12`=Other; `SUP-001` Assumption 1950, `SUP-002` Immaculate Heart, `SUP-003` Queenship 1954 | `BRV-1942-C04`<br>*(Commune Confessoris Pontificis)* | [`commune_registry.json`](corpus_1942/registry/commune_registry.json) |

### Detailed Taxonomy Reference

<details>
<summary><strong>1. Per-Hour Skeleton Ranges (<code>H00</code>–<code>H08</code>) & 1942 Ordinarium Pages</strong></summary>

| Serial ID | Hour | Latin Title | 1942 Ordinarium Source | Baseline Slot Count | Skeleton File |
|---|---|---|---|---:|---|
| `BRV-1942-H00` | Ante & Post | *Orationes ante et post Divinum Officium* | *Pars Hiemalis*, pp. 2, 33–34 | 2 | [`hours_skeleton.json`](corpus_1942/registry/hours_skeleton.json) |
| `BRV-1942-H01` | Matins | *Ad Matutinum* | *Pars Hiemalis*, pp. 3–9 | 9 (+21 Nocturn subslots) | [`hours/Matins/ordinary/00-skeleton.md`](hours/Matins/ordinary/00-skeleton.md) |
| `BRV-1942-H02` | Lauds | *Ad Laudes* | *Pars Hiemalis*, pp. 10–13 | 9 (+5 Psalm subslots) | [`hours/Lauds/ordinary/00-skeleton.md`](hours/Lauds/ordinary/00-skeleton.md) |
| `BRV-1942-H03` | Prime | *Ad Primam* | *Pars Hiemalis*, pp. 14–19 | 11 (expanded subslots) | [`hours/Prime/ordinary/00-skeleton.md`](hours/Prime/ordinary/00-skeleton.md) |
| `BRV-1942-H04` | Terce | *Ad Tertiam* | *Pars Hiemalis*, pp. 20–21 | 7 | [`hours/Terce/ordinary/00-skeleton.md`](hours/Terce/ordinary/00-skeleton.md) |
| `BRV-1942-H05` | Sext | *Ad Sextam* | *Pars Hiemalis*, pp. 22–23 | 7 | [`hours/Sext/ordinary/00-skeleton.md`](hours/Sext/ordinary/00-skeleton.md) |
| `BRV-1942-H06` | None | *Ad Nonam* | *Pars Hiemalis*, pp. 24–25 | 7 | [`hours/None/ordinary/00-skeleton.md`](hours/None/ordinary/00-skeleton.md) |
| `BRV-1942-H07` | Vespers | *Ad Vesperas* (I & II) | *Pars Hiemalis*, pp. 26–29 | 9 (+5 Psalm subslots) | [`hours/Vespers/ordinary/00-skeleton.md`](hours/Vespers/ordinary/00-skeleton.md) |
| `BRV-1942-H08` | Compline | *Ad Completorium* | *Pars Hiemalis*, pp. 30–32 | 12 | [`hours/Compline/ordinary/00-skeleton.md`](hours/Compline/ordinary/00-skeleton.md) |

Special override-only slot IDs (`mutability: "override_only"`) sit cleanly between baseline numbers: `H01-085` (*Líbera me* Defunctorum), `H02-035` / `H03-045` / `H04..06-045` / `H07-035` / `H08-075` (*Hæc dies* Easter Octave), `H02-085` / `H03-075` / `H04..06-065` / `H07-085` / `H08-105` (*Christus factus est + Miserére + Réspice* Tenebræ), and `H02-095` / `H07-095` (*De profúndis / Lauda ánima / Requiéscant* All Souls).

</details>

<details>
<summary><strong>2. Temporal Seasonal Divisions (<code>T01</code>–<code>T07</code>, 487 Canonical Entries)</strong></summary>

| Season Code | Latin Season | Canonical Entries | Coordinate Layout |
|---|---|---:|---|
| `T01` | *Tempus Adventus* | 32 | `010..047` Weeks I–IV (incl. Dec Ember Days `034/036/037`), `048` Vigilia Nativitatis |
| `T02` | *Tempus Nativitatis* | 15 | `010` Nativitas, `011..027` Octave & Dominica infra Oct., `030` Circumcisio, `040` SS. Nominis Jesu, `050` Vig. Epiphaniæ |
| `T03` | *Tempus post Epiphaniam* | 53 | `001..008` Epiphany & Octave, `010..011` Dom. I & Holy Family, `020..067` Weeks II–VI post Epiphaniam |
| `T04` | *Tempus Septuagesimæ* | 21 | `010..017` Septuagesima, `020..027` Sexagesima, `030..037` Quinquagesima (`034` Ash Wednesday – `037` Sat) |
| `T05` | *Tempus Quadragesimæ et Passionis* | 28 | `002..007` Lenten ferial template, `010..047` Weeks I–IV (incl. Lent Ember Days), `050..057` Passion Week (`056` Seven Sorrows), `060..067` Holy Week (`065..067` Sacrum Triduum) |
| `T06` | *Tempus Paschale* | 72 | `001..007` Easter & Octave (*in Albis*), `010..047` Weeks I–IV (incl. Solemnity of St. Joseph & Octave), `050..067` Rogations, Ascension & Octave, Vigil of Pentecost |
| `T07` | *Tempus Pentecostes et post Pentecosten* | 266 | `001..007` Pentecost & Octave, `010` Trinity, `015` Corpus Christi, `026` Sacred Heart, `030..297` Weeks III–Last, `420..467` Resumed Epiphany weeks, `901..903` Sept Ember Days, `910` Christ the King, `920` *S. Maria in Sabbato* |

</details>

<details>
<summary><strong>3. Sanctoral Monthly Encoding (<code>S01</code>–<code>S12</code>, 296 Entries) & Edition Discrepancies</strong></summary>

Every fixed-date feast across the union of `ordotools` (2025–2030 + `roman.yaml`) and all 252 scanned dates in `corpus_1942/Sancti/` receives `BRV-1942-S<MM>-<DD><N>`:
- **273** entries confirmed directly in the 1942 main printing (`confirmed_1942`)
- **20** minor/inline feasts assembled via their linked `commune_serial_id` (`commune_or_inline`)
- **4 explicitly flagged post-1942 / supplement distinctions** (never silently conflated):
  1. `08-15` *Assumption of the B.V.M.* (`BRV-1942-S08-150` + `BRV-1942-SUP-001`): 1942 main printing Office preserved alongside the bound-in 1950 Supplement (*Pars Aestiva* PDF pp. 975–997).
  2. `08-22` *Immaculate Heart of Mary* (`BRV-1942-S08-220` + `BRV-1942-SUP-002`): bound-in post-1942 Supplement (*Pars Aestiva* PDF pp. 1022–1028).
  3. `05-31` / `06-05` *Queenship of the B.V.M.* (`BRV-1942-S05-310` + `BRV-1942-SUP-003`): 98 digitized bound-in printout pages (*Pars Verna* PDF pp. 1051–1104 & *Pars Aestiva* PDF pp. 623–666) tagged `bound_insert`, displayed alongside the 1942 main printing's feast for the date.
  4. `09-03` *S. Pius X* (`BRV-1942-S09-030`, `post_1942_absent`): canonized in 1954; absent from the 1942 printing (which keeps the Feria on 3 September).

</details>

---

## Modular Office Profiles & Per-Hour Slot Combinations

Each of the 8 Canonical Hours starts from a **Baseline Slot-ID Combination (`BRV-1942-PRF-000`)** — modeled on a regular Double feast on a weekday (e.g. a Double on a Wednesday in September).

To keep the Office modular without distorting its macroscopic shape, **12 standard profiles** cycle cleanly by swapping only Psalter bindings, Nocturn count, Preces, Suffrage, or seasonal Doxologies (`macroscopic_change: false`). Only **5 extraordinary liturgical forms** set `macroscopic_change: true` and swap out the Hour skeleton itself:

| Profile ID | Liturgical Day / Feast Class | Macroscopic Override? | 2025–2030 Days | Modular Delta vs. Baseline (`PRF-000`) |
|---|---|---|---:|---|
| **`BRV-1942-PRF-000`** | **Baseline** — Regular Double per Annum (Weekday Scheme B) | No *(Baseline)* | 627 | Invariant reference template for all 8 Hours |
| `BRV-1942-PRF-001` | Solemn Feast (Duplex I / II cl., Scheme A) | No *(modular)* | 326 | Switches Lauds–None to `Dominica` (`P01`) psalms, Festive Vespers, Compline A |
| `BRV-1942-PRF-002` | Semidouble Feast per Annum (Scheme B) | No *(modular)* | 174 | Adds `H03-060` Dominical Preces (Prime/Compline) & Suffragium (Lauds/Vespers) |
| `BRV-1942-PRF-003` | Simple Feast & *S. Mariæ in Sabbato* | No *(modular)* | 131 | Matins 1 Nocturn (`-070, -080`), 3 Lessons + *Te Deum*; I Vespers only |
| `BRV-1942-PRF-004` | Ordinary Sunday per Annum | No *(modular)* | 127 | Scheme A + adds `H03-030.03` (*Quicúmque*) & Dominical Preces + Suffragium |
| `BRV-1942-PRF-005` | Ordinary Feria per Annum | No *(modular)* | 66 | Matins 1 Nocturn, `-090` (*Te Deum* omitted); Prime *Pacem et veritátem* |
| `BRV-1942-PRF-006` | Penitential Sunday (Advent, Sept., Lent, Passion) | No *(modular)* | 76 | `-H01-090` (no *Te Deum*), `-H03-030.03` (no *Quicúmque*), Lauds II (*Miserére*), *Laus tibi* |
| `BRV-1942-PRF-007` | Penitential Feria & Ember Day | No *(modular)* | 184 | 1 Nocturn (no *Te Deum*), Lauds II, `+Preces Feriales` at Lauds, Prime, Terce, Sext, None, Vespers |
| `BRV-1942-PRF-008` | Common & Privileged Vigil | No *(modular)* | 51 | 1 Nocturn Gospel Homily, no *Te Deum*, I Vespers of following Feast |
| `BRV-1942-PRF-009` | Paschaltide Sunday / Feria / Feast | No *(modular)* | 57 | *Te Deum* even on Ferias, *Comm. de Cruce*, Paschal Doxology/`mtv`, *Regína cæli* |
| `BRV-1942-PRF-012` | Primary Feast of Our Lord (Christmas, Ascension, Corpus Christi, etc.) | No *(modular)* | 52 | Scheme A + Proper Psalms + Seasonal Lord Doxology & Prime `mtv` |
| `BRV-1942-PRF-013` | Day Within / Octave Day (*infra Octavam*) | No *(modular)* | 205 | Suppresses Preces & Suffragium even on Semidouble rank (`DA.8.3`) |
| **`BRV-1942-PRF-010`** | **Easter Sunday & Easter Octave (*in Albis*)** | **YES** | **42** *(6×7)* | 1 Nocturn (no Matins Hymn); `+H02-035..H08-075` (*Hæc dies* replaces Chapters, Hymns & Short Resp.) |
| **`BRV-1942-PRF-010P`** | **Pentecost Sunday & Octave** | **YES** | **42** *(6×7)* | 1 Nocturn (3 Lessons); *Veni, Creátor Spíritus* replaces *Nunc Sancte* at Terce |
| **`BRV-1942-PRF-011`** | **Sacrum Triduum (Tenebræ: Thu, Fri, Sat)** | **YES** | **18** *(6×3)* | Strips openings, Invitatory, Hymns, *Glória Patri*, *Te Deum*, Chapters, Short Resp., Martyrology & Marian Antiphon; adds `H02-085..H08-105` (*Christus factus est + Miserére + Réspice*) |
| **`BRV-1942-PRF-012E`** | **Epiphany of the Lord (Jan 6)** | **YES** | **6** *(6×1)* | Matins omits `020, 030, 040, 050` — enters directly at 1st Nocturn Antiphon *Afférte* |
| **`BRV-1942-PRF-014`** | **All Souls' Day (Office of the Dead, Nov 2)** | **YES** | **7** | Strips openings, Hymns, Chapters & *Te Deum*; *Réquiem ætérnam* replaces *Glória*; adds `H01-085` (*Líbera me*) & `H02/H07-095` (*De profúndis / Lauda ánima / Requiéscant*) |

Every profile's exact per-Hour slot sequence and machine-computed `delta_vs_baseline` live in [`corpus_1942/registry/office_profiles.json`](corpus_1942/registry/office_profiles.json) and are summarized per Hour in each `hours/<Hour>/ordinary/00-skeleton.md`.

---

## How Every Calendar Day Networks to Its IDs & Scans

### End-to-End Resolution Architecture

```mermaid
flowchart TD
    CAL["Calendar Date YYYY-MM-DD<br/>docs/data/calendar/2025..2030.json<br/>(ordotools Divino Afflatu engine)"]

    CAL -->|"1. primary.id"| MAP["ordotools_id_map.json<br/>1,285 IDs → O(1) lookup"]
    CAL -->|"2. rank, season, scheme, id"| PROF["office_profiles.py / office_profiles.json<br/>Selects BRV-1942-PRF-000..014"]
    CAL -->|"3. office.psalter[Hour]"| PSALT["psalterium_registry.json<br/>BRV-1942-P01..P07-H01..H08"]

    MAP -->|"Movable / Seasonal"| TEMP["tempora_propers.json<br/>BRV-1942-T01..T07-NNN"]
    MAP -->|"Fixed Date"| SANC["sancti_propers.json<br/>BRV-1942-S01..S12-DDN"]

    PROF -->|"Active per-Hour slot sequence"| HSKEL["hours_skeleton.json<br/>BRV-1942-H00..H08-NNN"]
    SANC -->|"commune_serial_id / supplement"| COMM["commune_registry.json<br/>BRV-1942-C01..C12 · SUP-001..003"]

    HSKEL --> ASM["assemble_1942_office.py<br/>1942 Scan-Native Assembler"]
    PSALT --> ASM
    TEMP --> ASM
    SANC --> ASM
    COMM --> ASM

    SCAN["corpus_1942/ (5,375 scanned pages)<br/>Ordinarium · Psalterium · Tempora · Sancti · Commune · Supplements"] --> ASM
    ASM --> OUT["docs/data/office_1942/YYYY-MM.json<br/>Live 1942 Office with embedded BRV-1942 IDs & page citations"]
```

### 5-Step Daily Resolution Flow

For any individual calendar date `YYYY-MM-DD` (verified across all **2,191 / 2,191** days from Advent 2025 through November 2031):

1. **Calendar Winner (`ordotools`):** `docs/data/calendar/<YYYY>.json[date]` determines occurrence, concurrence, commemorations, `primary.id`, `rank_code`, `season`, `office.scheme` (`A` or `B`), `office.psalter[Hour]`, `office.compline`, `office.doxology`, and `office.mtv`.
2. **Proper Serial Resolution (`ordotools_id_map.json`):** `primary.id` maps in O(1) to one canonical Proper serial ID — either Temporal (`BRV-1942-T...`) or Sanctoral (`BRV-1942-S...`). Year-specific `ordotools` variants (such as resumed Epiphany weeks `D_Epiph_3_25..28` or `WhitSaturday` = *Sabbatum in Albis*) collapse cleanly to their single canonical ID while preserving every alias in the lookup map.
3. **Office Profile Selection (`office_profiles.py`):** `resolve_profile_for_calendar_day(day)` evaluates the day's `primary.id`, `rank_code`, `season`, and `scheme` to pick the active `BRV-1942-PRF-NNN` profile.
4. **Per-Hour Slot Expansion (`office_profiles.json` → `hours_skeleton.json`):** The profile yields the exact ordered array of `BRV-1942-Hxx-NNN` slot IDs for each of the 8 Hours (`hour_slot_sequences`), plus its `psalter_mode` and liturgical modifiers (`te_deum`, `gloria_patri`, `preces`, `suffrage`, `doxology`).
5. **1942 Scan-Corpus Binding (`assemble_1942_office.py`):** Each Hour binds its slots directly to the four 1942 scanned layers by ID — **Ordinarium** (`H01..H08`), **Weekly Psalter** (`P01..P07-H01..H08`), **Daily Proper** (`T...` or `S...`), and **Common / Supplement** (`C01..C12` / `SUP-001..003`) — preserving exact volume, printed page, PDF page, and source provenance on every block.

### Concrete Walkthrough: Regular Weekday Double vs. Holy Week Tenebræ

| Resolution Step | Regular Weekday Double (`2027-09-22`, Wed · *S. Thomæ de Villanova*) | Holy Week Tenebræ (`2027-03-25`, Thu · *Feria V in Cœna Domini*) |
|---|---|---|
| **1. `ordotools` Input** | `id="thomaevillanova"`, `rank="d, mtv"`, `scheme="B"`, `psalter=Feria IV`, `compline=B` | `id="de_Palm_f5"`, `rank="d I cl"`, `season=Septuagesima_Quadragesima` |
| **2. Proper & Common IDs** | `BRV-1942-S09-220` + Common `BRV-1942-C04` (*Confessoris Pontificis*) | `BRV-1942-T05-065` (*day_kind: triduum*, Common: `null`) |
| **3. Active Office Profile** | **`BRV-1942-PRF-000`** (`macroscopic_override: false` — Baseline) | **`BRV-1942-PRF-011`** (`macroscopic_override: true` — Sacrum Triduum) |
| **4. Matins (`H01`) Slots** | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090` *(9 slots)* | `010 → 060 → 070 → 080` *(4 slots; strips Domine labia, Invitatory, Hymn, Gloria, Te Deum)* |
| **5. Lauds (`H02`) Slots** | `010 → 020 → 030 → 040 → 050 → 060 → 080 → 090 → 100` *(9 slots)* | `020 → 060 → 085` *(3 slots; Psalms sine Gloria → Benedictus → Christus factus est + Miserere + Respice)* |
| **6. Compline (`H08`) Slots** | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090 → 100 → 110 → 120` *(12 slots)* | `030 → 050 → 090 → 105` *(4 slots; Confiteor → Psalms → Nunc dimittis → Triduum finale)* |

---

## 1942 Scan Digitization & Audit Metrics

All four volumes of the 1942 *Breviarium Romanum* have been digitized with zero missing pages, zero empty pages, zero mixed columns, and zero remaining re-OCR regions (verified in [`data/recertification/ocr_1942_audit.json`](data/recertification/ocr_1942_audit.json)):

| Volume | Pages Scanned | Missing | Contents |
|---|---:|---:|---|
| **Pars Hiemalis** | 1,347 | 0 | Front matter & rubrics, canonical Ordinarium (pp. 2–34), Weekly Psalter (pp. 35–320), Advent–Lent, Winter Sanctoral, Commune |
| **Pars Verna** | 1,454 | 0 | Lent, Holy Week, Easter–Trinity, Spring Sanctoral + bound-in Queenship of B.M.V. insert (PDF pp. 1051–1104) |
| **Pars Aestiva** | 1,366 | 0 | Post-Pentecost Summer, Summer Sanctoral + 1950 Assumption Supplement, Immaculate Heart Supplement & Queenship insert (PDF pp. 623–666) |
| **Pars Autumnalis** | 1,208 | 0 | Post-Pentecost Autumn, Autumn Sanctoral (incl. All Souls) |
| **Total** | **5,375** | **0** | **5,247** (`1942` main printing) + **30** (`supplement`) + **98** (`bound_insert`) |

**Current OCR Quality Audit:** `clean: 1,635` · `minor (dictionary repair): 2,720` · `rubrics / front matter (no DO ref): 1,008` · `heavy misreads: 12` · `empty / near-empty: 0` · `columns mixed: 0` · `re-OCR regions: 0`.

---

## Dual-Edition Web Reader & Proofing Workbench

Hosted statically from [`docs/`](docs/index.html) (no frontend build step; WCAG 2.2 AA; `lang="la"` liturgical markup):

- **Edition Selector (`1942` · `1954` · `Compare`):** Defaults to the **1942** scan-assembled Office with per-volume page citations and `BRV-1942` serial IDs; lets you switch to **1954** (Divinum Officium reference) or inspect both side-by-side in **Compare** mode.
- **Horarium Mechanical Dial (`docs/horarium.js`):** Engine-turned guilloché dial, domed sapphire sheen, 96-tick chapter ring, live synodic moonphase complication (`29.530588853`d), limb-darkened sun, and 4 Hz (`28,800 vph`) sweep hairline.
- **24,000-Point Sculpted WebGL2 Emblems (`docs/cloud.js`, `docs/emblems.js`):** 18 seasonal/feast relief emblems rendered via closed-form spring kinematics with 3D Sobel/dome normal shading (honoring `prefers-reduced-motion`).
- **OCR Proofing Workbench ([`docs/proofing.html`](docs/proofing.html)):** Inspects flagged passages side-by-side against cropped 1942 scan images, Divinum Officium reference text, and `ordotools` vs. 1942 scan discrepancies.

---

## Repository Layout

```text
Breviary/
├── corpus_1942/                   # 100% 1942 scan-native modular corpus & registries
│   ├── index.json                 # Corpus manifest (5,375 pages)
│   ├── Ordinarium/                # Ante_Post + 8 Canonical Hours (Pars Hiemalis pp. 2–34)
│   ├── Psalterium/                # Dominica .. Sabbato subdivided by Hour
│   ├── Tempora/                   # 6 seasonal divisions across all 4 volumes
│   ├── Sancti/                    # 01.json .. 12.json (252 scanned calendar dates)
│   ├── Commune/                   # Common of Saints classes
│   ├── Supplements/               # Assumption_1950, Immaculate_Heart, Queenship_BMV_1954
│   └── registry/                  # Canonical BRV-1942 Serial ID & Office Profile registries
│       ├── index.json             # Master registry manifest (1,018 unique IDs)
│       ├── hours_skeleton.json    # H00–H08 slots & subslots (131 nodes)
│       ├── office_profiles.json   # PRF-000 baseline + 16 modular/override profiles
│       ├── psalterium_registry.json
│       ├── tempora_propers.json   # T01–T07 (487 canonical Temporal days)
│       ├── sancti_propers.json    # S01–S12 (296 Sanctoral entries)
│       ├── commune_registry.json  # C01–C12 + SUP-001..003
│       ├── ordotools_id_map.json  # O(1) resolver (1,285 ordotools IDs → BRV-1942)
│       └── REGISTRY.md            # Human-readable serial catalog
├── hours/<Hour>/ordinary/         # Per-Hour 00-skeleton.{json,md} & ordinary-texts.json
├── docs/                          # Static GitHub Pages Horarium site & data mirrors
│   ├── index.html, proofing.html, app.js, horarium.js, cloud.js, emblems.js, styles.css
│   └── data/
│       ├── calendar/              # ordotools liturgical years 2025.json .. 2030.json
│       ├── office_1942/           # Assembled 1942 scan-native shards (with BRV-1942 IDs)
│       ├── office/                # 1954 Divinum Officium reference shards
│       └── registry/              # Compact web mirrors of corpus_1942/registry/
├── data/
│   ├── front_matter/hiemalis.json # Structured front matter, rubrics & Easter reckoning tables
│   └── recertification/           # OCR audits & ordotools-vs-1942 discrepancy reports
├── tools/
│   ├── build_ordo_calendar.py     # Generates docs/data/calendar/*.json from ordotools
│   ├── audit_1942_ocr.py          # Audits 5,375 pages against DO & structural invariants
│   ├── check_front_matter.py      # Recomputes Easter reckoning & verifies front-matter tables
│   ├── stamp_assets.py            # Cache-busts JS/CSS URLs in docs/ after frontend edits
│   └── ocr1942/                   # 6-phase 1942 digitization, corpus, registry & assembly pipeline
│       ├── phase1_recover.py .. phase5_match_office.py
│       ├── build_1942_corpus.py   # Builds corpus_1942/ from Phase 2/3 OCR outputs
│       ├── office_profiles.py     # Modular PRF-000..014 slot-combination engine
│       ├── build_proper_registry.py # Generates & validates all BRV-1942 registries
│       └── assemble_1942_office.py  # Assembles docs/data/office_1942/ from scans + ordotools
├── volumes/                       # Full column-de-interleaved volume Markdown exports
├── DESIGN.md & PRODUCT.md         # Horarium visual design constitution & product spec
└── .github/workflows/             # CI gates: ocr-1942-gate.yml, calendar-coverage.yml
```

---

## Installation

Clone the repository (Python 3.8+ with `PyYAML` is required for the data/registry tools; the web reader in `docs/` needs only a static HTTP server):

```bash
git clone https://github.com/dmic7995/Breviary.git
cd Breviary
pip install pyyaml
```

*(Optional, only needed when regenerating `docs/data/calendar/` from scratch or re-running OCR from source PDFs: [`ordotools`](https://github.com/) installed or pointed via `ORDOTOOLS_ROOT`, plus Tesseract 5 with `tessdata_best/lat.traineddata` and Poppler `pdftoppm`/`pdftotext`.)*

---

## Usage & Pipeline Commands

### 1. Preview the Dual-Edition Website Locally

```bash
python3 -m http.server 8000 --directory docs
# Open http://localhost:8000/         (Horarium Reader: 1942 / 1954 / Compare)
# Open http://localhost:8000/proofing.html (1942 OCR Proofing Workbench)
```

### 2. Rebuild & Validate the `BRV-1942` Serial ID & Office Profile Registries

```bash
python3 tools/ocr1942/build_proper_registry.py
```

This regenerates `corpus_1942/registry/`, `docs/data/registry/`, and all 8 `hours/<Hour>/ordinary/00-skeleton.{json,md}` files, and asserts 0 duplicate IDs, 0 unknown slot references, and 100% calendar coverage across `2025`–`2030`.

### 3. Re-Assemble the Live 1942 Scan-Native Office Shards

```bash
python3 tools/ocr1942/assemble_1942_office.py
```

### 4. Run Verification & Integrity Checks

```bash
# Audit all 5,375 scanned pages against Divinum Officium reference
python3 tools/audit_1942_ocr.py --do sources/divinum-officium

# Verify front-matter rubrics & Easter reckoning tables
python3 tools/check_front_matter.py

# After editing any JS/CSS in docs/, stamp cache-busting versions before committing
python3 tools/stamp_assets.py
```

---

## Contributing

Contributions — especially **1942 Latin proofreading corrections** and **rubric/slot verifications** — are welcome:

1. **Reporting a 1942 text error:** Note the date, Canonical Hour, the `BRV-1942` serial ID shown in the section header (e.g. `BRV-1942-H08`, `BRV-1942-T02-014`, `BRV-1942-S11-300`), and the scanned volume/page citation — or inspect it directly in [`docs/proofing.html`](docs/proofing.html).
2. **Never silently copy 1954 text into 1942:** Corrections to the 1942 edition must reflect the actual 1942 printed scan (or be tagged `supplement` / `bound_insert` when from a bound-in supplement).
3. **Before opening a pull request:**
   - Run `python3 tools/ocr1942/build_proper_registry.py` if any Hour slot, Office Profile, or Proper mapping changed.
   - Run `python3 tools/stamp_assets.py` and `node --check docs/*.js` if any frontend JS/CSS changed.
   - Confirm both GitHub Actions gates (`ocr-1942-gate.yml` and `calendar-coverage.yml`) pass.

---

## License & Provenance

- **Liturgical Text (1942 *Breviarium Romanum*):** Historical Latin liturgical text digitized from the 1942 four-volume Roman Breviary (public domain ecclesiastical texts; bound-in 1950/1954 supplements and printouts explicitly tagged).
- **Calendar & Rubrics Engine (`ordotools`):** Calendar computations and `DA`/`RG` rubric citations are generated by `ordotools` (GPL-3.0).
- **Reference Comparison Edition (`Divinum Officium`):** The selectable 1954 comparison text and rubric translations in `sources/divinum-officium/` and `docs/data/rubrics.json` are sourced from the [Divinum Officium Project](https://github.com/DivinumOfficium/divinum-officium) (MIT License).
- **Repository Code & Assets:** Maintained by [@dmic7995](https://github.com/dmic7995); please consult the repository owner before redistributing original tooling or visual assets.
