#!/usr/bin/env bash
# Runs the Datalog program once with Nemo and prints the answers.
# Usage (from anywhere):  bash datalog/run.sh
# Results are written to datalog/results/ (one CSV file per exported predicate).
set -euo pipefail

NMO="${NMO:-$HOME/.local/bin/nmo}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"   # the project root
cd "$ROOT"

"$NMO" --version
# -I .               : the CSV paths in the program are relative to the project root
# -D datalog/results : folder for the @export files
# -o                 : overwrite the results of the previous run
"$NMO" -I . -D datalog/results -o datalog/drinks.rls

for f in summary alcoholic_drinks mocktails \
         cq1_sara cq2_marco_and_sara cq3_vegan cq4_strong cq5_bitter_citrus \
         cq6_sara_mistake cq6_sara_safe cq6_mistakes serving_violations serving_ok \
         cq7_strong_mocktail cq8_gin_lover \
         fits_by_class fits fits_differences \
         cq9_no_fit_by_class cq9_no_fit cq9_eva_disliked_mocktail \
         cq10_replacement cq10_shares_flavour cq10_only_its_flavours \
         errors warnings; do
  echo
  echo "== $f ($(wc -l < "datalog/results/$f.csv" | tr -d ' ') lines)"
  sort "datalog/results/$f.csv"
done

# Name by name comparison with the HermiT answers in evaluation/owl_results.md
echo
echo "== comparison with OWL (HermiT)"
python3 datalog/compare_owl.py
