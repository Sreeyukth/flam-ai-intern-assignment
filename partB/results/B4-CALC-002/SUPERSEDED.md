# B4-CALC-002: superseded by B4-CALC-002-r2

Kept, per the evidence rules (IDs are never reused). This run predicted a flat running-gauge level of 25
during wave 1. VER-009 showed that is impossible: 25 sequences of at most 4,096 tokens use at most 102,400 of
the ~105,329-token pool, so preemption (which the CSV records at N=32 and N=48) needs at least 26 running.
The r2 run predicts an early peak of 26-29 that steps down to 25 before wave 1 ends. Phase durations, the
29.09 s gap and the counter lower bounds are unchanged.
