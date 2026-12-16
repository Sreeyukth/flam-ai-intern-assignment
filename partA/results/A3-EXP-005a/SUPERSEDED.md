# A3-EXP-005a: SUPERSEDED by A3-EXP-005a-r2

The run completed (exit 0) and its counts are kept as evidence, but `benchmark_indicbert.json` stored the
tokenizer normalizer description with the full embedded `precompiled_charsmap` blob (about 300 KB of
base64), because `a3_indicbert.py` assumed the normalizer exposed its parts. The script now replaces the
blob with its SHA-256. Nothing else changed; A3-EXP-005a-r2 must reproduce every count here.

Hash note (added 2026-12-16 at the commit check): the `a3_indicbert.py` SHA-256 recorded in this run's
`run.json` is the pre-fix script and no longer matches the file in the repository; every other recorded input
still matches. `bench/per_sentence.csv` here is byte-identical to A3-EXP-005a-r2's.
