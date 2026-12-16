# E-004 language review sheet (for the user)

Prepared 2026-12-16. Nothing in Part A of this sheet was filled in by AI. The review itself is yours; this
sheet only lays out the rows and the criteria.

**Filled 2026-12-16:** the user's answers are in `E-004_review_sheet.csv` (this file's tables stay blank). The user
gave A1 in their own words (quoted in column A3); Claude mapped them to the labels. A2 and B1 are the user's
answers as given. Tally: RECON-005.

**Claim under review (E-004, HYPOTHESIS):** the starter samples are *not* parallel line by line: 1 of 10 Hindi
lines (partially) matches the English line at the same index, and 5 of 10 have no English counterpart anywhere.
It rests only on English glosses of the Hindi that Claude produced in RECON-001; no human has checked them.

**Sources:** `corpus_sample/hin_sample.txt` (SHA-256 8c3c668744b3ae971a7be645201746e6da98810a55014055d2d6e1658ae8f4da) and
`corpus_sample/eng_sample.txt` (SHA-256 a9a232fdaab367df3eae3476d84bb91ed092d76f32fd0b4bb54ce4f8802473ed), 10 lines each.
Row `Snn` = line nn of both files. The text below is copied from the files by a script, unedited; `␣␣` marks the
two places with a double space (English line 7, Hindi line 10), which are in the original files.

**Where to record answers:** `E-004_review_sheet.csv` (same ids), or annotate this file.

## Part A: your judgment (do this first, before reading Part B)

**A1. Same-line judgment.** Is the English line on the same row an acceptable translation of the Hindi line?
- `acceptable`: same meaning; small differences of wording or detail only.
- `questionable`: overlapping meaning, but content is added or missing (say what in A3).
- `incorrect`: different meaning.
- `unable to assess`: you cannot judge it with confidence (say why in A3).

**A2. Counterpart.** Which English line (E1–E10 below), if any, says the same as this Hindi line? Write the
line number(s), `none`, or `unable to assess`.

**A3. Comments:** corrections, partial matches, uncertainty.

| id | Hindi line | English, same line | A1 judgment | A2 counterpart | A3 comments |
|---|---|---|---|---|---|
| S01 | मुझे सुबह की चाय बहुत पसंद है। | Bengaluru International Airport handled record traffic in March. |  |  |  |
| S02 | बेंगलुरु में आज हल्की बारिश हो रही है। | The Quarterly Review meeting moved to Thursday. |  |  |  |
| S03 | यह किताब मैंने कल ही खरीदी थी। | I bought this book yesterday from a small shop near MG Road. |  |  |  |
| S04 | हम अगले हफ़्ते मैसूर जा रहे हैं। | Children are playing cricket on the ground. |  |  |  |
| S05 | क्या तुमने खाना खा लिया? | The train arrived exactly on time. |  |  |  |
| S06 | ट्रेन ठीक समय पर पहुँची। | NASA and ISRO announced a joint mission update. |  |  |  |
| S07 | बच्चे मैदान में क्रिकेट खेल रहे हैं। | Please keep the books␣␣in the cupboard. |  |  |  |
| S08 | मुझे थोड़ा पानी चाहिए। | We are visiting Mysuru next week. |  |  |  |
| S09 | आज दफ़्तर में बहुत काम था। | Do you want tea or coffee? |  |  |  |
| S10 | किताबें␣␣अलमारी में रखी हैं। | The GPU cluster ran out of memory during the night job. |  |  |  |

All ten English lines, for A2:

- E1: Bengaluru International Airport handled record traffic in March.
- E2: The Quarterly Review meeting moved to Thursday.
- E3: I bought this book yesterday from a small shop near MG Road.
- E4: Children are playing cricket on the ground.
- E5: The train arrived exactly on time.
- E6: NASA and ISRO announced a joint mission update.
- E7: Please keep the books␣␣in the cupboard.
- E8: We are visiting Mysuru next week.
- E9: Do you want tea or coffee?
- E10: The GPU cluster ran out of memory during the night job.

## Part B: check the AI glosses (only after Part A)

These glosses and claimed matches are Claude's, copied verbatim from NOTEBOOK.md RECON-001 (via
`E-004_hin_eng_review.csv`). They are the only basis E-004 has so far. For each, judge the gloss with the same
four labels (B1) and comment (B2).

| id | Claude's gloss of the Hindi line | Claude's claimed English match | B1 gloss judgment | B2 comments |
|---|---|---|---|---|
| S01 | I really like morning tea | none |  |  |
| S02 | It's raining lightly in Bengaluru today | none |  |  |
| S03 | I bought this book just yesterday | line 3 (partial; eng has extra content) |  |  |
| S04 | We're going to Mysuru next week | line 8 |  |  |
| S05 | Have you eaten? | none |  |  |
| S06 | The train arrived right on time | line 5 |  |  |
| S07 | Children are playing cricket in the field | line 4 |  |  |
| S08 | I need a little water | none |  |  |
| S09 | There was a lot of work at the office today | none |  |  |
| S10 | The books are kept in the cupboard | line 7 |  |  |

## Automated checks so far, and what they establish

- Both files have 10 LF-terminated lines; the sheet's text equals the files byte for byte (checked by the script
  that wrote it). This establishes that you are reviewing the right text, nothing about meaning.
- The Hindi lines contain no digits and no Latin letters, so there is no language-free anchor (number, code,
  name in Latin script) to align lines mechanically. Alignment can only be judged by reading.
- RECON-001 measured only codepoints, normalization and spaces. The parallelism observation there is Claude's
  reading, not a measurement.

## What would change E-004's status

Under the protocol, a claim resting on language judgment needs a recorded human check before it can be
VERIFIED. Possible outcomes of your review:

- **Your A1/A2 answers agree with the claim** (about 1 of 10 same-line matches, partial; about 5 of 10 with no
  counterpart): a script can tally the filled CSV, and the row can then state your counts as a human-judged
  measurement. VERIFIED would further need an independent second route (your reading and Claude's glosses are
  two routes; a second fluent reader would be stronger), a verifier pass, a regression test that pins the
  tallied CSV, and your confirmation recorded in the ledger.
- **Your answers disagree:** E-004 is revised to what your review shows, or REJECTED if the files are in fact
  parallel, and REPORT_v0's 5.89× comparison is then not undermined on this ground.
- **You cannot assess enough rows:** E-004 stays HYPOTHESIS, and the defence answer is "not established".

Nothing in this sheet changes E-004's status. The ledger is updated only after you return the review.
