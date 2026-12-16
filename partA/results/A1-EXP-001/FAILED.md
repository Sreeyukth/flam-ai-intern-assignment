# A1-EXP-001: FAILED (script bug), superseded by A1-EXP-001-r2

`inspect_tokenizers.py` assumed every id below `n_vocab` is a token; o200k_base has unused ids (199998 raised KeyError in tiktoken). gpt2 ran before the crash; no output file was written. Fixed by skipping ids without bytes; re-run as A1-EXP-001-r2.
