#!/bin/sh
# Re-run VER-014 from this folder's scripts. Run it from a NEW, EMPTY directory outside the repository:
#   mkdir /tmp/ver014 && cd /tmp/ver014 && sh <starter_kit>/submission/reports/verification/VER-014/rerun.sh
# Outputs (out_*.txt, my_counts.csv, stderr.txt) are written to the current directory, then compared
# byte-for-byte with the recorded ones in this folder.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$HERE/../../../.." && pwd)"
S="$HERE/scripts"
PY="$REPO/submission/.venv/bin/python"
export HF_HUB_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
if [ -n "$(ls -A .)" ]; then echo "current directory is not empty" >&2; exit 1; fi
for s in s1_variants s2_inspect s3_count s4_compare s5_seqeq; do "$PY" "$S/$s.py" "$S" > "out_$s.txt" 2>> stderr.txt; done
"$PY" "$S/s6_e082_detail.py" "$S" V0_raw > out_s6_e082_V0.txt 2>> stderr.txt
"$PY" "$S/s6_e082_detail.py" "$S" S1_no_nfc,P_primary > out_s6_e082_S1_P.txt 2>> stderr.txt
"$PY" "$S/s7_crossfeed.py" "$S" > out_s7_crossfeed.txt 2>> stderr.txt
"$PY" "$S/s8_norm_spans.py" "$S" > out_s8_norm_spans.txt 2>> stderr.txt
"$PY" "$S/s9_e027_probes.py" "$S" > out_s9_e027_probes.txt 2>> stderr.txt
"$PY" "$S/s10_corpus_e027_e081.py" "$S" > out_s10_corpus.txt 2>> stderr.txt
"$PY" "$S/s11_probes_zw_e082.py" "$S" > out_s11_probes.txt 2>> stderr.txt
"$PY" "$S/s12_bootstrap.py" "$S" > out_s12_bootstrap.txt 2>> stderr.txt
# s13 was run in two separate processes; each line is prefixed with the process number
for n in 1 2; do "$PY" "$S/s13_determinism.py" "$S" 2>> stderr.txt | sed "s/^/process$n /"; done > out_s13_determinism.txt
"$PY" "$S/s14_e082_summary.py" "$S" > out_s14_e082_summary.txt 2>> stderr.txt
n=0
for f in out_*.txt my_counts.csv; do
  if cmp -s "$f" "$HERE/$f"; then echo "IDENTICAL $f"; else echo "DIFFERS   $f"; n=$((n+1)); fi
done
echo "files differing from the recorded outputs: $n"
[ "$n" -eq 0 ]
