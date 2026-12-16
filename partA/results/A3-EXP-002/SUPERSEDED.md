# A3-EXP-002: superseded by A3-EXP-002-r2

After this run, `preprocess.py` `read_sentences` was fixed to read bytes (Path.read_text translated CR LF to LF, so the CR check could never fire; caught by `test_read_sentences_refuses_cr_and_missing_final_newline`). The corpus has no CR, so outputs are unchanged: A3-EXP-002-r2 is byte-identical. Kept per the evidence rules.
