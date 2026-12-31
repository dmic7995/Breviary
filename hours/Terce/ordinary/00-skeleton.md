# Terce — Canonical Serialized Skeleton (`BRV-1942-H04`)

- **Latin:** Ad Tertiam
- **1942 Ordinarium Source:** Pars Hiemalis, pp. 20–21
- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)
- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `010 → 020 → 030 → 040 → 050 → 070 → 080`

## All Serialized Slots

| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |
|---|---|---|---|---|
| `BRV-1942-H04-010` | `opening_secret` | Pater, Ave (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `Ordinarium/Terce` |
| `BRV-1942-H04-020` | `hymn` | Hymnus: Nunc Sancte nobis Spíritus (vel Veni Creator in Pentecoste; cum Doxologia) | `fixed_with_doxology` | `Ordinarium/Terce|Proprium` |
| `BRV-1942-H04-030` | `psalmody` | Antiphona (2a Laudum in Festis) & 3 Divisiones Psalmorum | `proper_or_psalter` | `Proprium|Psalterium` |
| `BRV-1942-H04-040` | `capitulum` | Capítulum ad Tertiam (ut ad Laudes) | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H04-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `Proprium/Pascha` |
| `BRV-1942-H04-050` | `responsorium_breve` | Responsorium breve & Versus ad Tertiam | `proper_or_psalter` | `Proprium|Commune|Psalterium` |
| `BRV-1942-H04-060` | `preces` | Preces Feriales (quando præscribuntur) | `conditional_ordinary` | `Ordinarium/Terce` |
| `BRV-1942-H04-065` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `Proprium/Quadragesima` |
| `BRV-1942-H04-070` | `oratio` | Dóminus vobíscum · Oratio (Collecta diei) | `proper_daily` | `Proprium|Commune` |
| `BRV-1942-H04-080` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Fidélium ánimæ | `fixed_ordinary` | `Ordinarium/Terce` |

## Modular Slot-ID Combinations by Office Profile

| Kind | Slot Sequence (`BRV-1942-H04-...`) | Active Profiles |
|---|---|---|
| **Baseline** | `010 → 020 → 030 → 040 → 050 → 070 → 080` | `PRF-000`, `PRF-001`, `PRF-002`, `PRF-003`, `PRF-004`, `PRF-005`, `PRF-006`, `PRF-008`, `PRF-009`, `PRF-010P`, `PRF-012`, `PRF-012E`, `PRF-013` |
| Modular Variant | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080` | `PRF-007` |
| **Macroscopic Override** | `010 → 020 → 030 → 045 → 070 → 080` | `PRF-010` |
| **Macroscopic Override** | `030 → 065` | `PRF-011` |
| **Macroscopic Override** | `030 → 070` | `PRF-014` |
