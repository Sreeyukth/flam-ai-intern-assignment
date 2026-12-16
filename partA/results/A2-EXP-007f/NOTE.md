# A2-EXP-007f: PYTHONHASHSEED runs (not through run_logged)

Run in a shell loop without the harness, so there is no run.json. Exact command, from starter_kit/ with TIKTOKEN_CACHE_DIR=submission/.cache/tiktoken:

    for h in 0 1 12345; do PYTHONHASHSEED=$h submission/.venv/bin/python fertility.py --corpus eng=corpus_sample/eng_sample.txt --corpus hin=corpus_sample/hin_sample.txt --tokenizer gpt2 > stdout_hash$h.txt; done

Result: all three files are byte-identical (cmp) to results/A2-EXP-001/stdout.txt. SHA-256:

    9034b102e4bcba3059a908ec63946d8591c85aed46d7c0709b65f993ccf20918  submission/partA/results/A2-EXP-001/stdout.txt
    9034b102e4bcba3059a908ec63946d8591c85aed46d7c0709b65f993ccf20918  submission/partA/results/A2-EXP-007f/stdout_hash0.txt
    9034b102e4bcba3059a908ec63946d8591c85aed46d7c0709b65f993ccf20918  submission/partA/results/A2-EXP-007f/stdout_hash1.txt
    9034b102e4bcba3059a908ec63946d8591c85aed46d7c0709b65f993ccf20918  submission/partA/results/A2-EXP-007f/stdout_hash12345.txt
