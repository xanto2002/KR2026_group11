"""Measure the run time of the Datalog program (median of 3 runs).

Usage (from the project root):  python3 datalog/time_runs.py [number_of_runs]

For each run it records:
1. the wall clock time of the whole nmo process (start to exit), and
2. Nemo's own timing, from the lines it prints:
   "Reasoning completed in 54ms", "Data import: 45ms", "Reasoning: 7ms".
Only the Python standard library is used.
"""

import os
import re
import statistics
import subprocess
import sys
import time

NMO = os.environ.get("NMO", os.path.expanduser("~/.local/bin/nmo"))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COMMAND = [NMO, "-I", ".", "-D", "datalog/results", "-o", "datalog/drinks.rls"]

# Nemo's report lines and the name we give to each number.
PATTERNS = {
    "engine total": r"Reasoning completed in (\d+)ms",
    "data import": r"Data import:\s+(\d+)ms",
    "reasoning": r"^\s+Reasoning:\s+(\d+)ms",
    "data export": r"Data export:\s+(\d+)ms",
}


def one_run():
    start = time.perf_counter()
    done = subprocess.run(COMMAND, cwd=ROOT, capture_output=True, text=True, check=True)
    wall_ms = (time.perf_counter() - start) * 1000
    output = done.stdout + done.stderr
    times = {"wall clock": wall_ms}
    for name, pattern in PATTERNS.items():
        match = re.search(pattern, output, re.MULTILINE)
        times[name] = float(match.group(1)) if match else float("nan")
    return times


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    version = subprocess.run([NMO, "--version"], capture_output=True, text=True).stdout.strip()
    print(f"{version}, {runs} runs of: {' '.join(COMMAND[1:])}")
    results = []
    for i in range(1, runs + 1):
        times = one_run()
        results.append(times)
        print(f"run {i}: " + ", ".join(f"{k} {v:.0f} ms" for k, v in times.items()))
    print("median: " + ", ".join(
        f"{k} {statistics.median(r[k] for r in results):.0f} ms" for k in results[0]))


if __name__ == "__main__":
    main()
