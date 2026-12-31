# Lauds — Canonical Serialized Skeleton (`BRV-1942-H02`)

- **Latin:** Ad Laudes
- **1942 Ordinarium Source:** Pars Hiemalis, pp. 10–14
- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)
- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `010 → 020 → 030 → 040 → 050 → 060 → 080 → 090 → 100`

## All Serialized Slots

| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |
|---|---|---|---|---|
| `BRV-1942-H02-010` | `deus_in_adjutorium` | (Pater, Ave si separatur) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `Ordinarium/Lauds` |
| `BRV-1942-H02-020` | `psalmody` | 5 Antiphonæ et 5 Psalmi / Canticum Veteris Testamenti (Laudes I vel Laudes II) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-020.01` | `↳ lauds_ps1` | Antiphona I & Psalmus I | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-020.02` | `↳ lauds_ps2` | Antiphona II & Psalmus II | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-020.03` | `↳ lauds_ps3` | Antiphona III & Psalmus III | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-020.04` | `↳ lauds_cant` | Antiphona IV & Canticum Veteris Testamenti | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-020.05` | `↳ lauds_ps5` | Antiphona V & Psalmus Laudate | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-030` | `capitulum` | Capítulum ad Laudes | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-035` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ) | `override_only` | `Proprium/Pascha` |
| `BRV-1942-H02-040` | `hymn` | Hymnus ad Laudes | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-050` | `versus` | Versus ad Laudes (℣. et ℟.) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-060` | `benedictus` | Antiphona ad Benedíctus & Canticum Zachariæ (Luc. 1:68–79) | `proper_daily` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H02-070` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `Ordinarium/Lauds|Psalterium` |
| `BRV-1942-H02-080` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `Proprium|Commune` |
| `BRV-1942-H02-085` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum / Tenebræ) | `override_only` | `Proprium/Quadragesima` |
| `BRV-1942-H02-090` | `commemorations_suffrage` | Commemorationes & Suffragium de omnibus Sanctis / Commemoratio de Cruce | `proper_daily` | `Proprium|Ordinarium/Lauds` |
| `BRV-1942-H02-095` | `defunctorum_finale` | Pater (secreto) · Psalmus 129 (De profúndis) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace | `override_only` | `Commune/Defunctorum` |
| `BRV-1942-H02-100` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ · (Antiphona B.M.V. si terminatur Chorus) | `fixed_ordinary` | `Ordinarium/Lauds` |

## Modular Slot-ID Combinations by Office Profile

| Kind | Slot Sequence (`BRV-1942-H02-...`) | Active Profiles |
|---|---|---|
| **Baseline** | `010 → 020 → 030 → 040 → 050 → 060 → 080 → 090 → 100` | `PRF-000`, `PRF-001`, `PRF-002`, `PRF-003`, `PRF-004`, `PRF-005`, `PRF-006`, `PRF-008`, `PRF-009`, `PRF-010P`, `PRF-012`, `PRF-012E`, `PRF-013` |
| Modular Variant | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090 → 100` | `PRF-007` |
| **Macroscopic Override** | `010 → 020 → 035 → 060 → 080 → 100` | `PRF-010` |
| **Macroscopic Override** | `020 → 060 → 085` | `PRF-011` |
| **Macroscopic Override** | `020 → 060 → 095` | `PRF-014` |
