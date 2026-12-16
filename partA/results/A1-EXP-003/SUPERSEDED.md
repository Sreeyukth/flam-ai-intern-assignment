# A1-EXP-003: superseded by A1-EXP-003-r2 (definition errors, data unchanged)

Compared with VER-004: (1) `is_csv_wrapped` also matched sentences that are plain quotations (eng 3, kan 2 lines: wrapped in quotes but no doubled `""`); CSV escaping requires `""`. (2) the multi-space regex required non-space on both sides, so runs touching a line edge were missed (mar 57 vs 67, kan 208 vs 213). Both definitions fixed; re-run as A1-EXP-003-r2.
