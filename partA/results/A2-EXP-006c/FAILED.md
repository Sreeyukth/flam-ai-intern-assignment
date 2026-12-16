# A2-EXP-006c: FAILED (operator error), superseded by A2-EXP-006c-r2

The command passed `--out /dev/null` to compare_variants.py, whose refuse-to-overwrite guard rejects any
existing path (exit 2, see stderr/stdout). No measurement was produced. Re-run as A2-EXP-006c-r2 with
`--out` inside the new results directory. Kept, per the evidence rules: IDs are never reused.
