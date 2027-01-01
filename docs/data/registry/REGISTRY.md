# Breviarium Romanum (1942) — Canonical Serial ID Registry

Authoritative serialized taxonomy for the Pre-1955 Roman Breviary (*Divino Afflatu* rubrics),
anchored to the 1942 scanned corpus (`corpus_1942/`, 5,375 pages) and driven by `ordotools`.
Divinum Officium (1954) section keys and filenames are recorded strictly as side references.

## 1. Serial Number Grammar (`BRV-1942`)

| Domain | Pattern | Count | Description |
|---|---|---:|---|
| Ante / Post & 8 Canonical Hours | `BRV-1942-H<00..08>-<NNN>[.<NN>]` | 131 slots/subslots | Fixed Ordinary, variable Proper, and special override slots per Hour |
| Modular Office Profiles | `BRV-1942-PRF-<000..014>[E|P]` | 17 profiles | Baseline + seasonal/feast/Triduum/All Souls slot-ID combinations per Hour |
| Weekly Psalter | `BRV-1942-P<01..07>-H<01..08>` | 56 blocks | Dominica–Sabbato × 8 Hours (`corpus_1942/Psalterium/`) |
| Proprium de Tempore | `BRV-1942-T<01..07>-<NNN>` | 487 canonical days | All liturgical seasons, Sundays, ferias, vigils, octaves, Ember Days, resumed weeks |
| Proprium Sanctorum | `BRV-1942-S<01..12>-<DD><N>` | 295 entries | Complete fixed-date Sanctoral cycle (`01-01`–`12-31`), self-sorting by calendar date |
| Commune Sanctorum | `BRV-1942-C<01..12>` | 12 classes | Common of Apostles, Martyrs, Confessors, Virgins, Dedication, B.M.V. |
| Supplements & Bound Inserts | `BRV-1942-SUP-<001..003>` | 3 offices | Assumption 1950, Immaculate Heart, Queenship of B.M.V. 1954 |

## 2. Modular Office Profiles (`PRF-000` Baseline → Macroscopic Overrides)

Every Hour uses a **baseline slot-ID combination** (`BRV-1942-PRF-000`, e.g., a regular Double feast on a Wednesday in September).
Standard days cycle cleanly by swapping only Psalter/Proper/Preces/Nocturn bindings; only extraordinary days (`macroscopic_change: true`,
such as **Sacrum Triduum / Tenebræ**, **Easter Octave *Hæc dies***, **Pentecost Octave**, **Epiphany Matins**, and **All Souls' Day**)
alter the macroscopic Hour skeleton.

| Profile ID | Liturgical Day / Feast Type | Macroscopic Override? | Hours Modified vs Baseline |
|---|---|---|---|
| `BRV-1942-PRF-000` | Baseline — Regular Double Feast per Annum (Weekday Scheme B) | No (modular cycling) | — (Baseline) |
| `BRV-1942-PRF-001` | Solemn Feast — Double of I/II Class (Festive Scheme A Psalter) | No (modular cycling) | Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-002` | Semidouble Feast per Annum (adds Dominical Preces & Suffrage) | No (modular cycling) | Lauds, Prime, Vespers, Compline |
| `BRV-1942-PRF-003` | Simple Feast & Saturday of B.M.V. (1 Nocturn, 3 Lessons, I Vespers only) | No (modular cycling) | Matins, Lauds, Prime, Vespers, Compline |
| `BRV-1942-PRF-004` | Ordinary Sunday per Annum (Scheme A, Quicumque at Prime, Preces & Suffrage) | No (modular cycling) | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-005` | Ordinary Feria per Annum (1 Nocturn, no Te Deum, Ferial Chapter at Prime) | No (modular cycling) | Matins, Lauds, Prime, Vespers, Compline |
| `BRV-1942-PRF-006` | Penitential Sunday (Lauds II Miserere, no Te Deum, no Quicumque, Laus tibi from Sept.) | No (modular cycling) | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-007` | Penitential Feria & Ember Day (1 Nocturn, no Te Deum, Lauds II, Ferial Preces at all Hours) | No (modular cycling) | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-008` | Vigil Office (1 Nocturn Gospel Homily, no Te Deum, I Vespers of following Feast) | No (modular cycling) | Matins, Lauds, Prime, Vespers, Compline |
| `BRV-1942-PRF-009` | Paschaltide Sunday / Feria / Feast (Paschal Doxology, Comm. de Cruce, Regina Caeli) | No (modular cycling) | Matins, Lauds, Prime, Vespers, Compline |
| `BRV-1942-PRF-010` | MACROSCOPIC OVERRIDE — Easter Sunday & Easter Octave (1 Nocturn, Haec dies replaces Chapters/Hymns) | **YES** | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-010P` | MACROSCOPIC OVERRIDE — Pentecost Sunday & Octave (1 Nocturn 3 Lessons, Veni Creator at Terce) | **YES** | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-011` | MAJOR MACROSCOPIC OVERRIDE — Holy Week Triduum / Tenebrae (stripped openings/hymns/Gloria; Christus factus est + Miserere + Respice) | **YES** | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-012` | Primary Feast of Our Lord (Scheme A, Proper Psalms/Antiphons, Seasonal Doxology & Prime mtv) | No (modular cycling) | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-012E` | MACROSCOPIC OVERRIDE — Epiphany of the Lord (Matins omits Domine labia, Deus in adj., Invitatory & Hymn) | **YES** | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |
| `BRV-1942-PRF-013` | Day Within / Octave Day (suppresses Preces & Suffragium even on Semidouble rank) | No (modular cycling) | — (Baseline) |
| `BRV-1942-PRF-014` | MAJOR MACROSCOPIC OVERRIDE — All Souls' Day / Office of the Dead (Requiem aeternam replaces Gloria; no Hymns/Chapters/Te Deum) | **YES** | Matins, Lauds, Prime, Terce, Sext, None, Vespers, Compline |

## 3. Canonical Hour Skeletons (`H00`–`H08`)

### `BRV-1942-H00` — Ante_Post (*Orationes ante et post Divinum Officium*) · Pars Hiemalis, pp. 2–35

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H00-010` | `ante_officium` | Aperi, Dómine, os meum (Oratio ante Divinum Officium) | `fixed_ordinary` | `always` | `Psalterium/Common/Prayers:Ante` |
| `BRV-1942-H00-020` | `post_officium` | Sacrosánctæ et indivíduæ Trinitáti (Oratio post Divinum Officium) | `fixed_ordinary` | `always` | `Psalterium/Common/Prayers:Post` |

### `BRV-1942-H01` — Matins (*Ad Matutinum*) · Pars Hiemalis, pp. 3–9

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H01-010` | `opening_secret` | Pater noster, Ave María, Credo (secreto) | `fixed_ordinary` | `omitted_triduum` | `Psalterium/Common/Prayers:Pater Ave Credo` |
| `BRV-1942-H01-020` | `domine_labia` | ℣. Dómine, lábia mea apéries. ℟. Et os meum annuntiábit laudem tuam. | `fixed_ordinary` | `omitted_triduum` | `Psalterium/Common/Prayers:Domine labia` |
| `BRV-1942-H01-030` | `deus_in_adjutorium` | ℣. Deus, in adjutórium · Glória Patri · Allelúja / Laus tibi, Dómine | `seasonal_ordinary` | `season:Septuagesima_to_Easter->Laus_tibi;else->Alleluia` | `Psalterium/Common/Prayers:Deus in adjutorium` |
| `BRV-1942-H01-040` | `invitatory` | Invitatorium & Psalmus 94 (Veníte, exsultémus Dómino) | `proper_or_psalter` | `proper_if_given_else_commune_else_psalter` | `[Invit]` |
| `BRV-1942-H01-050` | `hymn` | Hymnus ad Matutinum | `proper_or_psalter` | `office.doxology.day` | `[Hymnus Matutinum]` |
| `BRV-1942-H01-060` | `nocturn_1` | In I. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones, Lectiones I–III & Responsoria I–III) | `proper_daily` | `office.matins.nocturns>=1 (3 ps on feasts/Sundays noct I; 9 or 12 ps in 1-nocturn ferial/simple offices)` | `[Ant Matutinum], [Nocturn 1 Versum], [Lectio1..3], [Responsory1..3]` |
| `BRV-1942-H01-060.01` | `↳ n1_psalmody` | Antiphonæ & Psalmi I. Nocturni | `proper_or_psalter` | — | `[Ant Matutinum]` |
| `BRV-1942-H01-060.02` | `↳ n1_versus` | Versus I. Nocturni (℣. et ℟.) | `proper_or_psalter` | — | `[Nocturn 1 Versum]` |
| `BRV-1942-H01-060.03` | `↳ n1_pater_absolutio` | Pater noster · Absolutio I (Exáudi, Dómine) | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-060.04` | `↳ n1_benedictiones` | Jube, domne · Benedictiones I–III | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-060.05` | `↳ lectio_1` | Lectio I (Scriptura occurrens / Propria) & Responsorium I | `proper_daily` | — | `[Lectio1], [Responsory1]` |
| `BRV-1942-H01-060.06` | `↳ lectio_2` | Lectio II & Responsorium II | `proper_daily` | — | `[Lectio2], [Responsory2]` |
| `BRV-1942-H01-060.07` | `↳ lectio_3` | Lectio III & Responsorium III | `proper_daily` | — | `[Lectio3], [Responsory3]` |
| `BRV-1942-H01-070` | `nocturn_2` | In II. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones, Lectiones IV–VI & Responsoria IV–VI) | `proper_daily` | `office.matins.nocturns==3` | `[Nocturn 2 Versum], [Lectio4..6], [Responsory4..6]` |
| `BRV-1942-H01-070.01` | `↳ n2_psalmody` | Antiphonæ & Psalmi II. Nocturni | `proper_or_psalter` | — | `[Ant Matutinum]` |
| `BRV-1942-H01-070.02` | `↳ n2_versus` | Versus II. Nocturni (℣. et ℟.) | `proper_or_psalter` | — | `[Nocturn 2 Versum]` |
| `BRV-1942-H01-070.03` | `↳ n2_pater_absolutio` | Pater noster · Absolutio II (Ipsíus píetas) | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-070.04` | `↳ n2_benedictiones` | Jube, domne · Benedictiones IV–VI | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-070.05` | `↳ lectio_4` | Lectio IV (Sermo Patrum / Historia Sancti) & Responsorium IV | `proper_daily` | — | `[Lectio4], [Responsory4]` |
| `BRV-1942-H01-070.06` | `↳ lectio_5` | Lectio V & Responsorium V | `proper_daily` | — | `[Lectio5], [Responsory5]` |
| `BRV-1942-H01-070.07` | `↳ lectio_6` | Lectio VI & Responsorium VI | `proper_daily` | — | `[Lectio6], [Responsory6]` |
| `BRV-1942-H01-080` | `nocturn_3` | In III. Nocturno (Antiphonæ, Psalmi, Versus, Absolutio, Benedictiones Evangelicæ, Lectiones VII–IX & Responsoria VII–IX) | `proper_daily` | `office.matins.nocturns==3` | `[Nocturn 3 Versum], [Lectio7..9], [Lectio93], [Lectio94], [Responsory7..9]` |
| `BRV-1942-H01-080.01` | `↳ n3_psalmody` | Antiphonæ & Psalmi III. Nocturni | `proper_or_psalter` | — | `[Ant Matutinum]` |
| `BRV-1942-H01-080.02` | `↳ n3_versus` | Versus III. Nocturni (℣. et ℟.) | `proper_or_psalter` | — | `[Nocturn 3 Versum]` |
| `BRV-1942-H01-080.03` | `↳ n3_pater_absolutio` | Pater noster · Absolutio III (A vínculis) | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-080.04` | `↳ n3_benedictiones` | Jube, domne · Benedictiones VII–IX (Evangélica léctio...) | `weekly_ordinary` | — | `Psalterium/Benedictions` |
| `BRV-1942-H01-080.05` | `↳ lectio_7` | Lectio VII (Evangélium & Homilía) & Responsorium VII | `proper_daily` | — | `[Lectio7], [Responsory7]` |
| `BRV-1942-H01-080.06` | `↳ lectio_8` | Lectio VIII & Responsorium VIII | `proper_daily` | — | `[Lectio8], [Responsory8]` |
| `BRV-1942-H01-080.07` | `↳ lectio_9` | Lectio IX (vel Lectio IX commemorata / contracta) & Responsorium IX (si non dicitur Te Deum) | `proper_daily` | — | `[Lectio9], [Lectio93], [Lectio94], [Responsory9]` |
| `BRV-1942-H01-085` | `libera_me_defunctorum` | Responsorium IX Defunctorum (Líbera me, Dómine — in Officio Defunctorum / Omnium Fidelium) | `override_only` | `profile==BRV-1942-PRF-014` | `Commune/C9:Responsory9` |
| `BRV-1942-H01-090` | `te_deum` | Hymnus Te Deum laudámus (quando præscribitur) | `conditional_ordinary` | `te_deum_rubric` | `Psalterium/Common/Prayers:Te Deum` |
| `BRV-1942-H01-100` | `conclusion_if_separated` | Conclusio Matutini (si separetur a Laudibus: Dóminus vobíscum · Oratio · Benedicámus) | `conditional_ordinary` | `if_separated_from_lauds` | `Ordinarium/Matutinum` |

### `BRV-1942-H02` — Lauds (*Ad Laudes*) · Pars Hiemalis, pp. 10–14

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H02-010` | `deus_in_adjutorium` | (Pater, Ave si separatur) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Psalterium/Common/Prayers:Deus in adjutorium` |
| `BRV-1942-H02-020` | `psalmody` | 5 Antiphonæ et 5 Psalmi / Canticum Veteris Testamenti (Laudes I vel Laudes II) | `proper_or_psalter` | `office.psalter.Lauds (Scheme A=Dominica, Scheme B=weekday; penitential=Lauds II)` | `[Ant Laudes]` |
| `BRV-1942-H02-020.01` | `↳ lauds_ps1` | Antiphona I & Psalmus I | `proper_or_psalter` | — | `[Ant Laudes]:1` |
| `BRV-1942-H02-020.02` | `↳ lauds_ps2` | Antiphona II & Psalmus II | `proper_or_psalter` | — | `[Ant Laudes]:2` |
| `BRV-1942-H02-020.03` | `↳ lauds_ps3` | Antiphona III & Psalmus III | `proper_or_psalter` | — | `[Ant Laudes]:3` |
| `BRV-1942-H02-020.04` | `↳ lauds_cant` | Antiphona IV & Canticum Veteris Testamenti | `proper_or_psalter` | — | `[Ant Laudes]:4` |
| `BRV-1942-H02-020.05` | `↳ lauds_ps5` | Antiphona V & Psalmus Laudate | `proper_or_psalter` | — | `[Ant Laudes]:5` |
| `BRV-1942-H02-030` | `capitulum` | Capítulum ad Laudes | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Capitulum Laudes]` |
| `BRV-1942-H02-035` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H02-040` | `hymn` | Hymnus ad Laudes | `proper_or_psalter` | `office.doxology.day` | `[Hymnus Laudes]` |
| `BRV-1942-H02-050` | `versus` | Versus ad Laudes (℣. et ℟.) | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Versum 2]` |
| `BRV-1942-H02-060` | `benedictus` | Antiphona ad Benedíctus & Canticum Zachariæ (Luc. 1:68–79) | `proper_daily` | `proper_daily` | `[Ant 2]` |
| `BRV-1942-H02-070` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `office.prime.preces=='feriales'` | `Psalterium/Common/Prayers:Preces feriales` |
| `BRV-1942-H02-080` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `primary.id` | `[Oratio], [Oratio 2]` |
| `BRV-1942-H02-085` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum / Tenebræ) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H02-090` | `commemorations_suffrage` | Commemorationes & Suffragium de omnibus Sanctis / Commemoratio de Cruce | `proper_daily` | `office.lauds_coms + office.suffrage` | `commemorations + Suffragium` |
| `BRV-1942-H02-095` | `defunctorum_finale` | Pater (secreto) · Psalmus 129 (De profúndis) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace | `override_only` | `profile==BRV-1942-PRF-014` | `Commune/C9:Laudes Finale` |
| `BRV-1942-H02-100` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ · (Antiphona B.M.V. si terminatur Chorus) | `fixed_ordinary` | `always` | `Ordinarium/Laudes` |

### `BRV-1942-H03` — Prime (*Ad Primam*) · Pars Hiemalis, pp. 14–20

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H03-010` | `opening_secret` | Pater, Ave, Credo (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Ordinarium/Prima` |
| `BRV-1942-H03-020` | `hymn` | Hymnus: Jam lucis orto sídere (cum Doxologia temporis) | `fixed_with_doxology` | `office.doxology.day` | `Psalterium/Common/Prayers:Hymnus Prima` |
| `BRV-1942-H03-030` | `psalmody` | Antiphona, Psalmi ad Primam & Symbolum Athanasianum (quando præscribitur) | `proper_or_psalter` | `office.psalter.Prime + office.prime.athanasian` | `[Ant Laudes]:1 + Psalterium/Psalmi Prima` |
| `BRV-1942-H03-030.01` | `↳ prime_antiphon` | Antiphona ad Primam (1a Laudum in Festis, alias de Psalterio) | `proper_or_psalter` | — | `[Ant Laudes]:1` |
| `BRV-1942-H03-030.02` | `↳ prime_psalms` | Psalmi ad Primam (3 Psalmi/Divisiones juxta Schema A vel B) | `weekly_psalter` | — | `Psalterium/Psalmi` |
| `BRV-1942-H03-030.03` | `↳ athanasian_creed` | Symbolum S. Athanasii: Quicúmque vult (Dominicis post Epiph./Pent. et Trinitatis) | `conditional_ordinary` | — | `Psalterium/Common/Prayers:Quicumque` |
| `BRV-1942-H03-040` | `capitulum` | Capítulum: Regi sæculórum (Dominica/Festa) vel Pacem et veritátem (Feria) | `scheme_ordinary` | `feast_or_sunday->Regi_saeculorum;feria->Pacem_et_veritatem` | `Ordinarium/Prima:Capitulum` |
| `BRV-1942-H03-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H03-050` | `responsorium_breve` | Responsorium breve: Christe, Fili Dei vivi (cum Versu mutabili mtv) & ℣. Exsúrge, Christe | `seasonal_ordinary` | `office.mtv` | `Ordinarium/Prima:Responsory` |
| `BRV-1942-H03-060` | `preces` | Preces Dominicales vel Feriales (Kyrie, Pater, Credo, Confíteor, Misereátur, Indulgéntiam) | `conditional_ordinary` | `office.prime.preces` | `Ordinarium/Prima:Preces` |
| `BRV-1942-H03-070` | `oratio` | Dóminus vobíscum · Oratio: Dómine Deus omnípotens · Benedicámus Dómino | `fixed_ordinary` | `always` | `Ordinarium/Prima:Oratio` |
| `BRV-1942-H03-075` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H03-080` | `officium_capituli` | Officium Capituli (Martyrologium, Pretiósa, Sancta María, Dirígere, Lectio brevis, Conclusio) | `seasonal_or_proper` | `office.scheme + season` | `[Lectio Prima] + Martyrologium` |
| `BRV-1942-H03-080.01` | `↳ martyrologium` | Martyrologium (ex libro separato Martyrologii Romani) | `external_martyrology` | — | `Martyrologium/MM-DD` |
| `BRV-1942-H03-080.02` | `↳ pretiosa_dirigere` | Pretiósa · Sancta María · Deus in adjutórium (ter) · Réspice · Dirígere et sanctificáre | `fixed_ordinary` | — | `Ordinarium/Prima:Pretiosa` |
| `BRV-1942-H03-080.03` | `↳ lectio_brevis` | Jube, domne · Benedictio (Dies et actus) · Lectio Brevis (de Tempore vel de Festo) | `seasonal_or_proper` | — | `[Lectio Prima]` |
| `BRV-1942-H03-080.04` | `↳ prime_conclusion` | Adjutórium nostrum · Benedícite · Dóminus nos benedícat | `fixed_ordinary` | — | `Ordinarium/Prima:Conclusio` |

### `BRV-1942-H04` — Terce (*Ad Tertiam*) · Pars Hiemalis, pp. 20–22

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H04-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Ordinarium/Tertia` |
| `BRV-1942-H04-020` | `hymn` | Hymnus: Nunc Sancte nobis Spíritus (vel Veni Creator in Pentecoste; cum Doxologia) | `fixed_with_doxology` | `office.doxology.day (Pentecost->Veni_Creator)` | `Psalterium/Common/Prayers:Hymnus Tertia` |
| `BRV-1942-H04-030` | `psalmody` | Antiphona (2a Laudum in Festis) & 3 Divisiones Psalmorum | `proper_or_psalter` | `office.psalter.Terce` | `[Ant Laudes]:2 + Psalterium/Psalmi` |
| `BRV-1942-H04-040` | `capitulum` | Capítulum ad Tertiam (ut ad Laudes) | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Capitulum Laudes], [Capitulum Tertia]` |
| `BRV-1942-H04-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H04-050` | `responsorium_breve` | Responsorium breve & Versus ad Tertiam | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Responsory Breve Tertia]` |
| `BRV-1942-H04-060` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `office.prime.preces=='feriales'` | `Psalterium/Common/Prayers:Preces feriales` |
| `BRV-1942-H04-065` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H04-070` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `primary.id` | `[Oratio]` |
| `BRV-1942-H04-080` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `always` | `Ordinarium/Tertia` |

### `BRV-1942-H05` — Sext (*Ad Sextam*) · Pars Hiemalis, pp. 22–24

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H05-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Ordinarium/Sexta` |
| `BRV-1942-H05-020` | `hymn` | Hymnus: Rector potens, verax Deus (cum Doxologia) | `fixed_with_doxology` | `office.doxology.day` | `Psalterium/Common/Prayers:Hymnus Sexta` |
| `BRV-1942-H05-030` | `psalmody` | Antiphona (3a Laudum in Festis) & 3 Divisiones Psalmorum | `proper_or_psalter` | `office.psalter.Sext` | `[Ant Laudes]:3 + Psalterium/Psalmi` |
| `BRV-1942-H05-040` | `capitulum` | Capítulum ad Sextam | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Capitulum Sexta]` |
| `BRV-1942-H05-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H05-050` | `responsorium_breve` | Responsorium breve & Versus ad Sextam | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Responsory Breve Sexta]` |
| `BRV-1942-H05-060` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `office.prime.preces=='feriales'` | `Psalterium/Common/Prayers:Preces feriales` |
| `BRV-1942-H05-065` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H05-070` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `primary.id` | `[Oratio]` |
| `BRV-1942-H05-080` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `always` | `Ordinarium/Sexta` |

### `BRV-1942-H06` — None (*Ad Nonam*) · Pars Hiemalis, pp. 24–26

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H06-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Ordinarium/Nona` |
| `BRV-1942-H06-020` | `hymn` | Hymnus: Rerum Deus tenax vigor (cum Doxologia) | `fixed_with_doxology` | `office.doxology.day` | `Psalterium/Common/Prayers:Hymnus Nona` |
| `BRV-1942-H06-030` | `psalmody` | Antiphona (5a Laudum in Festis) & 3 Divisiones Psalmorum | `proper_or_psalter` | `office.psalter.None` | `[Ant Laudes]:5 + Psalterium/Psalmi` |
| `BRV-1942-H06-040` | `capitulum` | Capítulum ad Nonam | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Capitulum Nona]` |
| `BRV-1942-H06-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H06-050` | `responsorium_breve` | Responsorium breve & Versus ad Nonam | `proper_or_psalter` | `proper_else_commune_else_psalter` | `[Responsory Breve Nona]` |
| `BRV-1942-H06-060` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `office.prime.preces=='feriales'` | `Psalterium/Common/Prayers:Preces feriales` |
| `BRV-1942-H06-065` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H06-070` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `primary.id` | `[Oratio]` |
| `BRV-1942-H06-080` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `always` | `Ordinarium/Nona` |

### `BRV-1942-H07` — Vespers (*Ad Vesperas*) · Pars Hiemalis, pp. 26–30

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H07-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Ordinarium/Vespera` |
| `BRV-1942-H07-020` | `psalmody` | 5 Antiphonæ et 5 Psalmi ad Vesperas (I vel II Vesperæ) | `proper_or_psalter` | `office.vespers.n + office.vespers.psalter` | `[Ant Vespera]` |
| `BRV-1942-H07-020.01` | `↳ vesp_ps1` | Antiphona I & Psalmus I | `proper_or_psalter` | — | `[Ant Vespera]:1` |
| `BRV-1942-H07-020.02` | `↳ vesp_ps2` | Antiphona II & Psalmus II | `proper_or_psalter` | — | `[Ant Vespera]:2` |
| `BRV-1942-H07-020.03` | `↳ vesp_ps3` | Antiphona III & Psalmus III | `proper_or_psalter` | — | `[Ant Vespera]:3` |
| `BRV-1942-H07-020.04` | `↳ vesp_ps4` | Antiphona IV & Psalmus IV | `proper_or_psalter` | — | `[Ant Vespera]:4` |
| `BRV-1942-H07-020.05` | `↳ vesp_ps5` | Antiphona V & Psalmus V (e.g. Ps. 116 / 138 / 147 in Festis) | `proper_or_psalter` | — | `[Ant Vespera]:5` |
| `BRV-1942-H07-030` | `capitulum` | Capítulum ad Vesperas (vel a Capítulo de sequenti in concurrentia) | `proper_or_psalter` | `office.vespers.of` | `[Capitulum Vespera], [Capitulum Laudes]` |
| `BRV-1942-H07-035` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H07-040` | `hymn` | Hymnus ad Vesperas (cum Doxologia vespertina) | `proper_or_psalter` | `office.vespers.of + office.doxology.evening` | `[Hymnus Vespera]` |
| `BRV-1942-H07-050` | `versus` | Versus ad Vesperas (I Vesp: [Versum 1] / II Vesp: [Versum 3]) | `proper_or_psalter` | `office.vespers.n` | `[Versum 1], [Versum 3]` |
| `BRV-1942-H07-060` | `magnificat` | Antiphona ad Magníficat & Canticum B. Mariæ Virg. (Luc. 1:46–55) | `proper_daily` | `office.vespers.n (I Vesp=[Ant 1], II Vesp=[Ant 3])` | `[Ant 1], [Ant 3]` |
| `BRV-1942-H07-070` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `office.prime.preces=='feriales'` | `Psalterium/Common/Prayers:Preces feriales` |
| `BRV-1942-H07-080` | `oratio` | Dóminus vobíscum · Oratio (Collecta) | `proper_daily` | `office.vespers.of` | `[Oratio], [Oratio 3]` |
| `BRV-1942-H07-085` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H07-090` | `commemorations_suffrage` | Commemorationes (concurrentia) & Suffragium | `proper_daily` | `office.vespers.coms + office.suffrage` | `commemorations + Suffragium` |
| `BRV-1942-H07-095` | `defunctorum_finale` | Pater (secreto) · Psalmus 145 (Lauda ánima mea) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace | `override_only` | `profile==BRV-1942-PRF-014` | `Commune/C9:Vespera Finale` |
| `BRV-1942-H07-100` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `always` | `Ordinarium/Vespera` |

### `BRV-1942-H08` — Compline (*Ad Completorium*) · Pars Hiemalis, pp. 30–35 · Pars Verna, p. 39 · Pars Aestiva, p. 28

| Serial ID | Slot | Liturgical Part | Mutability | `ordotools` / Rule | DO Side Ref |
|---|---|---|---|---|---|
| `BRV-1942-H08-010` | `benedictio` | ℣. Jube, domne, benedícere · Benedictio: Noctem quiétam et finem perféctum | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Benedictio` |
| `BRV-1942-H08-020` | `lectio_brevis` | Lectio brevis: Fratres: Sóbrii estóte, et vigiláte (1 Petr. 5:8–9) | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Lectio brevis` |
| `BRV-1942-H08-030` | `confiteor` | Adjutórium nostrum · Pater (secreto) · Confíteor · Misereátur · Indulgéntiam · Convérte nos | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Confiteor` |
| `BRV-1942-H08-040` | `deus_in_adjutorium` | ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `season_acclamation` | `Psalterium/Common/Prayers:Deus in adjutorium` |
| `BRV-1942-H08-050` | `psalmody` | Antiphona (Miserére / Allelúja T.P.) & 3 Psalmi ad Completorium (Completorium A vel B) | `weekly_psalter` | `office.compline (A=Dominica, B=weekday)` | `Psalterium/Psalmi Completorium` |
| `BRV-1942-H08-060` | `hymn` | Hymnus: Te lucis ante términum (cum Doxologia vespertina) | `fixed_with_doxology` | `office.doxology.evening` | `Psalterium/Common/Prayers:Hymnus Completorium` |
| `BRV-1942-H08-070` | `capitulum` | Capítulum: Tu autem in nobis es, Dómine (Jerem. 14:9) | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Capitulum` |
| `BRV-1942-H08-075` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Hymni, Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `profile==BRV-1942-PRF-010` | `Tempora/Pasc0-0:Haec dies` |
| `BRV-1942-H08-080` | `responsorium_breve` | Responsorium breve: In manus tuas, Dómine · ℣. Custódi nos, Dómine | `seasonal_ordinary` | `season_paschaltide_alleluia` | `Ordinarium/Completorium:Responsory` |
| `BRV-1942-H08-090` | `nunc_dimittis` | Antiphona Salva nos & Canticum Simeónis (Nunc dimíttis, Luc. 2:29–32) | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Nunc dimittis` |
| `BRV-1942-H08-100` | `preces_and_oratio` | Preces Dominicales (quando præscribuntur) · Dóminus vobíscum · Oratio: Vísita, quǽsumus, Dómine | `conditional_ordinary` | `office.prime.preces` | `Ordinarium/Completorium:Oratio` |
| `BRV-1942-H08-105` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `profile==BRV-1942-PRF-011` | `Tempora/Quad6-4:Triduum Finale` |
| `BRV-1942-H08-110` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Benedícat et custódiat nos omnípotens et miséricors Dóminus | `fixed_ordinary` | `always` | `Ordinarium/Completorium:Conclusio` |
| `BRV-1942-H08-120` | `marian_antiphon` | Antiphona Finalis B.M.V. pro Tempore (Alma Redemptóris / Ave Regína / Regína cæli / Salve Regína) & Divínum auxílium | `seasonal_proper` | `season_marian_antiphon (Adv..Feb2=Alma; Feb2..WedHW=Ave; Easter..Trin=Regina; Trin..Adv=Salve)` | `Psalterium/Mariaant` |

## 3. Temporal Daily Propers Summary (`T01`–`T07`)

| Season Code | Season (Latin) | Canonical Entries | Example Serial IDs |
|---|---|---:|---|
| `T01` | Tempus Adventus | 32 | BRV-1942-T01-010 Dominica I Adventus · BRV-1942-T01-012 Feria II |
| `T02` | Tempus Nativitatis | 15 | BRV-1942-T02-010 Nativitas D. N. J. C. · BRV-1942-T02-011 S. Stephani Protomartyris |
| `T03` | Tempus post Epiphaniam | 53 | BRV-1942-T03-001 Epiphania D. N. J. C. · BRV-1942-T03-002 De II die infra Octavam Epiphaniæ |
| `T04` | Tempus Septuagesimæ | 21 | BRV-1942-T04-010 Dominica in Septuagesima · BRV-1942-T04-012 De ea |
| `T05` | Tempus Quadragesimæ et Passionis | 28 | BRV-1942-T05-002 Feria II · BRV-1942-T05-003 Feria III |
| `T06` | Tempus Paschale | 72 | BRV-1942-T06-001 Dominica Resurrectionis · BRV-1942-T06-002 Feria II infra Octavam Paschæ |
| `T07` | Tempus Pentecostes et post Pentecosten | 266 | BRV-1942-T07-001 Dominica Pentecostes · BRV-1942-T07-002 Feria II infra Octavam Pentecostes |

## 4. Sanctoral Daily Propers Summary (`S01`–`S12`)

| Month Code | Month (Latin) | Entries | Example Serial IDs |
|---|---|---:|---|
| `S01` | Januarius | 25 | BRV-1942-S01-020 460 Dominica inter Circumcisionem et Epiphaniam · BRV-1942-S01-040 484 Die 4 Januarii — In Octava Ss. Innocentium |
| `S02` | Februarius | 21 | BRV-1942-S02-010 S. Ignatii Episcopi et Martyris · BRV-1942-S02-020 In Purificatione B. M. V. |
| `S03` | Martius | 16 | BRV-1942-S03-010 Die 2<1 Mart ii / - S. GahrirJjs 7M) · BRV-1942-S03-040 S. Casimiri Confessoris |
| `S04` | Aprilis | 17 | BRV-1942-S04-020 S. Francisci de Paula Confessoris · BRV-1942-S04-040 S. Isidori ECD |
| `S05` | Majus | 26 | BRV-1942-S05-010 SS. Philippi et Jacobi App · BRV-1942-S05-020 S. Athanasii ECD |
| `S06` | Junius | 25 | BRV-1942-S06-010 S. Angelæ Mariciæ Virginis · BRV-1942-S06-020 SS. Marcellini, Petri atque Erasmi E Martyrum |
| `S07` | Julius | 30 | BRV-1942-S07-010 In Festo Pretiosissimi Sanguinis D. N. J. C. · BRV-1942-S07-020 In Visitatione B. M. V. |
| `S08` | Augustus | 32 | BRV-1942-S08-010 S. Petri Apostoli ad Vincula · BRV-1942-S08-020 S. Alphonsi Mariæ de Ligorio ECD |
| `S09` | September | 25 | BRV-1942-S09-010 S. Ægidii Abb · BRV-1942-S09-020 S. Stephani R Confessoris |
| `S10` | October | 26 | BRV-1942-S10-010 S. Remigii Episcopi et Confessoris · BRV-1942-S10-020 SS. Angelorum Custodum |
| `S11` | November | 28 | BRV-1942-S11-010 In Festo Omnium Sanctorum · BRV-1942-S11-020 In Commemoratione Omnium Fidelium Defunctorum |
| `S12` | December | 24 | BRV-1942-S12-020 S. Bibianæ Virginis et Martyris · BRV-1942-S12-030 S. Francisci Xaverii Confessoris |

## 5. Commune & Supplements (`C01`–`C12`, `SUP-001`–`SUP-003`)

| Serial ID | Title | 1942 Scan Citation | DO Side Ref |
|---|---|---|---|
| `BRV-1942-C01` | Commune Apostolorum et Evangelistarum (extra T.P.) | — | `Commune/C1` |
| `BRV-1942-C02` | Commune Unius Martyris (extra T.P.) | Pars Hiemalis, pp. 47–49 | `Commune/C2` |
| `BRV-1942-C03` | Commune Plurimorum Martyrum (extra T.P.) | Pars Hiemalis, pp. 50–69 | `Commune/C3` |
| `BRV-1942-C04` | Commune Confessoris Pontificis (et Doctorum) | Pars Hiemalis, pp. 70–106 | `Commune/C4` |
| `BRV-1942-C05` | Commune Confessoris non Pontificis (et Abbatum) | Pars Hiemalis, pp. 107–194 | `Commune/C5` |
| `BRV-1942-C06` | Commune Virginum | Pars Hiemalis, pp. 116–209 | `Commune/C6` |
| `BRV-1942-C07` | Commune non Virginum (Viduarum / Nec Virginum) | Pars Hiemalis, pp. 130–139 | `Commune/C7` |
| `BRV-1942-C08` | Commune Dedicationis Ecclesiæ | Pars Hiemalis, pp. 140–174 | `Commune/C8` |
| `BRV-1942-C09` | Commune Festorum B. Mariæ Virginis | Pars Hiemalis, pp. 175–186 | `Commune/C11` |
| `BRV-1942-C10` | Officium Sanctæ Mariæ in Sabbato | Pars Hiemalis, pp. 175–186 | `Commune/C10` |
| `BRV-1942-C11` | Commune Apostolorum et Martyrum Tempore Paschali | Pars Hiemalis, pp. 50–69 | `Commune/C1p/C2p/C3p` |
| `BRV-1942-C12` | Commune Summorum Pontificum & Alia Communia | Pars Hiemalis, pp. 48–209 | `Commune/C4b/C9` |
| `BRV-1942-SUP-001` | In Assumptione B. M. V. (Supplementum 1950) | Supplement · Pars Aestiva, pp. 2–24 | `supplement` |
| `BRV-1942-SUP-002` | Immaculati Cordis B. M. V. (Supplementum post-1942) | Supplement · Pars Aestiva, pp. 2–920 | `supplement` |
| `BRV-1942-SUP-003` | B. Mariæ Virginis Reginæ (Insertum 1954) | Bound Insert · Pars Verna, PDF pp. 1051–1104 · Bound Insert · Pars Aestiva, PDF pp. 623–666 | `bound_insert` |

## 6. Verification Integrity

- **Unique Serial IDs validated:** `1017` (0 collisions)
- **Calendar 2025–2030 coverage:** `2191 / 2191` days (`100.0%`)
- **Machine-readable registries:** `corpus_1942/registry/` & `docs/data/registry/`
