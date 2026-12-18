#!/usr/bin/env bash
# Rebuilds every table, figure and statistic from the saved Bedrock and baseline outputs.
# No AWS account or network access is needed. Run from the repository root:
#     bash scripts/reproduce_offline.sh
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PYTHON:-python}

echo "== 1. Benchmarks: rebuild both case files and check every gold label against src/gold.py"
$PY data/build_cases.py
$PY data/build_hard_cases.py

echo "== 2. Tables, confusion matrices and figures for both benchmarks"
$PY scripts/evaluate.py > /dev/null
SET=hard $PY scripts/evaluate.py > /dev/null

echo "== 3. Every extracted policy against the English policy, on every input"
$PY scripts/compare_rebuilds.py > /dev/null

echo "== 4. Error category for every Bedrock miss"
$PY scripts/categorize_misses.py > /dev/null

echo "== 5. Success criterion, confidence intervals, paired tests, validity checks"
$PY scripts/significance.py > /dev/null

echo "== 6. Report and presentation figures"
$PY scripts/final_figures.py > /dev/null

echo "== 7. Figures in the final report"
$PY scripts/report_figures.py > /dev/null

echo
echo "== Headline result (both benchmarks, 120 cases, 3 runs each)"
$PY - <<'PYEOF'
import json
s = json.load(open("results/statistics.json"))
for c in ["Bedrock (default)", "Bedrock, tuned, threshold 0.5", "LLM judge (Nova Pro)"]:
    a = s["accuracy"][f"{c} | both"]
    lo, hi = a["accuracy_ci"]
    print(f"{c:32s} accuracy {100*a['accuracy']:5.1f}%  [95% CI {100*lo:.1f}, {100*hi:.1f}]"
          f"   false alarms {a['false_alarms']:2d} of {a['non_invalid_checks']}")
p = s["paired"]["Bedrock, tuned, threshold 0.5 vs judge | both"]
lo, hi = p["accuracy_difference_ci"]
print(f"tuned Bedrock minus judge: accuracy {100*p['accuracy_difference']:+.1f} pts "
      f"[95% CI {100*lo:+.1f}, {100*hi:+.1f}], McNemar p = {p['mcnemar_p']:.2g}")
r = json.load(open("results/rebuilds.json"))
real = [b for b in r if "no_training" not in b["build"]]
ctrl = [b for b in r if "no_training" in b["build"]]
print(f"extracted policies faithful to the English policy: {sum(b['faithful'] for b in real)} of {len(real)}; "
      f"deliberately broken control wrong on {sum(len(b['wrong']) for b in ctrl)} inputs")
PYEOF
echo
echo "Outputs: results/tables.md, results/hard/tables.md, results/statistics.md, results/rebuilds.md,"
echo "results/miss_categories.md, results/figures/ (report figures in results/figures/report/), results/hard/figures/"
