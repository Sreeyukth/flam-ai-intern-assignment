# VER-014: blind verification of E-027, E-080, E-081, E-082 (IndicBERT, A3 extension)

Run on 2026-12-16 by the research-verifier agent, on branch `experiment/indicbert` at commit 8c98ea1.
The verifier wrote its own code and did not read the IndicBERT implementation (`a3_indicbert.py`), the
earlier cross-check (`a3_indicbert_crosscheck.py`, A3-EXP-005c), the IndicBERT tests, the A3-EXP-005
notebook entry, AI_USAGE or the four ledger rows. It worked offline from the local copy of the model files
(`config.json`, `spiece.model`, revision 4842dd25) and wrote only to the session scratchpad. Its report is
`VER-014_report.md`, unchanged apart from the two path redactions below.

VER-014 comes after A3-EXP-005c and does not replace it: that cross-check's FAIL verdict stays as recorded
in `submission/partA/results/A3-EXP-005c/`.

## Contents

- `VER-014_report.md`: the verifier's report (verdicts, expected vs observed, limitations).
- `scripts/`: the verifier's 14 scripts and shared `v_common.py`.
- `out_*.txt`, `my_counts.csv`: raw outputs (per-sentence counts for all 64,768 sentence × variant rows).
- `env.txt`, `input_sha256.txt`: environment and input hashes.
- `original_sha256.txt`: SHA-256 of every file as the verifier left it, before the edits below.
- `rerun.sh`: reproduces every output and compares it byte for byte with the recorded one.

## Edits made when copying into the repository

All edits concern paths only. No output, number, verdict or conclusion was changed. The 30 other files
match `original_sha256.txt`; these four do not, by design:

| file | original text (user name shown as `<user>`) | now |
|---|---|---|
| `VER-014_report.md` l.3 | the session scratchpad path `/private/tmp/claude-501/-Users-<user>-starter-kit/<session>/scratchpad/VER-014/` | `[SCRATCH]/VER-014/` |
| `VER-014_report.md` l.5 | `/Users/<user>/starter_kit/submission/.venv/bin/python` | `[REPO]/submission/.venv/bin/python` |
| `scripts/v_common.py` l.5 | `ROOT = Path("/Users/<user>/starter_kit/submission/partA")` | `ROOT` computed from the file's own location (`parents[5]`) |
| `scripts/s4_compare.py` l.2 | absolute path to `A3-EXP-005a-r2/bench/per_sentence.csv` | the same file, from the file's own location |
| `scripts/s12_bootstrap.py` l.5, l.11 | absolute path to `A3-EXP-005b/boot/bootstrap.json` | `ROOT / "results/A3-EXP-005b/boot/bootstrap.json"` (`ROOT` added to the import) |

`[REPO]` is the `starter_kit/` directory; `[SCRATCH]` is the AI session's temporary folder.

The first version of the copied paths used `parents[4]`, one level short; the first re-run stopped at
`s1_variants.py` with a missing-file error and nothing was compared. Corrected to `parents[5]` and re-run.

## Reproduce

From a new, empty directory outside the repository (the scripts write `my_counts.csv` and `out_*.txt` to
the current directory):

```
mkdir /tmp/ver014 && cd /tmp/ver014 && sh <starter_kit>/submission/reports/verification/VER-014/rerun.sh
```

It needs `submission/.venv` and the cached model files (`HF_HUB_OFFLINE=1` is set; nothing is
downloaded). Takes about 90 s. Re-run on 2026-12-16 after the edits: all 16 regenerated files (15 `out_*.txt` and
`my_counts.csv`) byte-identical to the recorded ones (`files differing from the recorded outputs: 0`). `out_s13_determinism.txt` holds two
separate processes, as the verifier ran it; `rerun.sh` repeats that.
