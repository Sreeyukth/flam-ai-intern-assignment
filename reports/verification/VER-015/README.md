# VER-015: blind verification of E-004 (human review of the starter samples)

- `VER-015_report.md`: the research-verifier's report, verdict CONFIRMED. Given only the claim statement and the
  artifact paths; it did not see `recon/tally_e004_review.py`, RECON-005 or the tests.
- `ver015.py`, `ver015_b.py`: the verifier's own scripts (no repository code). `ver015_output.txt`,
  `ver015_b_output.txt`: their raw outputs. In `ver015_output.txt`, the `LF=0` / `ends_LF=False` values are a
  print-statement escaping slip, as the report says; `ver015_b_output.txt` has the correct values.

Edits on copying (2026-12-16): the absolute repository path in both scripts became
`Path(__file__).resolve().parents[4]`, and the scratch-folder path in the report became `<scratch>`. After the
edit, both scripts re-run from another directory reproduce their outputs byte for byte:

```
python3 -I submission/reports/verification/VER-015/ver015.py   | cmp - submission/reports/verification/VER-015/ver015_output.txt
python3 -I submission/reports/verification/VER-015/ver015_b.py | cmp - submission/reports/verification/VER-015/ver015_b_output.txt
```
