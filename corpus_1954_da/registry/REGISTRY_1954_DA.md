# Breviarium Romanum (1954 Divino Afflatu) — Systematized Serial ID Skeleton & 1942 Comparative Registry

- **Generated:** `2026-12-31T15:18:46Z`
- **Source:** Divinum Officium (`sources/divinum-officium/web/www/horas/`, Divino Afflatu 1954 rubrics, MIT)
- **Total Unique `BRV-1954` Serial IDs:** `1,164` (`0` duplicates)

## 1. Namespace Summary (`BRV-1954` vs. `BRV-1942`)

| Domain | `BRV-1954` Pattern | 1954 Count | Matched to `BRV-1942` | Registry File |
|---|---|---:|---:|---|
| Hours & Ordinarium Slots | `BRV-1954-H<00..08>-<NNN>` | 9 Hours · 68 sections | 9 / 9 Hours (100%) | `hours_skeleton_1954.json` |
| Common Prayers (Reference Text) | `BRV-1954-PRY-<NNN>` | 100 prayers | Word-audit gold standard | `prayers_1954.json` |
| Temporal Propers | `BRV-1954-T<01..07>-<WWD>` | 537 files | 351 linked | `tempora_propers_1954.json` |
| Sanctoral Propers | `BRV-1954-S<01..12>-<DD><N>` | 390 files | 374 linked | `sancti_propers_1954.json` |
| Commune Sanctorum | `BRV-1954-C<01..12>` | 60 files | All 12 classes linked | `commune_propers_1954.json` |

## 2. Per-Hour Comparative Skeleton Alignment (`BRV-1954-H00..H08` ↔ `BRV-1942-H00..H08`)

> **Key Structural Finding:** CRITICAL STRUCTURAL FINDING: In BRV-1954-H08 (Completorium.txt) and BRV-1942-H08 (hours_skeleton.json), Psalms (BRV-1942-H08-050 / #Psalmi) occur IMMEDIATELY AFTER Deus in adjutorium (H08-040) and BEFORE Te lucis (H08-060). In assemble_1942_office.py, Compline's Ordinarium pages (pp. 30-34) were emitted as one block followed by Psalterium at the end; interleaving Psalterium at H08-050 aligns 1942 Compline 1-to-1 with both 1942 print rubrics and BRV-1954-H08.

### `BRV-1954-H00` — Ante_Post (`Latin/Psalterium/Common/Prayers.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H00-010` | `[Ante]` | `BRV-1942-H00-010` | Aperi, Domine, os meum |
| `BRV-1954-H00-020` | `[Post]` | `BRV-1942-H00-020` | Sacrosanctae et individuae Trinitati |

### `BRV-1954-H01` — Matins (`Ordinarium/Matutinum.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H01-010` | `#Incipit` | `BRV-1942-H01-010` | Pater, Ave, Credo; Domine labia; Deus in adjutorium |
| `BRV-1954-H01-020` | `#Invitatorium` | `BRV-1942-H01-040` | Invitatorium & Psalmus 94 |
| `BRV-1954-H01-030` | `#Hymnus` | `BRV-1942-H01-050` | Hymnus ad Matutinum |
| `BRV-1954-H01-040` | `#Psalmi cum lectionibus` | `BRV-1942-H01-060` | Nocturns I–III (Psalms, Versicles, Absolutions, Blessings, Lessons, Responsories, Te Deum) |
| `BRV-1954-H01-050` | `#Oratio` | `BRV-1942-H01-100` | Oratio & Conclusion (if separated from Lauds) |
| `BRV-1954-H01-060` | `#Conclusio` | `—` | Conclusio |

### `BRV-1954-H02` — Lauds (`Ordinarium/Laudes.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H02-010` | `#Incipit` | `BRV-1942-H02-010` | Deus in adjutorium & Alleluia / Laus tibi |
| `BRV-1954-H02-020` | `#Psalmi` | `BRV-1942-H02-020` | 5 Antiphons & Psalms / OT Canticle (Lauds I or II) |
| `BRV-1954-H02-030` | `#Capitulum Hymnus Versus` | `BRV-1942-H02-030` | Capitulum, Hymnus & Versus ad Laudes |
| `BRV-1954-H02-040` | `#Canticum: Benedictus` | `BRV-1942-H02-060` | Antiphona & Canticum Zachariæ (Benedictus) |
| `BRV-1954-H02-050` | `#Preces Feriales` | `BRV-1942-H02-070` | Preces Feriales |
| `BRV-1954-H02-060` | `#Oratio` | `BRV-1942-H02-080` | Dominus vobiscum & Oratio (Collecta) |
| `BRV-1954-H02-070` | `#Suffragium` | `BRV-1942-H02-090` | Commemorationes & Suffragium / Comm. de Cruce |
| `BRV-1954-H02-080` | `#Conclusio` | `BRV-1942-H02-100` | Dominus vobiscum, Benedicamus, Fidelium |
| `BRV-1954-H02-090` | `#Antiphona finalis` | `—` | Antiphona finalis |

### `BRV-1954-H03` — Prime (`Ordinarium/Prima.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H03-010` | `#Incipit` | `BRV-1942-H03-010` | Pater, Ave, Credo; Deus in adjutorium |
| `BRV-1954-H03-020` | `#Hymnus` | `BRV-1942-H03-020` | Jam lucis orto sidere |
| `BRV-1954-H03-030` | `#Psalmi` | `BRV-1942-H03-030` | Antiphon, Prime Psalms & Quicumque (when prescribed) |
| `BRV-1954-H03-040` | `#Capitulum Responsorium Versus` | `BRV-1942-H03-040` | Capitulum (Regi/Pacem) & Short Responsory (Christe Fili) |
| `BRV-1954-H03-050` | `#Preces Dominicales` | `BRV-1942-H03-060` | Preces Dominicales (Kyrie, Pater, Credo, Confiteor, Misereatur, Indulgentiam) |
| `BRV-1954-H03-060` | `#Preces Feriales` | `BRV-1942-H03-060` | Preces Feriales (expanded versicles + Confiteor) |
| `BRV-1954-H03-070` | `#Oratio` | `BRV-1942-H03-070` | Domine Deus omnipotens & Benedicamus |
| `BRV-1954-H03-080` | `#Martyrologium` | `BRV-1942-H03-080.01` | Martyrologium Romanum |
| `BRV-1954-H03-090` | `#Lectio brevis` | `BRV-1942-H03-080.03` | Pretiosa, Sancta Maria, Dirigere, Lectio brevis & Conclusion |
| `BRV-1954-H03-100` | `#Regula vel Lectio brevis` | `—` | Regula vel Lectio brevis |
| `BRV-1954-H03-110` | `#Conclusio` | `—` | Conclusio |
| `BRV-1954-H03-120` | `#Commemoratio defunctorum` | `—` | Commemoratio defunctorum |

### `BRV-1954-H04` — Terce (`Ordinarium/Minor.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H04-010` | `#Incipit` | `BRV-1942-H04-010` | Pater, Ave; Deus in adjutorium |
| `BRV-1954-H04-020` | `#Hymnus` | `BRV-1942-H04-020` | Hymnus ad Terce |
| `BRV-1954-H04-030` | `#Psalmi` | `BRV-1942-H04-030` | Antiphona & 3 Divisiones Psalmorum (Terce) |
| `BRV-1954-H04-040` | `#Capitulum Responsorium Versus` | `BRV-1942-H04-040` | Capitulum, Responsorium breve & Versus (Terce) |
| `BRV-1954-H04-050` | `#Preces Feriales` | `BRV-1942-H04-060` | Preces Feriales |
| `BRV-1954-H04-060` | `#Oratio` | `BRV-1942-H04-070` | Dominus vobiscum & Oratio |
| `BRV-1954-H04-070` | `#Conclusio` | `BRV-1942-H04-080` | Dominus vobiscum, Benedicamus, Fidelium |

### `BRV-1954-H05` — Sext (`Ordinarium/Minor.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H05-010` | `#Incipit` | `BRV-1942-H05-010` | Pater, Ave; Deus in adjutorium |
| `BRV-1954-H05-020` | `#Hymnus` | `BRV-1942-H05-020` | Hymnus ad Sext |
| `BRV-1954-H05-030` | `#Psalmi` | `BRV-1942-H05-030` | Antiphona & 3 Divisiones Psalmorum (Sext) |
| `BRV-1954-H05-040` | `#Capitulum Responsorium Versus` | `BRV-1942-H05-040` | Capitulum, Responsorium breve & Versus (Sext) |
| `BRV-1954-H05-050` | `#Preces Feriales` | `BRV-1942-H05-060` | Preces Feriales |
| `BRV-1954-H05-060` | `#Oratio` | `BRV-1942-H05-070` | Dominus vobiscum & Oratio |
| `BRV-1954-H05-070` | `#Conclusio` | `BRV-1942-H05-080` | Dominus vobiscum, Benedicamus, Fidelium |

### `BRV-1954-H06` — None (`Ordinarium/Minor.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H06-010` | `#Incipit` | `BRV-1942-H06-010` | Pater, Ave; Deus in adjutorium |
| `BRV-1954-H06-020` | `#Hymnus` | `BRV-1942-H06-020` | Hymnus ad None |
| `BRV-1954-H06-030` | `#Psalmi` | `BRV-1942-H06-030` | Antiphona & 3 Divisiones Psalmorum (None) |
| `BRV-1954-H06-040` | `#Capitulum Responsorium Versus` | `BRV-1942-H06-040` | Capitulum, Responsorium breve & Versus (None) |
| `BRV-1954-H06-050` | `#Preces Feriales` | `BRV-1942-H06-060` | Preces Feriales |
| `BRV-1954-H06-060` | `#Oratio` | `BRV-1942-H06-070` | Dominus vobiscum & Oratio |
| `BRV-1954-H06-070` | `#Conclusio` | `BRV-1942-H06-080` | Dominus vobiscum, Benedicamus, Fidelium |

### `BRV-1954-H07` — Vespers (`Ordinarium/Vespera.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H07-010` | `#Incipit` | `BRV-1942-H07-010` | Pater, Ave; Deus in adjutorium |
| `BRV-1954-H07-020` | `#Psalmi` | `BRV-1942-H07-020` | 5 Antiphons & Psalms ad Vesperas |
| `BRV-1954-H07-030` | `#Capitulum Hymnus Versus` | `BRV-1942-H07-030` | Capitulum, Hymnus & Versus ad Vesperas |
| `BRV-1954-H07-040` | `#Canticum: Magnificat` | `BRV-1942-H07-060` | Antiphona & Canticum B.M.V. (Magnificat) |
| `BRV-1954-H07-050` | `#Preces Feriales` | `BRV-1942-H07-070` | Preces Feriales |
| `BRV-1954-H07-060` | `#Oratio` | `BRV-1942-H07-080` | Dominus vobiscum & Oratio |
| `BRV-1954-H07-070` | `#Suffragium` | `BRV-1942-H07-090` | Commemorationes & Suffragium |
| `BRV-1954-H07-080` | `#Conclusio` | `BRV-1942-H07-100` | Dominus vobiscum, Benedicamus, Fidelium |

### `BRV-1954-H08` — Compline (`Ordinarium/Completorium.txt`)

| 1954 Serial ID | DO Directive Header | Mapped `BRV-1942` Slot | Liturgical Content |
|---|---|---|---|
| `BRV-1954-H08-010` | `#Incipit` | `BRV-1942-H08-010` | Jube domne, Noctem quietam, Amen |
| `BRV-1954-H08-020` | `#Lectio brevis` | `BRV-1942-H08-020` | Lectio brevis (Fratres: Sobrii), Adjutorium, Pater, Confiteor, Misereatur, Indulgentiam, Converte nos, Deus in adjutorium |
| `BRV-1954-H08-030` | `#Psalmi` | `BRV-1942-H08-050` | Antiphon & Compline Psalms (Ps. 4, 90, 133 on Dominica or weekday Psalter) |
| `BRV-1954-H08-040` | `#Hymnus` | `BRV-1942-H08-060` | Te lucis ante terminum |
| `BRV-1954-H08-050` | `#Capitulum Responsorium Versus` | `BRV-1942-H08-070` | Tu autem, In manus tuas, Custodi nos |
| `BRV-1954-H08-060` | `#Canticum: Nunc dimittis` | `BRV-1942-H08-080` | Ant. Salva nos & Canticum Simeonis (Nunc dimittis) |
| `BRV-1954-H08-070` | `#Preces Dominicales` | `BRV-1942-H08-090` | Preces ad Completorium |
| `BRV-1954-H08-080` | `#Oratio` | `BRV-1942-H08-100` | Dominus vobiscum & Oratio (Visita quaesumus) |
| `BRV-1954-H08-090` | `#Conclusio` | `BRV-1942-H08-110` | Dominus vobiscum, Benedicamus, Benedictio (Benedicat et custodiat) |
| `BRV-1954-H08-100` | `#Antiphona finalis` | `BRV-1942-H08-120` | Final Antiphon of B.M.V., Divinum auxilium, Pater/Ave/Credo |
