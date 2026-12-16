# VER-015 report: E-004 (starter samples not parallel line by line)

**Verdict: CONFIRMED** (no correction to the claim text is needed; three wording and provenance notes are below).
**Proposed ledger status:** VERIFIED-eligible. The remaining gate items are a regression test that pins the tallied CSV, and recording the user's confirmation in the ledger. See Limitations L2 for the independent-route question.

## Commands
- `python3 -I $D/ver015.py` → `$D/ver015_output.txt`
- `python3 -I $D/ver015_b.py` → `$D/ver015_b_output.txt`

`$D` is `<scratch>/VER-015`. Both scripts read the CSV with `csv.DictReader` and the corpus files as raw bytes. Neither reuses repository code.

## Step 1: integrity (finding: pass)
- SHA-256 values. hin: `8c3c6687...f4da`. eng: `a9a232fd...73ed`. Both equal the values in the review sheet. CSV: `11c956a38a19ce5f6366ebd2d779e4b114242b99e21758ea51d6c142cd1ada00`.
- Both files have 10 LF-terminated lines. Neither has CR, a BOM, or empty lines. hin is 774 bytes, eng is 458 bytes. The CSV has 10 rows, S01–S10 in order.
- In every row, `hin_line` and `eng_same_line` match the files byte for byte (0 mismatches). The only double spaces are at eng line 7 (S07) and hin line 10 (S10), as stated.
- `B_claude_gloss` and `B_claude_claimed_match` match the NOTEBOOK.md RECON-001 table exactly in all 10 rows.

## Step 2: tallies (finding: all claim counts reproduce)
| quantity | claimed | re-derived |
|---|---|---|
| same-index match (A1 acceptable or questionable) | 1 (S03, partial) | 1: S03 `questionable`; A1 has 0 `acceptable` and 9 `incorrect` |
| same-index from A2 verbatim alone | n/a | 1 (S03→E3), so the count does not depend on Claude's A1 mapping |
| off-index counterparts | 3 (S04↔E8, S06↔E5, S07↔E4) | 3: S04→8, S06→5, S07→4 |
| no counterpart (human) | 6 | 6: S01, S02, S05, S08, S09, S10 |
| no counterpart (AI, RECON-001) | 5 | 5: S01, S02, S05, S08, S09 |
| rows where human ≠ AI | S10 vs E7 | S10 only (AI: line 7; human: none) |

A1 and A2 are consistent with each other in every row.

## Step 3: A1 mapping fidelity (finding: faithful, one soft spot)
I checked the A3 verbatim quotes against the user's messages in my brief's context. All 10 A1 quotes and all 10 A2 quotes match, typos included.
- S03: the user wrote "has part of it the same but not full sentece", mapped to `questionable`. That is the definition word for word: overlapping meaning, content added or missing.
- S01, S02, S04–S10: the user wrote "not same" (or a variant), mapped to `incorrect` ("different meaning"). This is a reasonable mapping. The soft spot: "not same" does not by itself rule out `questionable`. It does not affect the claim, because the same-index count also follows from A2 alone.
- B1: every row holds `correct`, taken from one blanket reply, "all is correct". `correct` is not one of the sheet's four labels (acceptable / questionable / incorrect / unable to assess), and the CSV does not record the prompt that reply answered. This does not affect E-004's counts, which rest on A1 and A2.

## Step 4: wording (finding: not overstated)
- The claim's "partly" matches A2 "E3 (partly)" and the user's words.
- The claim's "3 more have a counterpart on another line" matches A2, which records no qualifier for S04, S06 or S07.
- "not parallel line by line" understates what the CSV shows (see Step 6).
- The word "Human review" is accurate for the counts. The A1 label wording comes from the AI mapping, and the CSV says so.

## Step 5: adversarial reading (an AI reading, not evidence about the language)
| row | my reading | counterpart? |
|---|---|---|
| S01 | I like morning tea a lot | none (E9 shares "tea" only) |
| S02 | Light rain in Bengaluru today | none (E1 shares "Bengaluru" only) |
| S03 | I bought this book just yesterday | E3, partial (E3 adds the shop near MG Road and drops the emphasis of ही) |
| S04 | We are going to Mysuru next week | E8 |
| S05 | Have you eaten? | none |
| S06 | The train arrived right on time | E5 |
| S07 | Children are playing cricket on the ground/field | E4 |
| S08 | I need a little water | none |
| S09 | There was a lot of work at the office today | none |
| S10 | The books are kept in the cupboard (statement) | **contestable**: E7 "Please keep the books in the cupboard" (a request) |

S10 is the only row where a reasonable reader could disagree with the human. The two lines share the same content words (books, keep/रखी, cupboard) but differ in mood (statement vs request). The user's "none" is defensible on meaning, and "questionable/partial" is equally arguable. Either way the count moves only from 6 to 5 with no counterpart. The conclusion stands: 0 of 10 lines are acceptable translations at the same index.

## Step 6: confounds (finding: no alignment rescues parallelism)
- The line counts are equal (10 and 10), so the mismatch is not a missing or extra line.
- Shift test: under the human's pairs, every shift from −9 to +9 aligns at most 1 line. The shifts that align any line are −3, −1, 0 and +4, one line each.
- Reversed order (S_i↔E_{11−i}) aligns 2 lines (S06, S07).
- Any 1:1 permutation aligns at most 4 of 10, because the human's pairs point at only 4 distinct English lines (3, 4, 5, 8).
- 6 English lines (E1, E2, E6, E7, E9, E10) have no Hindi counterpart under the human's judgments, or 5 if S10↔E7 is accepted.
- So the files are not a shuffled parallel corpus either. Most of their content does not overlap at all. The claim could state this stronger form.

## Notes for the lead (not corrections)
1. Optionally add: "6 of 10 English lines have no Hindi counterpart; no reordering aligns more than 4 of 10." This is re-derived above from the CSV.
2. Prepare the S10 answer for the defence: the user accepted the gloss "The books are kept in the cupboard" as correct but rejected E7. The defence is the difference in mood, statement vs request.
3. Record the provenance of B1: what "all is correct" answered, and that `correct` is outside the label set.

## Limitations
- **L1.** The language judgments come from one human reader. My reading is AI-produced and is not evidence (§8).
- **L2.** Gate item §4.1 (independent route): the second route is the AI gloss table, which agrees on 9/10 rows. A second fluent human reader would be a stronger route, as the review sheet itself says.
- **L3.** I could check the verbatim quotes only against the conversation excerpts in my brief. The prompt behind "all is correct" was not visible to me.
- **L4.** No test pins the tally yet.

## Raw outputs
(see below)
### ver015_output.txt
```
sha256 8c3c668744b3ae971a7be645201746e6da98810a55014055d2d6e1658ae8f4da corpus_sample/hin_sample.txt
sha256 a9a232fdaab367df3eae3476d84bb91ed092d76f32fd0b4bb54ce4f8802473ed corpus_sample/eng_sample.txt
sha256 11c956a38a19ce5f6366ebd2d779e4b114242b99e21758ea51d6c142cd1ada00 submission/reports/human_review/E-004_review_sheet.csv
hin_sample.txt: 774 bytes, LF=0, CR=0, BOM=False, ends_LF=False
eng_sample.txt: 458 bytes, LF=0, CR=0, BOM=False, ends_LF=False
n_hin 10 n_eng 10
n_rows 10 ids ['S01', 'S02', 'S03', 'S04', 'S05', 'S06', 'S07', 'S08', 'S09', 'S10']
S01 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S02 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S03 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S04 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S05 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S06 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S07 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=True
S08 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S09 id_ok=True hin_eq=True eng_eq=True dblspace_hin=False dblspace_eng=False
S10 id_ok=True hin_eq=True eng_eq=True dblspace_hin=True dblspace_eng=False
byte mismatches: 0
A1 counts: {'incorrect': 9, 'questionable': 1}
same-index matches (acceptable|questionable): ['S03']
human A2: {'S01': None, 'S02': None, 'S03': 3, 'S04': 8, 'S05': None, 'S06': 5, 'S07': 4, 'S08': None, 'S09': None, 'S10': None}
A2 same-index: ['S03'] off-index: ['S04', 'S06', 'S07'] none: ['S01', 'S02', 'S05', 'S08', 'S09', 'S10'] 6
AI claimed: {'S01': None, 'S02': None, 'S03': 3, 'S04': 8, 'S05': None, 'S06': 5, 'S07': 4, 'S08': None, 'S09': None, 'S10': 7} none: ['S01', 'S02', 'S05', 'S08', 'S09'] 5
rows where human != AI: ['S10']
B1 values: {'correct'}
shift -3: 1 matched
shift -1: 1 matched
shift +0: 1 matched
shift +4: 1 matched
reversed (S_i<->E_{11-i}): 2
distinct English targets: [3, 4, 5, 8] -> max any 1:1 alignment = 4
English lines with no Hindi counterpart (human): [1, 2, 6, 7, 9, 10]
```
(Note: the LF=0/ends_LF=False diagnostics on lines 4-5 came from an escaping slip in that print statement only; corrected values are in ver015_b_output.txt. The line split used a correct "
".)
### ver015_b_output.txt
```
hin_sample.txt bytes 774 LF 10 CR 0 BOM False endsLF True empty_lines 0
eng_sample.txt bytes 458 LF 10 CR 0 BOM False endsLF True empty_lines 0
S01 gloss_eq True match_eq True
S02 gloss_eq True match_eq True
S03 gloss_eq True match_eq True
S04 gloss_eq True match_eq True
S05 gloss_eq True match_eq True
S06 gloss_eq True match_eq True
S07 gloss_eq True match_eq True
S08 gloss_eq True match_eq True
S09 gloss_eq True match_eq True
S10 gloss_eq True match_eq True
```
