# Findings from the second pass

This pass read the four scanned volumes in Desktop/1942 scan on the Mac directly, rather than the site's exported data. It measured accuracy against pages transcribed by hand, located every error by column and line, and compared the Divinum Officium (DO) texts of 1939 and 1954 with the 1942 printing.

Each figure below names the file or script it comes from. Every file is in `data/recertification/ocr_1942/` or `tools/ocr1942/` in the Breviary repo. Locations are given as volume, PDF page, printed page, column and line. Column a is the left column and column b the right; lines are counted from the top of the column, below the running head.

## 1. What the scans are

| | Pars Hiemalis | Pars Verna | Pars Aestiva | Pars Autumnalis |
|---|---|---|---|---|
| PDF pages | 1,347 | 1,454 | 1,366 | 1,208 |
| File size | 470 MB | 495 MB | 464 MB | 426 MB |
| Pages of the 1942 printing | 1,347 | 1,400 | 1,322 | 1,208 |
| Pages not from the 1942 printing | 0 | 54 | 44 | 0 |
| Printed page known (head or neighbours) | 1,254 | 1,365 | 1,287 | 1,173 |

- **The scans.** Every page is a 2550 × 3299 px colour JPEG, about 300 KB each, made with a CanoScan 8800F. The text layer came from Adobe Acrobat 8 Paper Capture, dated 22 December 2020. The book page occupies the right part of a letter-size image, which works out to about 755 pixels per inch at the book's size. Because the images are in colour, the red rubrics survive and can be separated from the black text.
- **No pages are missing.** The first audit reported 2,258 pages "missing from the site's data". All of them exist in the PDFs, and all of them have text: 1.7 million words across the four volumes, with one near-empty page per volume. They were never exported to the site's data. Nothing needs to be rescanned to recover them.
- **Mixed columns came from the export, not the OCR.** The Acrobat text layer stores a box for every word. Splitting each page at the column rule or the gutter works on 5,054 of 5,375 pages (`tools/ocr1942/extract.py`). This alone cut the pages graded "columns mixed" from 519 to 316, with no new OCR.
- **Pages that are not from the 1942 printing** are listed in `non_1942_pages.csv`:
  - **98 pages of printouts.** Divinum Officium web pages stamped 30–31 May 2011, for the feast of the Queenship of the Blessed Virgin (instituted in 1954). They sit at Pars Aestiva PDF 623–666 and Pars Verna PDF 1051–1104. They are now excluded from every measure, and the same must be done in production.
  - **Two printed supplements bound into Pars Aestiva.** Unlike the printouts, these are typeset and paginated on their own:
    - The new Office of the Assumption, PDF 975–997, printed pages 1–24. It ends with "Approbatio novi Officii". Its collect "Omnipotens sempiterne Deus, qui immaculatam Virginem Mariam, Filii tui genitricem, corpore et anima ad caelestem gloriam assumpsisti" is at PDF 991, column a, about line 20.
    - The Feast of the Immaculate Heart of the Blessed Virgin, 22 August, PDF 1022–1028. It ends with the decree Urbis et Orbis extending the feast to the universal Church (PDF 1028).

    Both postdate 1942 but are still before 1955. They must be tagged as supplements, not silently counted as 1942 text.
- **The Martyrology is not in these volumes.** Prime's Martyrology needs a separate Martyrologium Romanum before 1955.

## 2. How accurate the text really is

**Hand-checked pages.** I transcribed two pages in full, word by word and with accents, from the 400 dpi crops:

- Pars Hiemalis PDF 280, printed page 188, 266 words: `truth_hiemalis_p280.txt`
- Pars Aestiva PDF 895, printed page 817, 279 words: `truth_aestiva_p895.txt`

The table gives the word error rate on each page. The first figure counts letters only; the second also counts accents.

| Pipeline | Hiemalis p. 188 | Aestiva p. 817 |
|---|---|---|
| Acrobat 8 text layer, as on the site | 12.0% / 42.9% | 25.8% / 61.3% |
| Acrobat, with accents and æ restored | 10.5% / 12.8% | 20.8% / 31.2% |
| Tesseract 5, Latin fast model | 10.5% / 15.0% | — |
| Tesseract 5, Latin best model | 6.8% / 11.7% | 11.5% / 16.5% |
| Tesseract best, with accents and æ restored | **5.6% / 6.4%** | **10.0% / 11.8%** |

- **The text layer drops nearly every accent and misreads the ligatures.** With accents counted, between two and three words in five are wrong.
- **The best pipeline cuts the error rate by roughly four to seven times**, but it still leaves one word in 9–16 wrong. That is not good enough to pray from without proofing.
- **The remaining errors are of a few kinds** (`tools/ocr1942/pilot_eval.py`):
  - æ read as z ("quz", "duz")
  - œ dropped
  - decorated capitals misread ("MS" for CUM, "Ix" for Kyrie)
  - ℣ and ℟ read as "Y.", "€." or "X&."
  - single-letter slips ("alleIíja", "Offieio")

  A model trained on this typeface fixes most of these (section 3 of the instructions).
- **Two pages are a small sample**: 545 words in all. They are enough to rank the pipelines, but not to state an error rate for the whole edition. The instructions call for 20 hand-checked pages, chosen across sections, before production.

**Text alignment.** A second measure aligns each page with DO's Latin: 4,768 pages aligned. On word accuracy of the text layer, the 10th percentile was 52%, the median 70% and the 90th percentile 82%. This measure tops out at about 70% even on correct text, because the editions differ and rubrics have nothing to align with. So it ranks pages but does not give true accuracy.

**Pilot re-read.** The pilot covered 20 pages of the Advent ferias, Pars Hiemalis PDF 264–283. These are region 11 of the first report (`pilot.py`, `pilot_eval.py`).

| Pipeline | Aligned accuracy | Unknown words | Time for 20 pages |
|---|---|---|---|
| Acrobat text layer | 64.9% | 9.1% | — |
| Acrobat with learned repairs | 67.1% | 5.4% | — |
| Tesseract fast | 69.1% | 4.3% | 37 s |
| Tesseract best | 69.4% | 4.3% | 63 s |
| Tesseract best with learned repairs | 69.8% | 3.7% | — |

- **Colour detection found the rubrics.** 895 words were flagged as printed in red, and they were the rubrics and the ℣/℟ signs.
- **Tesseract was unsure of 307 of the 6,360 words**, giving them confidence below 60. Its mean confidence was 90.3. Those 307 words are the ones to proof first.

## 3. Where the errors are, by column and line

Every unknown word in the four volumes has been located: 201,020 of them, with the printout pages and pure numbers excluded. The files are `locations/pars-*.csv.gz`, with the columns volume, pdf_page, printed_page, col, line, ocr, class and suggestion. Lost accents are not counted here.

| Kind of error | Count | Share | Fix |
|---|---|---|---|
| Unknown, needs the scan | 103,456 | 51.5% | Re-read the column |
| Has a known correction from alignment | 54,967 | 27.3% | Automatic, checked against the lexicon |
| Sign or initial misread (digits or symbols inside a word) | 33,160 | 16.5% | Colour and glyph rules, then re-read |
| æ read as "re" | 4,908 | 2.4% | Automatic |
| m read as "rn" | 1,482 | 0.7% | Automatic |
| æ read as "ce" | 1,467 | 0.7% | Automatic |
| l read as I | 1,110 | 0.6% | Automatic |
| Decorated initial dropped | 412 | 0.2% | Re-read the initial |
| ll read as "ii" | 58 | 0.0% | Automatic |

Examples, each with its citation:

- Pars Aestiva, PDF 42, printed page 8, column a, line 28: "sceculum", to be corrected to "sǽculum".
- Pars Aestiva, PDF 3 (front matter), column a, line 16: "perrnissiones", to be corrected to "permissiones".

The unknown-word rate is very even from volume to volume: Hiemalis 12.0%, Verna 12.0%, Aestiva 11.8%, Autumnalis 12.4%. The worst pages each have at least 150 words, and about a third of their words are unknown:

| Volume | PDF page | Printed page | Unknown words | Share | Running head as scanned |
|---|---|---|---|---|---|
| Autumnalis | 706 | 672 | 115 | 36% | Die 19 Octobris – S. Petri de Alcantara |
| Verna | 1431 | [295] | 85 | 34% | Litaniae de sanctissimo Nomine Jesu |
| Autumnalis | 526 | 492 | 117 | 34% | Sabbato post Nativitatem B. Mariae V. |
| Aestiva | 686 | 608 | 106 | 33% | Die 11 Junii – S. Barnabae |
| Aestiva | 558 | 524 | 109 | 33% | Dominica V Augusti |
| Autumnalis | 63 | 29 | 102 | 33% | Post singulas Horas |
| Hiemalis | 1152 | [112] | 93 | 32% | Commune Virginum |
| Autumnalis | 1086 | [171] | 99 | 32% | In Octava Dedicationis Ecclesiae |

**Printed pages.** The page printed on the book page differs from the PDF page number, and the difference changes within each volume. The Commune Sanctorum has its own bracketed numbering, and the supplements have theirs. The full map is in `printed_pages.csv`. The printed number is known for 5,052 of the 5,277 pages that are not printouts: 4,000 read directly from the running head, the rest filled in from their neighbours.

| Volume | PDF pages | Printed page |
|---|---|---|
| Hiemalis | 93–1036 | PDF − 92 |
| Hiemalis | 1037–1347 | [PDF − 1036] to [PDF − 1040], Commune |
| Verna | 35–1050 | PDF − 34 |
| Verna | 1051–1104 | 2011 printouts, excluded |
| Verna | 1105–1133 | PDF − 88 |
| Verna | 1134–1454 | [PDF − 1132] to [PDF − 1136], Commune |
| Aestiva | 35–622 | PDF − 34 |
| Aestiva | 623–666 | 2011 printouts, excluded |
| Aestiva | 667–974 | PDF − 78 |
| Aestiva | 975–997 | supplement, pages 2–24 |
| Aestiva | 998–1021 | PDF − 102 |
| Aestiva | 1022–1028 | supplement, pages 1–7 |
| Aestiva | 1029–1068 | PDF − 109 |
| Aestiva | 1069–1366 | [PDF − 1068] to [PDF − 1072], Commune |
| Autumnalis | 35–911 | PDF − 34 |
| Autumnalis | 912–1208 | [PDF − 911] to [PDF − 915], Commune |

The map was rebuilt on 30 December by `tools/ocr1942/printed_map.py`. The first version, from `locate.py`, started the Commune 50 pages too late in Hiemalis (at PDF 1087, not 1037) and 38 too late in Verna (1172, not 1134). It also misnumbered the first page of the Immaculate Heart supplement and four pages where pairs of running heads had been misread. 129 pages changed.

## 4. Edition register: 1939, 1954 and the 1942 printing

DO was built for every day from December 2026 to November 2027 under both its "Divino Afflatu – 1939" and "Divino Afflatu – 1954" rubrics (`tools/ocr1942/build1939.py`, `register.py`). They differ in some way on 74 days. They differ substantially, with less than 60% of the words shared, in 130 parts on 20 days (`edition_register.csv`). For each of those parts, the 1942 text was searched for both readings.

**On three days the 1954 rubrics give a different Office:**

| Date | DO 1939 | DO 1954 | What the scans hold |
|---|---|---|---|
| 5 June 2027 | S. Bonifatii, Duplex | B. M. V. Reginae, Duplex II cl. | Boniface: the 1939 reading matched in 6 parts, 13 were too close to call. The Queenship pages are the 2011 printouts, not the 1942 printing. |
| 22 Aug. 2027 | Dominica XIV post Pentecosten | Immaculati Cordis B. M. V., Duplex II cl. | The bound-in Immaculate Heart supplement (Aestiva PDF 1022–1028) carries the feast. |
| 3 Sep. 2027 | Feria | S. Pii X, Duplex | Feria: the 1939 reading matched in 8 parts, 10 were too close to call. The 1942 volumes have no Office of St Pius X. |

**Collects of popes.** The 1942 text agrees with DO's 1954 reading, not its 1939 one, for the collects of these papal saints:

- Soter and Caius, 22 April: 5 of 5 parts. The matching text is at Pars Verna PDF 880, column a, line 12.
- Cletus and Marcellinus, 26 April: 5 of 5.
- Zephyrinus, 26 August: 5 of 5.
- Clement, 23 November: 4 of 4.

So DO's 1939 version is not simply "the 1942 edition" either.

**The Assumption.** The scanned Pars Aestiva holds the 1950 Office in its supplement. The 1954 reading matched in 6 of its 11 differing parts, against 1 for 1939.

**Too close to call.** For 77 of the 130 differing parts, the current text cannot tell the two readings apart. These need checking again after the re-read.

So no single DO version is the 1942 printing. The 1954 rubrics with three exceptions (Queenship, Pius X, and anything later than the supplements) come closest to the book as it was scanned.

## 5. How much of each day is already in the 1942 text

For every Hour of every day from December 2026 to November 2027, each part of the Office was searched for in the 1942 text. A part counts as located when 60% or more of its words are found in runs of three words or more (`prayable.py`, `located_summary.json`, `located_do1954.csv.gz`).

This is a lower bound. Today's errors break the runs, so a correct page can still fail to match. A match also shows that the text is in the books, not that it is printed for that day.

| Hour | Median share of words located | Hours with 60% or more located |
|---|---|---|
| Matins | 62% | 83% |
| Lauds | 59% | 31% |
| Prime | 56% | 10% |
| Terce | 59% | 18% |
| Sext | 58% | 10% |
| None | 58% | 18% |
| Vespers | 55% | 6% |
| Compline | 62% | 88% |

The monthly medians all fall between 57% and 60%. Matins and Compline do well because their long psalms and lessons survive OCR noise. The short parts of the other Hours, such as antiphons, chapters and versicles, do not. Until the volumes are re-read, no Hour can be prayed from verified 1942 text.
