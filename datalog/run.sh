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

for f in summary alcoholic_drinks mocktails cq3_vegan cq4_strong cq7_strong_mocktail errors warnings; do
  echo
  echo "== $f ($(wc -l < "datalog/results/$f.csv" | tr -d ' ') lines)"
  sort "datalog/results/$f.csv"
done
