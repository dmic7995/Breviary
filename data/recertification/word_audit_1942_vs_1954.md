# Word-by-Word Audit: 1942 Breviarium Romanum (`BRV-1942`) vs. 1954 Divino Afflatu (`BRV-1954`)

- **Generated:** `2027-01-01T04:27:08Z`
- **Method:** `difflib.SequenceMatcher` word-by-word comparison against 1954 Divino Afflatu reference texts (`sources/divinum-officium/web/www/horas/Latin/Psalterium/`)
- **Policy:** Strictly comparative audit (zero silent 1954 substitution into 1942).

## Surface Layer Summary

| Layer | Prayers Audited | Zero-OCR-Error Prayers | Reference Words | OCR Corruptions | Accent Slips | Valid 1942 Diffs |
|---|---:|---:|---:|---:|---:|---:|
| `corpus_1942` | 60 | 47 | 4715 | **64** | 9 | 40 |
| `docs_hours` | 40 | 40 | 1827 | **0** | 1 | 25 |
| `office_1942` | 52 | 43 | 3692 | **38** | 5 | 33 |

- **Raw line anomalies across `corpus_1942/Ordinarium/*.json`:** `4`

## Layer: `corpus_1942`

### `BRV-1954-H08-120.d` — Compline · Regina caeli & Oratio Deus qui per resurrectionem (Pars Verna p. 39) (`0` OCR, `1` accent)
- *[Accent]* 1954: `María` vs 1942: `Maria`

### `BRV-1954-P02-H08.Ps6` — Psalter_Compline_Feria_II · Feria II · Psalmus 6: Domine ne in furore (`3` OCR, `1` accent)
- **[OCR · replace]** 1954: `Dómine` vs 1942: `Es`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `Ks]`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `KS`
- *[Accent]* 1954: `Turbátus` vs 1942: `'Turbátus`

### `BRV-1954-P02-H08.Ps7` — Psalter_Compline_Feria_II · Feria II · Psalmus 7: Domine Deus meus in te speravi (`5` OCR, `0` accent)
- **[OCR · replace]** 1954: `Dómine` vs 1942: `sw`
- **[OCR · replace]** 1954: `synagóga` vs 1942: `syna óga`
- **[OCR · replace]** 1954: `Justum` vs 1942: `Psalmus ii een`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `a`
- **[OCR · replace]** 1954: `numquid` vs 1942: `num quid`

### `BRV-1954-P03-H08.Ps11` — Psalter_Compline_Feria_III · Feria III · Psalmus 11: Salvum me fac (`5` OCR, `1` accent)
- **[OCR · missing_in_1942]** 1954: `Salvum` vs 1942: ``
- **[OCR · replace]** 1954: `Dómine` vs 1942: `Dó M) mine`
- **[OCR · replace]** 1954: `diminútæ` vs 1942: `diminútze`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `quísque`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terre`
- *[Accent]* 1954: `veritátes` vs 1942: `veritates`

### `BRV-1954-P03-H08.Ps12` — Psalter_Compline_Feria_III · Feria III · Psalmus 12: Usquequo Domine (`1` OCR, `2` accent)
- **[OCR · replace]** 1954: `Úsquequo` vs 1942: `iæ`
- *[Accent]* 1954: `Úsquequo` vs 1942: `Usquequo`
- *[Accent]* 1954: `Úsquequo` vs 1942: `Usquequo`

### `BRV-1954-P03-H08.Ps15` — Psalter_Compline_Feria_III · Feria III · Psalmus 15: Conserva me (`1` OCR, `0` accent)
- **[OCR · missing_passage]** 1954: `Consérva me Dómine quóniam sperávi in te Dixi` vs 1942: `<NOT FOUND>`

### `BRV-1954-P04-H08.Ps33` — Psalter_Compline_Feria_IV · Feria IV · Psalmus 33: Benedicam Dominum (`5` OCR, `1` accent)
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `(x1`
- **[OCR · replace]** 1954: `vestræ` vs 1942: `vestre`
- **[OCR · replace]** 1954: `Iste` vs 1942: `Ipse`
- **[OCR · replace]** 1954: `Dóminus` vs 1942: `Dómi nus`
- **[OCR · missing_in_1942]** 1954: `esuriérunt inquiréntes autem Dóminum non minuéntur omni bono Veníte fílii audíte me timórem Dómini docébo vos Quis est homo qui vult vitam díligit dies vidére bonos Próhibe linguam tuam a malo et lábia tua ne loquántur dolum Divérte a malo et fac bonum inquíre pacem et perséquere eam Óculi Dómini super justos et aures ejus in preces eórum Vultus autem Dómini super faciéntes mala ut perdat de terra memóriam eórum Clamavérunt justi et Dóminus exaudívit eos et ex ómnibus tribulatiónibus eórum liberávit eos Juxta est Dóminus iis qui tribuláto sunt corde et húmiles spíritu salvábit Multæ tribulatiónes justórum et de ómnibus his liberábit eos Dóminus Custódit Dóminus ómnia ossa eórum unum ex his non conterétur Mors peccatórum péssima et qui odérunt justum delínquent Rédimet Dóminus ánimas servórum suórum et non delínquent omnes qui sperant in eo` vs 1942: ``
- *[Accent]* 1954: `Dóminum` vs 1942: `Dominum`

### `BRV-1954-P04-H08.Ps60` — Psalter_Compline_Feria_IV · Feria IV · Psalmus 60: Exaudi Deus (`4` OCR, `0` accent)
- **[OCR · replace]** 1954: `Exáudi` vs 1942: `(ew`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terra`
- **[OCR · replace]** 1954: `adícies` vs 1942: `adjícies`
- **[OCR · missing_in_1942]** 1954: `Pérmanet in ætérnum in conspéctu Dei misericórdiam et veritátem ejus quis requíret Sic psalmum dicam nómini tuo in sǽculum sǽculi ut reddam vota mea de die in diem` vs 1942: ``

### `BRV-1954-P05-H08.Ps69` — Psalter_Compline_Feria_V · Feria V · Psalmus 69: Deus in adjutorium (`2` OCR, `0` accent)
- **[OCR · replace]** 1954: `quærunt` vs 1942: `querunt`
- **[OCR · replace]** 1954: `Adjútor` vs 1942: `Adiutor`

### `BRV-1954-P05-H08.Ps70` — Psalter_Compline_Feria_V · Feria V · Psalmus 70: In te Domine speravi (`10` OCR, `0` accent)
- **[OCR · replace]** 1954: `In` vs 1942: `D`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `d Completorium`
- **[OCR · replace]** 1954: `adjútor` vs 1942: `adiutor`
- **[OCR · replace]** 1954: `Confundántur` vs 1942: `Psalmus ii (osten`
- **[OCR · replace]** 1954: `ánimæ` vs 1942: `ánima`
- **[OCR · replace]** 1954: `meæ` vs 1942: `mee`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tue`
- **[OCR · replace]** 1954: `quæ` vs 1942: `que`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terra`
- **[OCR · replace]** 1954: `ánima mea quam redemísti` vs 1942: `místi`

### `BRV-1954-P06-H08.Ps76` — Psalter_Compline_Feria_VI · Feria VI · Psalmus 76: Voce mea ad Dominum (`10` OCR, `1` accent)
- **[OCR · replace]** 1954: `Voce` vs 1942: `ni`
- **[OCR · replace]** 1954: `Dóminum` vs 1942: `Dó DA minum`
- **[OCR · replace]** 1954: `hæc` vs 1942: `hac`
- **[OCR · replace]** 1954: `Deus` vs 1942: `Psalmus ii D`
- **[OCR · replace]** 1954: `aquæ` vs 1942: `aqua`
- **[OCR · replace]** 1954: `aquæ` vs 1942: `aqua`
- **[OCR · replace]** 1954: `turbátæ` vs 1942: `turbáta`
- **[OCR · replace]** 1954: `sagíttæ` vs 1942: `sagítte`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tua`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tua`
- *[Accent]* 1954: `Étenim` vs 1942: `Etenim`

### `BRV-1954-P06-H08.Ps85` — Psalter_Compline_Feria_VI · Feria VI · Psalmus 85: Inclina Domine (`1` OCR, `0` accent)
- **[OCR · missing_passage]** 1954: `Inclína Dómine aurem tuam et exáudi me quóniam` vs 1942: `<NOT FOUND>`

### `BRV-1954-P07-H08.Ps87` — Psalter_Compline_Sabbato · Sabbato · Psalmus 87: Domine Deus salutis (`9` OCR, `1` accent)
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `Hey`
- **[OCR · replace]** 1954: `clamávi` vs 1942: `claSS mávi`
- **[OCR · replace]** 1954: `Æstimátus` vs 1942: `JEstimátus`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `tes`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `A j`
- **[OCR · replace]** 1954: `præ` vs 1942: `pre`
- **[OCR · replace]** 1954: `prævéniet` vs 1942: `pravéniet`
- **[OCR · replace]** 1954: `labóribus a` vs 1942: `latuae`
- **[OCR · missing_in_1942]** 1954: `tuæ` vs 1942: ``
- *[Accent]* 1954: `Tráditus` vs 1942: `'tráditus`

### `BRV-1954-P07-H08.Ps102` — Psalter_Compline_Sabbato · Sabbato · Psalmus 102: Benedic anima mea (`8` OCR, `0` accent)
- **[OCR · missing_in_1942]** 1954: `Bénedic` vs 1942: ``
- **[OCR · replace]** 1954: `quæ` vs 1942: `qua`
- **[OCR · accent_or_case]** 1954: `áquilæ` vs 1942: `aquilae`
- **[OCR · replace]** 1954: `cæli` vs 1942: `celi`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `Psalmus ii`
- **[OCR · replace]** 1954: `pater` vs 1942: `paQ ter`
- **[OCR · replace]** 1954: `fænum` vs 1942: `senum`
- **[OCR · replace]** 1954: `cælo` vs 1942: `czelo`

### `BRV-1954-H00-020` — Ante_Post · Oratio post Officium: Sacrosanctae (p. 35) (`0` OCR, `1` accent)
- *[Accent]* 1954: `Vírginis` vs 1942: `Virginis`

## Layer: `docs_hours`

### `BRV-1954-H08-120.d` — Compline · Regina caeli & Oratio Deus qui per resurrectionem (Pars Verna p. 39) (`0` OCR, `1` accent)
- *[Accent]* 1954: `María` vs 1942: `Maria`

## Layer: `office_1942`

### `BRV-1954-P03-H08.Ps11` — Psalter_Compline_Feria_III · Feria III · Psalmus 11: Salvum me fac (`5` OCR, `1` accent)
- **[OCR · missing_in_1942]** 1954: `Salvum` vs 1942: ``
- **[OCR · replace]** 1954: `Dómine` vs 1942: `Dó M) mine`
- **[OCR · replace]** 1954: `diminútæ` vs 1942: `diminútze`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `quísque`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terre`
- *[Accent]* 1954: `veritátes` vs 1942: `veritates`

### `BRV-1954-P03-H08.Ps12` — Psalter_Compline_Feria_III · Feria III · Psalmus 12: Usquequo Domine (`1` OCR, `2` accent)
- **[OCR · replace]** 1954: `Úsquequo` vs 1942: `iæ`
- *[Accent]* 1954: `Úsquequo` vs 1942: `Usquequo`
- *[Accent]* 1954: `Úsquequo` vs 1942: `Usquequo`

### `BRV-1954-P03-H08.Ps15` — Psalter_Compline_Feria_III · Feria III · Psalmus 15: Conserva me (`1` OCR, `0` accent)
- **[OCR · missing_passage]** 1954: `Consérva me Dómine quóniam sperávi in te Dixi` vs 1942: `<NOT FOUND>`

### `BRV-1954-P04-H08.Ps33` — Psalter_Compline_Feria_IV · Feria IV · Psalmus 33: Benedicam Dominum (`4` OCR, `1` accent)
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `(x1`
- **[OCR · replace]** 1954: `vestræ` vs 1942: `vestre`
- **[OCR · replace]** 1954: `Iste` vs 1942: `Ipse`
- **[OCR · missing_in_1942]** 1954: `esuriérunt inquiréntes autem Dóminum non minuéntur omni bono Veníte fílii audíte me timórem Dómini docébo vos Quis est homo qui vult vitam díligit dies vidére bonos Próhibe linguam tuam a malo et lábia tua ne loquántur dolum Divérte a malo et fac bonum inquíre pacem et perséquere eam Óculi Dómini super justos et aures ejus in preces eórum Vultus autem Dómini super faciéntes mala ut perdat de terra memóriam eórum Clamavérunt justi et Dóminus exaudívit eos et ex ómnibus tribulatiónibus eórum liberávit eos Juxta est Dóminus iis qui tribuláto sunt corde et húmiles spíritu salvábit Multæ tribulatiónes justórum et de ómnibus his liberábit eos Dóminus Custódit Dóminus ómnia ossa eórum unum ex his non conterétur Mors peccatórum péssima et qui odérunt justum delínquent Rédimet Dóminus ánimas servórum suórum et non delínquent omnes qui sperant in eo` vs 1942: ``
- *[Accent]* 1954: `Dóminum` vs 1942: `Dominum`

### `BRV-1954-P04-H08.Ps60` — Psalter_Compline_Feria_IV · Feria IV · Psalmus 60: Exaudi Deus (`4` OCR, `0` accent)
- **[OCR · replace]** 1954: `Exáudi` vs 1942: `(ew`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terra`
- **[OCR · replace]** 1954: `adícies` vs 1942: `adjícies`
- **[OCR · missing_in_1942]** 1954: `Pérmanet in ætérnum in conspéctu Dei misericórdiam et veritátem ejus quis requíret Sic psalmum dicam nómini tuo in sǽculum sǽculi ut reddam vota mea de die in diem` vs 1942: ``

### `BRV-1954-P05-H08.Ps69` — Psalter_Compline_Feria_V · Feria V · Psalmus 69: Deus in adjutorium (`2` OCR, `0` accent)
- **[OCR · replace]** 1954: `quærunt` vs 1942: `querunt`
- **[OCR · replace]** 1954: `Adjútor` vs 1942: `Adiutor`

### `BRV-1954-P05-H08.Ps70` — Psalter_Compline_Feria_V · Feria V · Psalmus 70: In te Domine speravi (`10` OCR, `0` accent)
- **[OCR · replace]** 1954: `In` vs 1942: `quot`
- **[OCR · extra_in_1942]** 1954: `` vs 1942: `d Completorium`
- **[OCR · replace]** 1954: `adjútor` vs 1942: `adiutor`
- **[OCR · replace]** 1954: `Confundántur` vs 1942: `Psalmus ii (osten`
- **[OCR · replace]** 1954: `ánimæ` vs 1942: `ánima`
- **[OCR · replace]** 1954: `meæ` vs 1942: `mee`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tue`
- **[OCR · replace]** 1954: `quæ` vs 1942: `que`
- **[OCR · replace]** 1954: `terræ` vs 1942: `terra`
- **[OCR · replace]** 1954: `ánima mea quam redemísti` vs 1942: `místi`

### `BRV-1954-P06-H08.Ps76` — Psalter_Compline_Feria_VI · Feria VI · Psalmus 76: Voce mea ad Dominum (`10` OCR, `1` accent)
- **[OCR · replace]** 1954: `Voce` vs 1942: `ni`
- **[OCR · replace]** 1954: `Dóminum` vs 1942: `Dó DA minum`
- **[OCR · replace]** 1954: `hæc` vs 1942: `hac`
- **[OCR · replace]** 1954: `Deus` vs 1942: `Psalmus ii D`
- **[OCR · replace]** 1954: `aquæ` vs 1942: `aqua`
- **[OCR · replace]** 1954: `aquæ` vs 1942: `aqua`
- **[OCR · replace]** 1954: `turbátæ` vs 1942: `turbáta`
- **[OCR · replace]** 1954: `sagíttæ` vs 1942: `sagítte`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tua`
- **[OCR · replace]** 1954: `tuæ` vs 1942: `tua`
- *[Accent]* 1954: `Étenim` vs 1942: `Etenim`

### `BRV-1954-P06-H08.Ps85` — Psalter_Compline_Feria_VI · Feria VI · Psalmus 85: Inclina Domine (`1` OCR, `0` accent)
- **[OCR · missing_passage]** 1954: `Inclína Dómine aurem tuam et exáudi me quóniam` vs 1942: `<NOT FOUND>`

