# Vespers — Canonical Serialized Skeleton (`BRV-1942-H07`)

- **Latin:** Ad Vesperas
- **1942 Ordinarium Source:** Pars Hiemalis, pp. 26–30
- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)
- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `010 → 020 → 030 → 040 → 050 → 060 → 080 → 090 → 100`

## All Serialized Slots

| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |
|---|---|---|---|---|
| `BRV-1942-H07-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `Ordinarium/Vespers` |
| `BRV-1942-H07-020` | `psalmody` | 5 Antiphonæ et 5 Psalmi ad Vesperas (I vel II Vesperæ) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-020.01` | `↳ vesp_ps1` | Antiphona I & Psalmus I | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-020.02` | `↳ vesp_ps2` | Antiphona II & Psalmus II | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-020.03` | `↳ vesp_ps3` | Antiphona III & Psalmus III | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-020.04` | `↳ vesp_ps4` | Antiphona IV & Psalmus IV | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-020.05` | `↳ vesp_ps5` | Antiphona V & Psalmus V (e.g. Ps. 116 / 138 / 147 in Festis) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-030` | `capitulum` | Capítulum ad Vesperas (vel a Capítulo de sequenti in concurrentia) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-035` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli, Hymni et Versus in Octava Paschæ) | `override_only` | `Proprium/Pascha` |
| `BRV-1942-H07-040` | `hymn` | Hymnus ad Vesperas (cum Doxologia vespertina) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-050` | `versus` | Versus ad Vesperas (I Vesp: [Versum 1] / II Vesp: [Versum 3]) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-060` | `magnificat` | Antiphona ad Magníficat & Canticum B. Mariæ Virg. (Luc. 1:46–55) | `proper_daily` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H07-070` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `Ordinarium/Vespers` |
| `BRV-1942-H07-080` | `oratio` | Dóminus vobíscum · Oratio (Collecta) | `proper_daily` | `Proprium|Commune` |
| `BRV-1942-H07-085` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `Proprium/Quadragesima` |
| `BRV-1942-H07-090` | `commemorations_suffrage` | Commemorationes (concurrentia) & Suffragium | `proper_daily` | `Proprium|Ordinarium/Vespers` |
| `BRV-1942-H07-095` | `defunctorum_finale` | Pater (secreto) · Psalmus 145 (Lauda ánima mea) · Oratio Fidélium · ℣. Réquiem ætérnam · ℣. Requiéscant in pace | `override_only` | `Commune/Defunctorum` |
| `BRV-1942-H07-100` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `Ordinarium/Vespers` |

## Modular Slot-ID Combinations by Office Profile

| Kind | Slot Sequence (`BRV-1942-H07-...`) | Active Profiles |
|---|---|---|
| **Baseline** | `010 → 020 → 030 → 040 → 050 → 060 → 080 → 090 → 100` | `PRF-000`, `PRF-001`, `PRF-002`, `PRF-003`, `PRF-004`, `PRF-005`, `PRF-006`, `PRF-008`, `PRF-009`, `PRF-010P`, `PRF-012`, `PRF-012E`, `PRF-013` |
| Modular Variant | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090 → 100` | `PRF-007` |
| **Macroscopic Override** | `010 → 020 → 035 → 060 → 080 → 100` | `PRF-010` |
| **Macroscopic Override** | `020 → 060 → 085` | `PRF-011` |
| **Macroscopic Override** | `020 → 060 → 095` | `PRF-014` |
