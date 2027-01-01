# Compline — Canonical Serialized Skeleton (`BRV-1942-H08`)

- **Latin:** Ad Completorium
- **1942 Ordinarium Source:** Pars Hiemalis, pp. 30–35 · Pars Verna, p. 39 · Pars Aestiva, p. 28
- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)
- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090 → 100 → 110 → 120`

## All Serialized Slots

| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |
|---|---|---|---|---|
| `BRV-1942-H08-010` | `benedictio` | ℣. Jube, domne, benedícere · Benedictio: Noctem quiétam et finem perféctum | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-020` | `lectio_brevis` | Lectio brevis: Fratres: Sóbrii estóte, et vigiláte (1 Petr. 5:8–9) | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-030` | `confiteor` | Adjutórium nostrum · Pater (secreto) · Confíteor · Misereátur · Indulgéntiam · Convérte nos | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-040` | `deus_in_adjutorium` | ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-050` | `psalmody` | Antiphona (Miserére / Allelúja T.P.) & 3 Psalmi ad Completorium (Completorium A vel B) | `weekly_psalter` | `Psalterium|Ordinarium/Compline` |
| `BRV-1942-H08-060` | `hymn` | Hymnus: Te lucis ante términum (cum Doxologia vespertina) | `fixed_with_doxology` | `Ordinarium/Compline` |
| `BRV-1942-H08-070` | `capitulum` | Capítulum: Tu autem in nobis es, Dómine (Jerem. 14:9) | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-075` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Hymni, Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `Proprium/Pascha` |
| `BRV-1942-H08-080` | `responsorium_breve` | Responsorium breve: In manus tuas, Dómine · ℣. Custódi nos, Dómine | `seasonal_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-090` | `nunc_dimittis` | Antiphona Salva nos & Canticum Simeónis (Nunc dimíttis, Luc. 2:29–32) | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-100` | `preces_and_oratio` | Preces Dominicales (quando præscribuntur) · Dóminus vobíscum · Oratio: Vísita, quǽsumus, Dómine | `conditional_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-105` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `Proprium/Quadragesima` |
| `BRV-1942-H08-110` | `conclusion` | Dóminus vobíscum · Benedicámus Dómino · Benedícat et custódiat nos omnípotens et miséricors Dóminus | `fixed_ordinary` | `Ordinarium/Compline` |
| `BRV-1942-H08-120` | `marian_antiphon` | Antiphona Finalis B.M.V. pro Tempore (Alma Redemptóris / Ave Regína / Regína cæli / Salve Regína) & Divínum auxílium | `seasonal_proper` | `Ordinarium/Compline` |

## Modular Slot-ID Combinations by Office Profile

| Kind | Slot Sequence (`BRV-1942-H08-...`) | Active Profiles |
|---|---|---|
| **Baseline** | `010 → 020 → 030 → 040 → 050 → 060 → 070 → 080 → 090 → 100 → 110 → 120` | `PRF-000`, `PRF-001`, `PRF-002`, `PRF-003`, `PRF-004`, `PRF-005`, `PRF-006`, `PRF-007`, `PRF-008`, `PRF-009`, `PRF-010P`, `PRF-012`, `PRF-012E`, `PRF-013` |
| **Macroscopic Override** | `010 → 020 → 030 → 040 → 050 → 075 → 090 → 100 → 110 → 120` | `PRF-010` |
| **Macroscopic Override** | `030 → 050 → 090 → 105` | `PRF-011` |
| **Macroscopic Override** | `050 → 090 → 100` | `PRF-014` |
