# A3-EXP-001-r2: superseded by A3-EXP-001-r3

After this run, literal invisible characters in the source of `preprocess.py` and `preprocess_audit.py` were replaced by `\uXXXX` escapes (VER-005: invisible characters cannot be read or retyped in a defense). No behaviour change: A3-EXP-001-r3 `audit.json` is byte-identical.
