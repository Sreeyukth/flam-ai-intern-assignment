# Provenance of this hand-in

- **Source:** the working repository of this audit, branch `experiment/indicbert`, commit
  `242db1b04364acdb18ad43b34c74055cce5789e1` (tree `6164243b875487ac4c66daa879a85231131688a4`), folder `submission/`.
- **Export:** 2026-12-16, `git archive 242db1b:submission`, so every file here is the committed version (not a
  working copy). The source repository's history is not included.
- **Left out of the export:** `CLAUDE.md` and `AGENTS.md` (AI instruction files; see the note in `README.md`).
- **Never in the hand-in:** the assignment PDF and the provided starter files (`fertility.py`, `REPORT_v0.md`,
  `corpus_sample/`, `bench/`); local environments and caches; the FLORES-200 tarball; `partA/data/flores200/working/`
  (rebuilt by the setup command in `README.md`).
- **Files that differ from the source commit:** this file, `.gitignore` and `NOTEBOOK.md`; `reports/defense_checklist.md`
  is in the source commit but not here. Package commit `4b7dc5c` removed the checklist (the user's own preparation
  sheet for the live defence) and appended one entry, PROC-011, to the end of `NOTEBOOK.md` to record the removal;
  the rest of `NOTEBOOK.md` is unchanged from the source commit. `.gitignore` was generated from the source
  repository's `.gitignore` at that commit with the `submission/` prefix removed, since this folder is the
  repository root here. Package commit `5e7eebe` then changed the rule on its second line from `.venv/` to `.venv`, so that a
  `.venv` directory and a `.venv` symlink are both ignored. `.cache/` remains ignored.
- **Derived from provided materials:** `partA/experiments/` holds one-change copies of the provided `fertility.py`
  (the A2 experiments, with diffs); `partA/data/synthetic/` holds two edited copies of the Hindi sample; the
  E-004 files in `reports/human_review/` quote the 20 sample sentences.
- **Checked at export:** all 661 exported files have the same git blob as in the source commit, with ordinary
  checkout permissions. Following the setup in `README.md` (folder at `starter_kit/submission/`, FLORES rebuild,
  tiktoken cache), the test suite gave 344 passed, 2 skipped (the FLORES tarball tests), and
  `reports/verification/VER-014/rerun.sh` reproduced all 16 recorded files byte for byte.
