# Digitizing the 1942 Breviarium Romanum: instructions

These are the working instructions for turning the four scanned volumes into text that can be prayed from and cited to the column and line. Each step has its inputs, the exact settings, what it produces, and a gate that must pass before the next step begins.

The figures that justify each setting are in `FINDINGS.md`, and the scripts are in `tools/ocr1942/`. Skills used (from `ai-skills-library`, chosen by the skills sweeper):

- `scan-to-classical-pdf`: leads the work.
- `kraken-htr`: line segmentation, with each line keeping its source position.
- `surya-marker-ocr`: layout and reading order where the column rule is faint.
- `post-ocr-repair`: deterministic repairs.

## 0. Ground rules

1. **The scans are the source.** Keep Desktop/1942 scan read-only. Every output keeps its volume, PDF page, printed page, column, line and pixel box, so any word can be checked against the image.
2. **Never correct towards Divinum Officium.** DO is used to find errors and to suggest repairs, never to replace text. A repair changes only the word that was read, and only when the rules in step 5 allow it. Where the 1942 printing genuinely differs from DO (FINDINGS §4), the 1942 reading stands.
3. **Log every change** with its before and after values, the rule that made it, and the time.
4. **Use pre-1955 Catholic sources only**, for checking and for the missing Martyrology.
5. **Run the work in this order.** The Psalter and Ordinary come first, because they are prayed daily. Then the Commune Sanctorum, then the Proper of the Season for the season in progress, then the rest of the Proper of Saints.

## 1. Inputs and page images

**Exclude the pages that are not from the 1942 printing.** Drop the 98 Divinum Officium printouts listed in `non_1942_pages.csv` from every step:

- Pars Aestiva PDF 623–666
- Pars Verna PDF 1051–1104

**Tag the two supplements** in Pars Aestiva with `source: "supplement"` and their own page numbers. Process them like any other page, but keep them apart from the 1942 printing:

- the 1950 Assumption, PDF 975–997
- the Immaculate Heart, PDF 1022–1028

**Extract each page image as it was scanned**, with no resampling:

```
pdfimages -j -f N -l N "pars-hiemalis.pdf" out/hiem-N
```

Each image is 2550 × 3299 px. Use `pdftoppm -r 400` only to make small crops for proofing.

**Crop to the book page.** The book page sits on the right of the letter-size scan. Threshold the grey image at Otsu's level and take the largest connected bright region inside the dark scanner bed. Pad the crop by 20 px. Record the crop box, so that every coordinate can be converted back to the original image.

**Deskew.** Measure the angle of the long horizontal rule under the running head. If no rule is found, use a Hough transform on the line baselines. Rotate when the angle is more than 0.15°, and record the angle. Gate: the angle left after rotation is under 0.05° on 50 sampled pages.

**Rescanning is not needed.** At about 755 ppi with colour kept, the scans already beat what OCR needs (300–400 ppi). Rescan a page only if it is cut off, blurred or creased, and log the reason. If you do rescan, use these settings:

- 600 ppi
- 24-bit colour, saved as lossless TIFF
- the book in a cradle, with glass flattening the page
- a grey card in the first frame of each session

## 2. Page layout

**Running head.** Find the head rule: a horizontal run of dark pixels at least 60% of the text width, in the top 12% of the page. Everything above it is the running head. Read the head separately (step 4) to get the printed page number and the date or feast. Check that page number against `printed_pages.csv`.

**Columns.** Find the column rule: a vertical dark run covering at least 70% of the body height, between 35% and 65% of the page width.

- If no rule is found, use the white gutter of minimum ink coverage, as in `tools/ocr1942/cols.py`.
- If there is neither a rule nor a gutter, the page has a single column. Typical cases are titles, the Ordinary's long rubrics, and the full-width litanies.
- Cut each column 6 px inside the rule, so the rule cannot be read as "I" or "|".

**Full-width blocks.** Detect block titles and headings that cross the column rule, and read them on their own, in their place in reading order. If the rule is faint, use `surya-marker-ocr` layout detection to decide the order.

**Reading order:** head, then any full-width block, then column a from top to bottom, then column b.

Gate: on 50 sampled pages, no line runs across both columns. Check by eye, using the crop images.

## 3. Red ink (rubrics, ℣, ℟, ✠)

1. Convert each column crop to HSV.
2. Count a pixel as red ink when its hue is ≤ 15° or ≥ 340°, its saturation is ≥ 0.35 and its value is between 0.25 and 0.95. Measure these limits once per volume on 20 rubric words and record them.
3. For each word box, compute `red_share` as the red-ink pixels divided by all ink pixels. Mark the word as a rubric when `red_share` is 0.35 or more. In the pilot this flagged 895 words, and they were the rubrics and the signs.
4. **Restore the signs.** A red token at the start of a line that reads as "Y.", "V.", "Yl.", "'Yl." or "11." becomes ℣. One that reads as "€.", "R;.", "~." or "X&." becomes ℟. A red cross-like token becomes ✠. A red "*" or "†" stays as it is: these are pause marks.

Gate: on 10 pages checked by hand, rubric flags are at least 98% correct, and so are sign restorations.

## 4. Reading the text

**Engine for the pilot and the first full pass.** Use Tesseract 5 with the Latin best model (`lat.traineddata` from tessdata_best). Read each column on its own, with the TSV output, so each word keeps its box and confidence:

```
tesseract col.png out -l lat --psm 6 --oem 1 -c preserve_interword_spaces=1 tsv
```

- In the pilot, this cut the word error rate with accents from 43–61% to 12–17%, or 6–12% after step 5.
- It takes about 3.2 seconds per page per core, so the whole edition takes about 5 hours on one core.

**Engine for production.** Use the same engine trained on this typeface. The model is the choice; the method is the same:

1. **Make ground truth.** Transcribe 300 lines, with accents and the exact ligatures. Draw them from all four volumes and from the Psalter, Proper, Commons and rubrics. Weight the sample towards the faults: æ, œ, ǽ, the accented vowels, ℣ and ℟, the decorated capitals (D-eus, C-um, K-yrie), small capitals, and italic rubrics. Hold back another 100 lines for testing.
2. **Train with Tesseract.** Fine-tune with tesstrain (`START_MODEL=lat`, `TESSDATA=tessdata_best`, about 400 iterations per 100 lines), then stop at the lowest error on the test lines.
3. **Or train with Kraken.** Segment with `kraken segment -bl` and train with `ketos train -f alto --load` from a Latin base model. Kraken's baseline segmentation keeps each line's polygon, and its ALTO output gives each line's position directly (`kraken-htr`).
4. **Decorated capitals.** Detect a drop cap as an ink block 2–3 lines tall at the start of a paragraph. Read it alone, with `--psm 10` or as a single glyph. Join it to the word that follows, so that "Eus" becomes "Deus".

Gate: the trained model beats the stock model on the 100 test lines and on the two hand-checked pages, with accents counted.

## 5. Repair (deterministic, logged)

Apply these rules in this order (`post-ocr-repair`). Each rule changes a word only when the result is in the DO Latin vocabulary and the word as read is not.

1. **Hyphen joining.** Join "word-" at a line end to the next line of the same column. At the foot of column a, continue to the top of column b; at the foot of column b, continue to the top of column a on the next page. Join "·" and "-" breaks the same way. Keep the original line break in the record.
2. **Ligature and glyph rules:**
   - re → æ and ce → æ inside a word: vitre → vitæ, crelo → cælo
   - z → æ at the end of a word: quz → quæ
   - rn → m: autern → autem
   - I → l: ilIo → illo
   - ii → ll
   - lE → Æ: lEterna → Æterna
   - a: → æ and o: → œ at the end of a word
3. **The learned repair table** (`learned_repairs.csv`, 2,559 pairs from aligning the text with DO). Apply a pair only when it is unambiguous: the corrected form must be the only one-letter correction found in the vocabulary.
4. **Accents.** Restore accents from DO's accented vocabulary of 69,555 forms (Dómine, sǽculum, allelúja), but only when one accented form makes up 80% or more of that word's uses. For the 11,498 forms with a competing accented spelling, keep the word unaccented and flag it `[OCR_CHECK]`.
5. **Anything else unknown** keeps its OCR reading and is flagged `[OCR_CHECK]`, with the nearest vocabulary word as a suggestion. It is never changed silently.

Gate: on the hand-checked pages, the repairs fix more errors than they introduce, and no repair touches a word that was right.

## 6. Structure and output

**One record per line:**

```json
{"volume":"pars-hiemalis","pdf_page":280,"printed_page":188,"source":"1942",
 "col":"a","line":14,"bbox":[412,1188,1630,1236],"rubric":false,
 "text":"Dómine, exáudi oratiónem meam.","ocr":"Domine, exaudi orationem meam.",
 "conf":91.4,"repairs":[{"rule":"accent","from":"Domine","to":"Dómine"}],"flags":[]}
```

- `bbox` is in pixels of the original page image.
- Keep one ALTO XML file per page beside the records, for viewers and for Kraken.

**Office units.** Split the text where the rubric headings fall: Ad Matutinum, Invitatorium, Hymnus, In I Nocturno, Lectio i, ℟ br., Capitulum, Oratio, Ad Laudes, Ad Primam and so on. The running head (date and feast) and the printed page tell you where each unit starts. Each unit lists the line records it was built from, so the reader can cite it as volume, printed page, column and lines.

**Linking to the calendar.** ordotools names the day's Office. The DO skeleton names the order of parts. Each part takes its text from the 1942 unit found at the place the rubrics point to, not from wherever matching words happen to turn up. If a part's 1942 unit cannot be found, the site says so, and does not fall back to DO text without marking it.

## 7. Proofing

**Proofing screen.** Show the column image strip beside the text, line for line. Highlight words marked `[OCR_CHECK]`, words with confidence below 60, and every repaired word.

**Who checks what:**
- The Ordinary, the Psalter and the Commons get two independent proofreaders. Disagreements go to Daniel.
- The Proper of the Season and of Saints get one proofreader, plus a 10% spot check.

**Sign-off.** A page is signed off when every highlighted word has been settled and both columns have been read through once.

**Gates per region:**
- **Word error rate, with accents, at most 0.5%** on an independent re-transcription of 2% of its pages, chosen at random.
- Rubric flags at least 99% correct.
- No merged columns.
- Every printed page number agrees with `printed_pages.csv`.

**Measuring progress.** After each region, re-run `pilot_eval.py`, `locate.py` and `prayable.py`. In `located_summary.json`, the share of each Hour located in the 1942 text should rise towards 100%.

## 8. Things kept outside the 1942 text

- **The Martyrology.** It is not in these volumes. Prime needs a pre-1955 Martyrologium Romanum, scanned and processed by the same steps.
- **Post-1942 supplements**: the Assumption (1950) and the Immaculate Heart. They carry their own `source` tag, and the reader shows where they come from.
- **The 2011 printouts.** They are excluded and never shown.

## 9. Time and cost

| Step | Machine time | Human time |
|---|---|---|
| Extraction, cropping, layout, colour | about 1 h | spot checks: 2 h |
| Tesseract best, whole edition | about 5 h on one core | — |
| Ground truth for training (400 lines) | — | about 6–8 h |
| Training and testing | about 2–4 h | 1 h |
| Repair and structure | under 1 h | — |
| Proofing | — | the bulk: about 3–6 min per page after training, so 260–530 h for 5,277 pages |

The proofing figures are estimates. Measure the real rate on the first region and revise them.
