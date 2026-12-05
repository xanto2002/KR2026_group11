"""Compare the Datalog answers with the HermiT answers, name by name.

Usage (from the project root, after bash datalog/run.sh):
    python3 datalog/compare_owl.py

It reads:
1. evaluation/owl_results.md (written by evaluation/owl_cqs.py, HermiT), and
2. the result files of the last Nemo run in datalog/results/.
For each OWL query it prints the Datalog query that has the same meaning,
the two answer sets and "equal" or "different" (with the names that differ).
Only the Python standard library is used.
"""

import csv
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWL_MD = os.path.join(ROOT, "evaluation", "owl_results.md")
RESULTS = os.path.join(ROOT, "datalog", "results")


def read_owl():
    """Return {(cq, query label): set of names} from the tables of owl_results.md."""
    answers, serving = {}, {}
    cq = None
    with open(OWL_MD, encoding="utf-8") as f:
        for line in f:
            heading = re.match(r"### (CQ\d+)\.", line)
            if heading:
                cq = heading.group(1)
            row = re.match(r"\| `(.+?)` \| (\d+) \| (.*) \|$", line.strip())
            if cq and row:
                cell = row.group(3)
                answers[(cq, row.group(1))] = set(re.findall(r"`([^`]+)`", cell))
            test = re.match(r"\| `(\w+) isServed (\w+)` \| (.+?) \|", line.strip())
            if test:
                serving[(test.group(1), test.group(2))] = "inconsistent" in test.group(3)
            empty = re.match(r"Customers whose class is empty: (.*)", line)
            if empty:
                answers[("CQ9", "customers with an empty class")] = set(re.findall(r"`([^`]+)`", empty.group(1)))
    return answers, serving


def rows(name):
    """Rows of one Datalog result file (a list of tuples)."""
    with open(os.path.join(RESULTS, name + ".csv"), encoding="utf-8") as f:
        return [tuple(r) for r in csv.reader(f) if r]


def column(name, where=None):
    """The last column of a result file, keeping only rows whose first
    columns equal `where` (a tuple)."""
    where = where or ()
    return {r[-1] if len(r) - len(where) == 1 else r[len(where)]
            for r in rows(name) if r[:len(where)] == where}


# (CQ, OWL query label, Datalog query, Datalog answer set)
def datalog_queries():
    mistakes = rows("cq6_mistakes")
    return [
        ("CQ1", "DrinkForSara", "cq1_sara", column("cq1_sara")),
        ("CQ2", "DrinkForMarco", "fitsByClass(marco, D)", column("fits_by_class", ("marco",))),
        ("CQ2", "DrinkForMarco and DrinkForSara", "cq2_marco_and_sara", column("cq2_marco_and_sara")),
        ("CQ3", "VeganDrink", "cq3_vegan", column("cq3_vegan")),
        ("CQ4", "StrongDrink", "cq4_strong", column("cq4_strong")),
        ("CQ5", "Drink and (hasFlavour value bitter) and (hasFlavour value citrus)",
         "cq5_bitter_citrus", column("cq5_bitter_citrus")),
        ("CQ6", "DrinkForSara  [safe for Sara]", "cq6_sara_safe", column("cq6_sara_safe")),
        ("CQ6", "Drink and not DrinkForSara  [proven mistake]", "cq6_sara_mistake", column("cq6_sara_mistake")),
        ("CQ6", "Drink and not Mocktail  [reason: alcohol]", "mistake(sara, D, alcohol)",
         {d for p, d, r in mistakes if p == "sara" and r == "alcohol"}),
        ("CQ6", "Drink and not VeganDrink  [reason: animal product]", "mistake(sara, D, animal product)",
         {d for p, d, r in mistakes if p == "sara" and r == "animal product"}),
        ("CQ7", "Mocktail and StrongDrink", "cq7_strong_mocktail", column("cq7_strong_mocktail")),
        ("CQ8", "DrinkForGinLover", "cq8_gin_lover", column("cq8_gin_lover")),
        *[("CQ9", f"DrinkFor{p.capitalize()}", f"fitsByClass({p}, D)", column("fits_by_class", (p,)))
          for p in ["sara", "marco", "luca", "noor", "tom", "eva"]],
        ("CQ9", "Mocktail and (hasIngredient only (hasFlavour only (not {sweet, citrus})))  [Tom, ingredient level]",
         "fitsByClass(tom, D)", column("fits_by_class", ("tom",))),
        ("CQ9", "Mocktail and (hasIngredient only (hasFlavour only (not {sweet, bitter})))  [Eva, ingredient level]",
         "fitsByClass(eva, D)", column("fits_by_class", ("eva",))),
        ("CQ9", "Mocktail and not (hasIngredient only (not (hasFlavour value sweet or hasFlavour value bitter)))"
                "  [proven unsuitable for Eva]",
         "cq9_eva_disliked_mocktail", column("cq9_eva_disliked_mocktail")),
        ("CQ9", "customers with an empty class", "cq9_no_fit_by_class", column("cq9_no_fit_by_class")),
        ("CQ9", "customers with an empty class", "cq9_no_fit (general rule)", column("cq9_no_fit")),
        ("CQ10", "ReplacementForGinTonic", "cq10_replacement", column("cq10_replacement")),
        ("CQ10", "Mocktail and (hasFlavour some (inverse hasFlavour value gin_tonic))  [report table: shares a flavour]",
         "cq10_shares_flavour", column("cq10_shares_flavour")),
        ("CQ10", "Mocktail and (hasFlavour only (inverse hasFlavour value gin_tonic))  [report table: only its flavours]",
         "cq10_only_its_flavours", column("cq10_only_its_flavours")),
    ]


def show(names):
    return ", ".join(sorted(names)) if names else "(empty)"


def main():
    owl, serving = read_owl()
    n_equal = n_diff = 0
    for cq, label, dl_name, dl in datalog_queries():
        if (cq, label) not in owl:
            print(f"{cq} | {label} | NOT FOUND in owl_results.md")
            continue
        o = owl[(cq, label)]
        status = "equal" if o == dl else "DIFFERENT"
        n_equal += o == dl
        n_diff += o != dl
        print(f"{cq} | OWL {label} ({len(o)}) | Datalog {dl_name} ({len(dl)}) | {status}")
        if o != dl:
            print(f"     only OWL: {show(o - dl)}")
            print(f"     only Datalog: {show(dl - o)}")

    # CQ6 (b): OWL inconsistent  <->  Datalog row in servingViolation
    violations = {(p, d) for p, d, r in rows("serving_violations")}
    oks = set(rows("serving_ok"))
    for (p, d), inconsistent in serving.items():
        dl = "violation" if (p, d) in violations else ("ok" if (p, d) in oks else "missing")
        same = (dl == "violation") == inconsistent and dl != "missing"
        n_equal += same
        n_diff += not same
        print(f"CQ6 | {p} isServed {d}: OWL {'inconsistent' if inconsistent else 'consistent'}"
              f" | Datalog {dl} | {'equal' if same else 'DIFFERENT'}")
    print(f"\n{n_equal} equal, {n_diff} different")


if __name__ == "__main__":
    main()
