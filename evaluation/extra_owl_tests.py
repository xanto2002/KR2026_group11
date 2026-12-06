"""Extra HermiT experiments on in-memory copies of the OWL KB (group 11, drinks).

Run from the project root:   .venv/bin/python evaluation/extra_owl_tests.py

A full run takes about 15 to 30 minutes, mostly for T6 (one HermiT call with the
general axioms takes about 20 to 100 s, depending on the machine) and for the
per-drink consistency checks. The
results of the last run are already in evaluation/extra_owl_results.md.

The KB file KnowledgeBase-Drink.ttl is only read, never written. Every test loads
a fresh in-memory copy (a new owlready2 World), changes that copy, and runs HermiT.
The loading code, the CQ queries and the helpers come from evaluation/owl_cqs.py
(imported as a module; its main() is not run).

Tests:
  T1  na_gin_tonic : hasFlavour only {herbal, bitter}  (D13 option A for one drink)
  T2  the same assertion, on a copy without the AllDifferent axiom on the flavours
  T3  D13 option A for every drink: hasFlavour only {its chain-inferred flavours}
  T4  all closure axioms on individuals removed (recipe closures on the drinks,
      flavour closures on the ingredients)
  T5  the KB as it is (also the baseline for the comparisons of T1 to T4 and T6)
  T6  one general axiom per flavour f, no closure on any drink:
      Drink and (hasIngredient only (not (hasFlavour value f)))
          SubClassOf not (hasFlavour value f)
      It states the converse of the property chain, one flavour at a time.

Two ways to read the answers:
  1. Retrieval: all the CQ query classes of owl_cqs.py are added as temporary
     classes TMP_..., HermiT runs once, and we read their instances.
     Every test runs 3 times this way, each on a fresh copy (T6 fewer times,
     because one T6 call takes much longer). The time is the wall clock of the
     HermiT call (median of the runs). The answers are the union of the runs
     (sound, since every returned instance is entailed). For T6 the script also
     times plain runs (the 6 axioms, no query classes) and plain runs of the KB.
  2. Consistency check, one drink and one class at a time: d is proved not in C
     when the copy plus `d : C` is inconsistent, and d is proved in C when the
     copy plus `d : not C` is inconsistent. This is the definition of entailment,
     so it is sound and complete. All "proved not in C" counts come from these
     checks. The "proved in C" counts of retrieval are compared with them in the
     cross-check section of the output.

Results go to evaluation/extra_owl_results.md (overwritten on every run).
"""

import datetime
import hashlib
import os
import platform
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import owlready2 as o2  # noqa: E402
import rdflib  # noqa: E402
from owlready2 import Inverse, Not, OneOf  # noqa: E402
from rdflib import OWL, RDF  # noqa: E402
from rdflib.collection import Collection  # noqa: E402
from rdflib.compare import to_canonical_graph  # noqa: E402

import owl_cqs as oc  # noqa: E402

ROOT = oc.ROOT
KB = oc.KB
OUT = ROOT / "evaluation" / "extra_owl_results.md"
RUNS = 3
RUNS_T6 = 2         # retrieval runs for T6 (one call takes much longer than for T1 to T5)
PLAIN_RUNS = 3      # plain runs (no query classes) of the KB and of the KB plus the T6 axioms
FLAVOURS = ["bitter", "citrus", "fruity", "herbal", "sour", "sweet"]

# Labels of the queries we read in the result tables.
CQ10_ONLY = "Mocktail and (hasFlavour only (inverse hasFlavour value gin_tonic))  [report table: only its flavours]"
CQ7 = "Mocktail and StrongDrink"

# Every query of owl_cqs.CQS, once per class (DrinkForSara appears in four CQs).
QUERIES = []
_seen = set()
for _cq, _question, _queries in oc.CQS:
    for _label, _make in _queries:
        if _label not in _seen:
            _seen.add(_label)
            QUERIES.append((_label, _make))


# ----------------------------------------------------------------------------
# One test = one change to the in-memory copy, run RUNS times
# ----------------------------------------------------------------------------

def run_once(change=None, nt=oc.NT):
    """Fresh copy, apply `change(onto, e)`, add all query classes, run HermiT once."""
    info = {}

    def build(onto, e):
        if change:
            info.update(change(onto, e) or {})
        return {label: make(e) for label, make in QUERIES}

    world, e, classes, consistent, seconds = oc.run(build, nt=nt)
    res = {"consistent": consistent, "seconds": seconds, "info": info, "world": world, "e": e}
    if consistent:
        unsat = set(world.inconsistent_classes())
        res["unsat_named"] = sorted(c.name for c in unsat
                                    if c is not o2.Nothing and not c.name.startswith("TMP_"))
        res["unsat_query"] = sorted(label for label, c in classes.items() if c in unsat)
        res["answers"] = {label: oc.members(c) for label, c in classes.items()}
    return res


def run_test(name, change=None, nt=oc.NT, n_runs=RUNS):
    """n_runs fresh runs; returns the first run plus the times and a stability flag."""
    runs = [run_once(change, nt) for _ in range(n_runs)]
    first = runs[0]
    keys = ("consistent", "unsat_named", "unsat_query", "answers", "info")
    first["stable"] = all(all(r.get(k) == first.get(k) for k in keys) for r in runs)
    if first["consistent"] and all(r["consistent"] for r in runs):
        # Union of the runs: every returned instance is entailed, so the union is still sound.
        first["answers"] = {label: sorted(set().union(*(r["answers"][label] for r in runs)))
                            for label in first["answers"]}
    first["times"] = [r["seconds"] for r in runs]
    first["median"] = statistics.median(first["times"])
    print(f"{name}: consistent={first['consistent']} median={first['median']:.2f} s "
          f"times={', '.join(f'{t:.2f}' for t in first['times'])} stable={first['stable']}", flush=True)
    for r in runs[1:]:  # keep only the first World in memory
        r.clear()
    return first


def changes(base, test):
    """CQ queries whose answer differs from the baseline: [(label, before, after)]."""
    if not test["consistent"]:
        return None
    return [(label, base["answers"][label], test["answers"][label])
            for label in base["answers"]
            if base["answers"][label] != test["answers"][label]]


def drinks(res):
    return oc.members(res["e"]("Drink"))


def entailed(change, nt, drink, cls_name, negate):
    """Consistency check on a fresh copy without query classes.

    negate=False: add `drink : C`;  inconsistent  =>  drink is proved NOT in C.
    negate=True:  add `drink : not C`; inconsistent  =>  drink is proved in C.
    `cls_name` is a class name, or a function e -> class expression.
    """
    def build(onto, e):
        if change:
            change(onto, e)
        c = cls_name(e) if callable(cls_name) else e(cls_name)
        e(drink).is_a.append(Not(c) if negate else c)
    *_, consistent, _ = oc.run(build, nt=nt)
    return not consistent


def cross_check(change, nt, all_drinks, cls_names):
    """{C: (drinks proved in C, drinks proved not in C)} by consistency checks."""
    result = {}
    for c in cls_names:
        proved_in = [d for d in all_drinks if entailed(change, nt, d, c, negate=True)]
        proved_not = [d for d in all_drinks if entailed(change, nt, d, c, negate=False)]
        result[c] = (proved_in, proved_not)
        print(f"  check {c}: in {len(proved_in)}, not {len(proved_not)}", flush=True)
    return result


# The classes checked one drink at a time (proved in and proved not in).
CHECKED = ["Mocktail", "VeganDrink", "DrinkForSara", "DrinkForEva", "DrinkForTom"]


def cq10_only(e):
    """CQ10 (b): Mocktail and hasFlavour only (inverse(hasFlavour) value gin_tonic)."""
    return e("Mocktail") & e("hasFlavour").only(Inverse(e("hasFlavour")).value(e("gin_tonic")))


def retrieved(res, label_or_class):
    if label_or_class in res["answers"]:
        return res["answers"][label_or_class]
    return oc.members(res["e"](label_or_class))


# ----------------------------------------------------------------------------
# The changes of each test
# ----------------------------------------------------------------------------

def close_na_gin_tonic(onto, e):
    """T1, T2: na_gin_tonic : hasFlavour only {herbal, bitter}."""
    e("na_gin_tonic").is_a.append(e("hasFlavour").only(OneOf([e("herbal"), e("bitter")])))


def nt_without_alldifferent():
    """T2: the KB triples without the AllDifferent axiom, in canonical sorted order."""
    g = rdflib.Graph()
    for t in oc.GRAPH:
        g.add(t)
    removed = 0
    for node in list(g.subjects(RDF.type, OWL.AllDifferent)):
        for p in (OWL.distinctMembers, OWL.members):
            lst = g.value(node, p)
            if lst is not None:
                Collection(g, lst).clear()
                g.remove((node, p, lst))
        g.remove((node, RDF.type, OWL.AllDifferent))
        removed += 1
    lines = sorted(line for line in to_canonical_graph(g).serialize(format="nt").splitlines() if line.strip())
    return ("\n".join(lines) + "\n").encode("utf-8"), removed


def close_all_drinks(flavours):
    """T3: every drink gets hasFlavour only {the flavours HermiT inferred on the KB}."""
    def change(onto, e):
        for d, fs in flavours.items():
            filler = OneOf([e(f) for f in fs]) if fs else o2.Nothing
            e(d).is_a.append(e("hasFlavour").only(filler))
        return {"closures added": len(flavours)}
    return change


def drop_closures(onto, e):
    """T4: remove every `only` restriction asserted on an individual."""
    removed = {}
    for ind in list(onto.individuals()):
        for c in list(ind.is_a):
            if isinstance(c, o2.Restriction) and c.type == o2.ONLY:
                ind.is_a.remove(c)
                removed[c.property.name] = removed.get(c.property.name, 0) + 1
    return {"closures removed": removed}


def general_flavour_axioms(onto, e):
    """T6: for each flavour f, the general axiom (GCI)
    Drink and (hasIngredient only (not (hasFlavour value f))) SubClassOf not (hasFlavour value f).

    It is written as a temporary class TMP_GEN_f, equivalent to the left side and a
    subclass of the right side; this entails the axiom and adds nothing else about
    the KB names. Only `value` and `only` are used on the property hasFlavour.
    """
    for f in FLAVOURS:
        left = e("Drink") & e("hasIngredient").only(Not(e("hasFlavour").value(e(f))))
        oc.tmp("GEN_" + f, left).is_a.append(Not(e("hasFlavour").value(e(f))))
    return {"general axioms added": len(FLAVOURS)}


def plain_times(change, label):
    """PLAIN_RUNS fresh runs without query classes: [(consistent, seconds)]."""
    def build(onto, e):
        if change:
            change(onto, e)
        return {}
    times = []
    for _ in range(PLAIN_RUNS):
        *_, consistent, seconds = oc.run(build)
        times.append((consistent, seconds))
    print(f"{label} plain: " + ", ".join(f"{s:.2f} ({'ok' if c else 'INCONSISTENT'})" for c, s in times),
          flush=True)
    return times


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def names(items):
    return ", ".join(f"`{i}`" for i in items) if items else "(empty)"


def times_cell(res):
    return " / ".join(f"{t:.2f}" for t in res["times"])


def main():
    started = datetime.datetime.now()
    load_avg = (
        " / ".join(f"{value:.1f}" for value in os.getloadavg())
        if hasattr(os, "getloadavg")
        else "n/a (not supported on this platform)"
    )

    # T5 first: it is the baseline for T1 to T4.
    t5 = run_test("T5 current KB")
    base_e = t5["e"]
    all_drinks = drinks(t5)
    flavours = {d: sorted(f.name for f in base_e(d).hasFlavour) for d in all_drinks}
    tom_satisfiable = base_e("DrinkForTom") not in set(t5["world"].inconsistent_classes())

    t1 = run_test("T1 na_gin_tonic closed", close_na_gin_tonic)
    nt_noad, n_ad = nt_without_alldifferent()
    t2 = run_test("T2 na_gin_tonic closed, no AllDifferent", close_na_gin_tonic, nt=nt_noad)
    t3 = run_test("T3 option A for all drinks", close_all_drinks(flavours))
    t4 = run_test("T4 no closures on individuals", drop_closures)
    t6 = run_test("T6 one general axiom per flavour", general_flavour_axioms, n_runs=RUNS_T6)
    plain_kb = plain_times(None, "KB")
    plain_t6 = plain_times(general_flavour_axioms, "T6 axioms")

    # Cross-check by consistency tests (one fresh copy per drink, class and direction).
    print("Consistency checks:", flush=True)
    t1_change, t3_change = close_na_gin_tonic, close_all_drinks(flavours)
    checks = []  # (test id, class label, drinks checked, retrieval in, check in, check not)

    def add_rows(tid, res, change, nt, drink_list, cls_names):
        for c, (p_in, p_not) in cross_check(change, nt, drink_list, cls_names).items():
            r_in = [d for d in retrieved(res, c) if d in drink_list]
            checks.append((tid, f"`{c}`", drink_list, r_in, p_in, p_not))

    def add_cq10(tid, res, change, nt):
        d = ["na_gin_tonic"]
        p_in = [x for x in d if entailed(change, nt, x, cq10_only, negate=True)]
        p_not = [x for x in d if entailed(change, nt, x, cq10_only, negate=False)]
        r_in = [x for x in res["answers"][CQ10_ONLY] if x in d]
        checks.append((tid, "CQ10 (b)", d, r_in, p_in, p_not))
        print(f"  check CQ10 (b) {tid}: in {p_in}, not {p_not}", flush=True)

    add_rows("T1", t1, t1_change, oc.NT, all_drinks, ["DrinkForTom"])
    add_cq10("T1", t1, t1_change, oc.NT)
    add_rows("T2", t2, t1_change, nt_noad, ["na_gin_tonic"], ["DrinkForTom"])
    add_cq10("T2", t2, t1_change, nt_noad)
    add_rows("T3", t3, t3_change, oc.NT, all_drinks, ["DrinkForTom"])
    add_cq10("T3", t3, t3_change, oc.NT)
    add_rows("T4", t4, drop_closures, oc.NT, all_drinks, CHECKED)
    add_rows("T5", t5, None, oc.NT, all_drinks, CHECKED)
    add_cq10("T5", t5, None, oc.NT)
    # T6: one call takes much longer, so only na_gin_tonic is checked.
    add_rows("T6", t6, general_flavour_axioms, oc.NT, ["na_gin_tonic"], ["DrinkForTom"])
    add_cq10("T6", t6, general_flavour_axioms, oc.NT)
    found = {(row[0], row[1]): row for row in checks}
    mismatches = [row for row in checks if sorted(row[3]) != sorted(row[4])]
    t5_tom, t5_eva = found[("T5", "`DrinkForTom`")], found[("T5", "`DrinkForEva`")]
    tom_unknown = sorted(set(all_drinks) - set(t5_tom[4]) - set(t5_tom[5]))

    md = []
    out = md.append
    sha = hashlib.sha256(KB.read_bytes()).hexdigest()[:12]
    commit = oc.shell("git", "rev-parse", "--short", "HEAD")
    kb_status = oc.shell("git", "status", "--porcelain", "--", KB.name) or "unchanged since that commit"
    java = oc.shell(o2.JAVA_EXE, "-version").splitlines()[0]

    out("# Extra HermiT tests on in-memory copies of the KB")
    out("")
    out("Generated by `evaluation/extra_owl_tests.py`. Do not edit by hand: run the script again.")
    out("")
    out(f"1. Date: {started:%Y-%m-%d %H:%M}")
    out(f"2. KB: `{KB.name}`, git commit `{commit}` ({kb_status}), SHA-256 `{sha}...`")
    out(f"3. owlready2 {o2.VERSION}, rdflib {rdflib.__version__}, Python {platform.python_version()}, {java}")
    out(f"4. Machine: {platform.platform()}, {platform.processor() or platform.machine()}, "
        f"load average at start (1/5/15 min): {load_avg}")
    out("5. Every test changes a fresh in-memory copy of the KB only. The `.ttl` file is never written.")
    out("6. Reasoner call: `sync_reasoner_hermit(world, infer_property_values=True)`, with all the CQ query "
        "classes of `evaluation/owl_cqs.py` added as temporary classes (`TMP_...`).")
    out(f"7. Each test runs {RUNS} times (T6: {RUNS_T6} times, because one T6 call takes much longer), each on "
        "a fresh copy. Times are the wall clock of the HermiT call (including the start of the Java VM); the "
        "table gives the median. The retrieved answers are the union of the runs; \"Same in all runs\" says "
        "whether the runs gave the same answers.")
    out("8. Consistency checks: each drink and class tested alone on a fresh copy without query classes. "
        "`d` is proved not in C if the copy plus `d : C` is inconsistent, and proved in C if the copy plus "
        "`d : not C` is inconsistent (sound and complete). All \"proved not in C\" counts in this file come "
        "from these checks.")
    out("9. Cross-check: for the classes checked, the instances found by retrieval (\"proved in C\") are "
        "compared with the drinks proved in C by the consistency checks.")
    out("")

    out("## Summary")
    out("")
    out("Times are for the retrieval call with all query classes; for the KB alone see section 2 of "
        "`evaluation/owl_results.md`, and the T6 section for the times without query classes in this same run. "
        "\"Answers changed\" counts the CQ queries of `owl_cqs.py`.")
    out("")
    out("| Test | Change to the in-memory copy | Consistent | Unsat. named classes | Answers changed vs KB | "
        "Same in all runs | Median s | Runs (s) |")
    out("| :- | :- | :- | :- | -: | :- | -: | :- |")
    rows = [
        ("T1", "`na_gin_tonic : hasFlavour only {herbal, bitter}`", t1),
        ("T2", f"T1 assertion, `AllDifferent` removed ({n_ad} axiom)", t2),
        ("T3", f"option A of D13 on all {len(flavours)} drinks", t3),
        ("T4", "all closure axioms on individuals removed", t4),
        ("T5", "none (the KB)", t5),
        ("T6", f"one general axiom per flavour ({len(FLAVOURS)} axioms), no closure on drinks", t6),
    ]
    for tid, what, r in rows:
        ch = changes(t5, r)
        out(f"| {tid} | {what} | {'yes' if r['consistent'] else '**NO**'} | "
            f"{(names(r['unsat_named']) if r['unsat_named'] else 'none') if r['consistent'] else '-'} | "
            f"{'-' if ch is None else len(ch)} | {'yes' if r['stable'] else '**NO**'} | "
            f"{r['median']:.2f} | {times_cell(r)} |")
    out("")

    def changes_table(r):
        ch = changes(t5, r)
        if ch is None:
            out("Not compared: the copy is inconsistent.")
        elif not ch:
            out("No query answer differs from the KB (T5).")
        else:
            out("| Query | KB (T5) | This test |")
            out("| :- | :- | :- |")
            for label, before, after in ch:
                out(f"| `{label}` | {names(before)} | {names(after)} |")
        out("")

    # T1
    out("## T1. Close the flavours of `na_gin_tonic` only")
    out("")
    out(f"Added: `na_gin_tonic : hasFlavour only {{herbal, bitter}}`. On the KB, HermiT infers through the "
        f"property chain that `na_gin_tonic` has the flavours {names(flavours['na_gin_tonic'])}.")
    out("")
    out(f"1. Consistent: {'yes' if t1['consistent'] else '**NO**'}; unsatisfiable named classes: "
        f"{names(t1.get('unsat_named', [])) if t1.get('unsat_named') else 'none'}")
    out(f"2. `DrinkForTom`: {names(t1['answers']['DrinkForTom'])} (KB: {names(t5['answers']['DrinkForTom'])})")
    out(f"3. CQ10 (b) `Mocktail and hasFlavour only (inverse(hasFlavour) value gin_tonic)`: "
        f"{names(t1['answers'][CQ10_ONLY])} (KB: {names(t5['answers'][CQ10_ONLY])})")
    out("")
    out("All query answers that differ from the KB:")
    out("")
    changes_table(t1)

    # T2
    out("## T2. The T1 assertion without `AllDifferent`")
    out("")
    out(f"The copy is the KB without the `AllDifferent` axiom on the six flavours ({n_ad} axiom removed), "
        "plus the T1 assertion.")
    out("")
    out(f"1. Consistent: {'yes' if t2['consistent'] else '**NO**'}; unsatisfiable named classes: "
        f"{names(t2.get('unsat_named', [])) if t2.get('unsat_named') else 'none'}")
    if t2["consistent"]:
        out(f"2. `DrinkForTom`: {names(t2['answers']['DrinkForTom'])}")
        out(f"3. CQ10 (b): {names(t2['answers'][CQ10_ONLY])}")
    out(f"4. HermiT time (median of {RUNS}): {t2['median']:.2f} s (runs: {times_cell(t2)} s)")
    out("")
    out("All query answers that differ from the KB:")
    out("")
    changes_table(t2)

    # T3
    no_flavour = [d for d, fs in flavours.items() if not fs]
    out("## T3. Option A of D13: close the flavours of every drink")
    out("")
    out(f"Each of the {len(flavours)} drinks gets `hasFlavour only {{...}}` with exactly the flavours HermiT "
        f"inferred for it on the KB (T5). Drinks with no inferred flavour get `hasFlavour only owl:Nothing`: "
        f"{names(no_flavour)}.")
    out("")
    out(f"1. Consistent: {'yes' if t3['consistent'] else '**NO**'}; unsatisfiable named classes: "
        f"{names(t3.get('unsat_named', [])) if t3.get('unsat_named') else 'none'}")
    if t3["consistent"]:
        out(f"2. `DrinkForTom`: {names(t3['answers']['DrinkForTom'])}")
        out(f"3. CQ10 (b): {names(t3['answers'][CQ10_ONLY])}")
        out(f"4. Same changes as T1: {'yes' if changes(t5, t3) == changes(t5, t1) else 'no'}")
    out("")
    out("All query answers that differ from the KB:")
    out("")
    changes_table(t3)

    # T4
    removed = t4["info"].get("closures removed", {})
    out("## T4. No closure axioms on individuals")
    out("")
    out(f"Removed from the copy: {sum(removed.values())} `only` restrictions asserted on individuals ("
        + ", ".join(f"{n} on `{p}`" for p, n in sorted(removed.items())) + ").")
    out("")
    if t4["consistent"]:
        n = len(all_drinks)
        out(f"1. Consistent: yes; unsatisfiable named classes: "
            f"{names(t4['unsat_named']) if t4['unsat_named'] else 'none'}")
        out("")
        out("\"Check\" is the consistency test (sound and complete, one drink at a time); \"retrieval\" is the "
            "number of returned instances of the class. \"Proved not\" counts come from the checks only.")
        out("")
        out("| Drinks | KB (T5) check | KB (T5) retrieval | T4 check | T4 retrieval |")
        out("| :- | -: | -: | -: | -: |")
        rows_t4 = [(f"proved not `{c}`", c, 5, None) for c in CHECKED]
        rows_t4 += [(f"proved in `{c}`", c, 4, 3) for c in ["Mocktail", "VeganDrink", "DrinkForSara"]]
        for text, c, i_check, i_retr in rows_t4:
            kb, nc = found[("T5", f"`{c}`")], found[("T4", f"`{c}`")]
            kb_r = "-" if i_retr is None else f"{len(kb[i_retr])} / {n}"
            nc_r = "-" if i_retr is None else f"{len(nc[i_retr])} / {n}"
            out(f"| {text} | {len(kb[i_check])} / {n} | {kb_r} | {len(nc[i_check])} / {n} | {nc_r} |")
        out(f"| `{CQ7}` unsatisfiable (CQ7) | {'yes' if CQ7 in t5['unsat_query'] else 'no'} | | "
            f"{'yes' if CQ7 in t4['unsat_query'] else 'no'} | |")
        out("")
        out(f"`Mocktail` instances without closures: {names(oc.members(t4['e']('Mocktail')))}.")
        out("")
    else:
        out("1. Consistent: **NO**")
        out("")
    out("All query answers that differ from the KB:")
    out("")
    changes_table(t4)

    # T5
    out("## T5. The KB as it is")
    out("")
    out(f"1. Consistent: {'yes' if t5['consistent'] else '**NO**'}; unsatisfiable named classes: "
        f"{names(t5['unsat_named']) if t5['unsat_named'] else 'none'}")
    out(f"2. Proved not `DrinkForEva` (consistency checks): {len(t5_eva[5])} of {len(all_drinks)} drinks; "
        f"`DrinkForEva`: {names(t5['answers']['DrinkForEva'])}")
    out(f"3. Proved not `DrinkForTom` (consistency checks): {len(t5_tom[5])} of {len(all_drinks)} drinks; "
        f"`DrinkForTom`: {names(t5['answers']['DrinkForTom'])}")
    out(f"4. Drinks proved neither in nor not in `DrinkForTom`: {names(tom_unknown)}")
    out(f"5. `DrinkForTom` satisfiable: {'yes' if tom_satisfiable else 'no'}")
    out(f"6. CQ10 (b): {names(t5['answers'][CQ10_ONLY])}")
    out("")

    # T6
    def plain_cell(times):
        secs = [s for _, s in times]
        ok = "consistent in all runs" if all(c for c, _ in times) else "**NOT consistent in all runs**"
        return (f"median {statistics.median(secs):.2f} s (runs: {' / '.join(f'{s:.2f}' for s in secs)} s), "
                f"{ok}")

    out("## T6. One general axiom per flavour")
    out("")
    out(f"For each of the {len(FLAVOURS)} flavours f ({names(FLAVOURS)}), the copy gets one general class axiom:")
    out("")
    out("```text")
    out("Drink and (hasIngredient only (not (hasFlavour value f)))  SubClassOf  not (hasFlavour value f)")
    out("```")
    out("")
    out("In DL: `Drink ⊓ ∀hasIngredient.¬∃hasFlavour.{f} ⊑ ¬∃hasFlavour.{f}`. A drink none of whose ingredients "
        "has flavour f does not have flavour f. This is the converse of the property chain "
        "`hasIngredient o hasFlavour SubPropertyOf hasFlavour`, stated once per flavour. Only `value` and `only` "
        "are used on `hasFlavour`, so the copy stays in OWL 2 DL. No flavour closure is added on any drink. "
        "Each axiom is written as a temporary class `TMP_GEN_f`, equivalent to the left side and a subclass of "
        "the right side.")
    out("")
    out(f"1. Consistent: {'yes' if t6['consistent'] else '**NO**'}; unsatisfiable named classes: "
        f"{names(t6.get('unsat_named', [])) if t6.get('unsat_named') else 'none'}")
    if t6["consistent"]:
        out(f"2. `DrinkForTom`: {names(t6['answers']['DrinkForTom'])} (KB: {names(t5['answers']['DrinkForTom'])})")
        out(f"3. CQ10 (b): {names(t6['answers'][CQ10_ONLY])} (KB: {names(t5['answers'][CQ10_ONLY])})")
        out(f"4. Same changes as T1: {'yes' if changes(t5, t6) == changes(t5, t1) else 'no'}")
    out(f"5. HermiT time with all query classes ({RUNS_T6} runs, fewer than for the other tests): median "
        f"{t6['median']:.2f} s (runs: {times_cell(t6)} s)")
    out(f"6. HermiT time without query classes, {PLAIN_RUNS} runs each, measured in this same session:")
    out(f"    1. KB plus the {len(FLAVOURS)} axioms: {plain_cell(plain_t6)}")
    out(f"    2. KB alone: {plain_cell(plain_kb)}")
    out("")
    out("All query answers that differ from the KB:")
    out("")
    changes_table(t6)

    # Cross-check
    out("## Cross-check by consistency tests")
    out("")
    out("\"Retrieval (in)\" is the number of drinks returned as instances of the class in the runs above. "
        "\"Check (in / not)\" is the number of drinks proved in the class / proved not in the class by the "
        "consistency tests (one fresh copy per drink, class and direction, without query classes). "
        "\"Same\" compares the drinks of \"Retrieval (in)\" with the drinks proved in the class.")
    out("")
    out("| Test | Class | Drinks checked | Retrieval (in) | Check (in / not) | Same |")
    out("| :- | :- | -: | -: | :- | :- |")
    for tid, label, dl, r_in, p_in, p_not in checks:
        same = sorted(r_in) == sorted(p_in)
        out(f"| {tid} | {label} | {len(dl)} | {len(r_in)} | {len(p_in)} / {len(p_not)} | "
            f"{'yes' if same else '**NO**'} |")
    out("")
    if mismatches:
        out("Rows where the two lists differ:")
        out("")
        for tid, label, dl, r_in, p_in, p_not in mismatches:
            out(f"1. {tid}, {label}: only in the check: {names(sorted(set(p_in) - set(r_in)))}; "
                f"only in retrieval: {names(sorted(set(r_in) - set(p_in)))}.")
    else:
        out("Retrieval and the consistency checks agree on every row.")
    out("")

    OUT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"DrinkForTom: T5 {t5['answers']['DrinkForTom']}, T1 {t1['answers'].get('DrinkForTom') if t1['consistent'] else '-'}, "
          f"T2 {t2['answers'].get('DrinkForTom') if t2['consistent'] else '-'}, "
          f"T3 {t3['answers'].get('DrinkForTom') if t3['consistent'] else '-'}, "
          f"T6 {t6['answers'].get('DrinkForTom') if t6['consistent'] else '-'}")
    print(f"T6 plain: {[round(s, 2) for _, s in plain_t6]}; KB plain: {[round(s, 2) for _, s in plain_kb]}")
    print(f"T5 (checks): not Eva {len(t5_eva[5])}, not Tom {len(t5_tom[5])}, "
          f"Tom unknown {tom_unknown}, DrinkForTom satisfiable {tom_satisfiable}")
    print(f"T4 removed: {removed}")
    for tid, _, r in rows:
        print(tid, "changes:", changes(t5, r))
    print(f"Written: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
