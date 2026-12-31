# Prime — Canonical Serialized Skeleton (`BRV-1942-H03`)

- **Latin:** Ad Primam
- **1942 Ordinarium Source:** Pars Hiemalis, pp. 14–20
- **Rubrics:** Pre-1955 *Divino Afflatu* (`ordotools`)
- **Baseline Slot Combination (`BRV-1942-PRF-000`):** `010 → 020 → 030.01 → 030.02 → 040 → 050 → 070 → 080.01 → 080.02 → 080.03 → 080.04`

## All Serialized Slots

| Serial ID | Slot | Liturgical Element | Mutability | Source Layer |
|---|---|---|---|---|
| `BRV-1942-H03-010` | `opening_secret` | Pater, Ave, Credo (secreto) · ℣. Deus, in adjutórium · Glória · Allelúja / Laus tibi | `seasonal_ordinary` | `Ordinarium/Prime` |
| `BRV-1942-H03-020` | `hymn` | Hymnus: Jam lucis orto sídere (cum Doxologia temporis) | `fixed_with_doxology` | `Ordinarium/Prime` |
| `BRV-1942-H03-030` | `psalmody` | Antiphona, Psalmi ad Primam & Symbolum Athanasianum (quando præscribitur) | `proper_or_psalter` | `Proprium|Psalterium|Ordinarium/Prime` |
| `BRV-1942-H03-030.01` | `↳ prime_antiphon` | Antiphona ad Primam (1a Laudum in Festis, alias de Psalterio) | `proper_or_psalter` | `Proprium|Psalterium|Ordinarium/Prime` |
| `BRV-1942-H03-030.02` | `↳ prime_psalms` | Psalmi ad Primam (3 Psalmi/Divisiones juxta Schema A vel B) | `weekly_psalter` | `Proprium|Psalterium|Ordinarium/Prime` |
| `BRV-1942-H03-030.03` | `↳ athanasian_creed` | Symbolum S. Athanasii: Quicúmque vult (Dominicis post Epiph./Pent. et Trinitatis) | `conditional_ordinary` | `Proprium|Psalterium|Ordinarium/Prime` |
| `BRV-1942-H03-040` | `capitulum` | Capítulum: Regi sæculórum (Dominica/Festa) vel Pacem et veritátem (Feria) | `scheme_ordinary` | `Ordinarium/Prime` |
| `BRV-1942-H03-045` | `haec_dies` | Antiphona: Hæc dies, quam fecit Dóminus (loco Capituli et Resp. brevis in Octava Paschæ) | `override_only` | `Proprium/Pascha` |
| `BRV-1942-H03-050` | `responsorium_breve` | Responsorium breve: Christe, Fili Dei vivi (cum Versu mutabili mtv) & ℣. Exsúrge, Christe | `seasonal_ordinary` | `Ordinarium/Prime` |
| `BRV-1942-H03-060` | `preces` | Preces Dominicales vel Feriales (Kyrie, Pater, Credo, Confíteor, Misereátur, Indulgéntiam) | `conditional_ordinary` | `Ordinarium/Prime` |
| `BRV-1942-H03-070` | `oratio` | Dóminus vobíscum · Oratio: Dómine Deus omnípotens · Benedicámus Dómino | `fixed_ordinary` | `Ordinarium/Prime` |
| `BRV-1942-H03-075` | `triduum_finale` | Christus factus est · Pater (secreto) · Psalmus 50 (Miserére) · Oratio Réspice, quǽsumus (Sacrum Triduum) | `override_only` | `Proprium/Quadragesima` |
| `BRV-1942-H03-080` | `officium_capituli` | Officium Capituli (Martyrologium, Pretiósa, Sancta María, Dirígere, Lectio brevis, Conclusio) | `seasonal_or_proper` | `Ordinarium/Prime|Proprium|External_Martyrologium` |
| `BRV-1942-H03-080.01` | `↳ martyrologium` | Martyrologium (ex libro separato Martyrologii Romani) | `external_martyrology` | `Ordinarium/Prime|Proprium|External_Martyrologium` |
| `BRV-1942-H03-080.02` | `↳ pretiosa_dirigere` | Pretiósa · Sancta María · Deus in adjutórium (ter) · Réspice · Dirígere et sanctificáre | `fixed_ordinary` | `Ordinarium/Prime|Proprium|External_Martyrologium` |
| `BRV-1942-H03-080.03` | `↳ lectio_brevis` | Jube, domne · Benedictio (Dies et actus) · Lectio Brevis (de Tempore vel de Festo) | `seasonal_or_proper` | `Ordinarium/Prime|Proprium|External_Martyrologium` |
| `BRV-1942-H03-080.04` | `↳ prime_conclusion` | Adjutórium nostrum · Benedícite · Dóminus nos benedícat | `fixed_ordinary` | `Ordinarium/Prime|Proprium|External_Martyrologium` |

## Modular Slot-ID Combinations by Office Profile

| Kind | Slot Sequence (`BRV-1942-H03-...`) | Active Profiles |
|---|---|---|
| **Baseline** | `010 → 020 → 030.01 → 030.02 → 040 → 050 → 070 → 080.01 → 080.02 → 080.03 → 080.04` | `PRF-000`, `PRF-001`, `PRF-009`, `PRF-010P`, `PRF-012`, `PRF-012E`, `PRF-013` |
| Modular Variant | `010 → 020 → 030.01 → 030.02 → 040 → 050 → 060 → 070 → 080.01 → 080.02 → 080.03 → 080.04` | `PRF-002`, `PRF-003`, `PRF-005`, `PRF-006`, `PRF-007`, `PRF-008` |
| Modular Variant | `010 → 020 → 030.01 → 030.02 → 030.03 → 040 → 050 → 060 → 070 → 080.01 → 080.02 → 080.03 → 080.04` | `PRF-004` |
| **Macroscopic Override** | `010 → 020 → 030.01 → 030.02 → 045 → 070 → 080.01 → 080.02 → 080.03 → 080.04` | `PRF-010` |
| **Macroscopic Override** | `030.02 → 075` | `PRF-011` |
| **Macroscopic Override** | `030.02 → 070` | `PRF-014` |
