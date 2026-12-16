# A2-EXP-002a: FAILED (operator error), superseded by A2-EXP-002a-r2

2026-12-14. The harness created this directory, then `subprocess.run` raised FileNotFoundError:
the shell variable holding the `--input ...` flags was passed unquoted in zsh, which does not
word-split, so argparse received it as one positional string and tried to execute it as the
command. No experiment code ran, and the directory was left empty (no run.json); that harness gap
was fixed afterwards (run.json is now written even when the command cannot start).
Kept, per the evidence rules: IDs are never reused, failed runs are recorded.
