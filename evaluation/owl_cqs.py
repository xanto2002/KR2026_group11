"""HermiT evaluation of the OWL knowledge base (group 11, drinks).

Run from the project root:   .venv/bin/python evaluation/owl_cqs.py

What it does:
  1. Loads KnowledgeBase-Drink.ttl into a fresh owlready2 World and runs HermiT
     (infer_property_values=True, needed for the chain hasIngredient o hasFlavour).
     Reports consistency and the unsatisfiable named classes.
  2. Times the HermiT call in 3 fresh Worlds and reports the median, plus 5 runs
     on shuffled copies of the input, because the time depends on triple order.
  3. Counts names, complex definitions and OWL constructs from the parsed graph.
  4. Answers the 10 competency questions. A query that is not a named class is
     added as a TEMPORARY class (name starts with TMP_) to an in-memory copy.
     The .ttl file is only read, never written.
  5. Checks the class-level effect of the covering axioms on Ingredient (D21):
     test classes on the KB, and on an in-memory copy without the two axioms.
  6. Tests the rejected option of D22: the axiom DisjointObjectProperties(likesFlavour,
     dislikesFlavour) is NOT in the KB. It is added to an in-memory copy only, to compare
     `noor dislikesFlavour citrus`, the time of the KB and the CQ answers with and without it.

Results go to evaluation/owl_results.md (overwritten on every run).
"""

import datetime
import hashlib
import io
import os
import platform
import random
import statistics
import subprocess
import time
from pathlib import Path

import owlready2 as o2
import rdflib
from owlready2 import Not, OneOf, Inverse, Thing, OwlReadyInconsistentOntologyError
from rdflib import BNode, URIRef, OWL, RDF, RDFS
from rdflib.compare import to_canonical_graph

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "KnowledgeBase-Drink.ttl"
OUT = ROOT / "evaluation" / "owl_results.md"
BASE = "http://example.org/kr-group11/drinks#"

# owlready2 cannot read Turtle, so we parse the file once with rdflib and give
# owlready2 the same triples as N-Triples (in memory).
# HermiT's time depends on the ORDER of the triples, and rdflib gives blank nodes
# random labels in every process. So we use the canonical form (fixed blank node
# labels) and sort the lines: the same KB then always gives the same input.
GRAPH = rdflib.Graph().parse(KB, format="turtle")
NT_LINES = sorted(line for line in to_canonical_graph(GRAPH).serialize(format="nt").splitlines() if line.strip())
NT = ("\n".join(NT_LINES) + "\n").encode("utf-8")
ORDER_SEEDS = [1, 2, 3, 4, 5]  # fixed shuffles of NT_LINES for the order check (section 2)

# The rejected option of D22 (section 7): the KB plus one triple, in the same sorted order.
DISJOINT_TRIPLE = f"<{BASE}dislikesFlavour> <{OWL.propertyDisjointWith}> <{BASE}likesFlavour> ."
NT_WITH_DISJOINT = ("\n".join(sorted(NT_LINES + [DISJOINT_TRIPLE])) + "\n").encode("utf-8")


# ----------------------------------------------------------------------------
# Reasoner helpers
# ----------------------------------------------------------------------------

def fresh_copy(nt=NT):
    """A new World with its own in-memory copy of the KB."""
    world = o2.World()
    onto = world.get_ontology(BASE.rstrip("#")).load(fileobj=io.BytesIO(nt), format="ntriples")
    return world, onto


def run(build=None, nt=NT):
    """Load a fresh copy, let `build` add temporary classes or facts, run HermiT.

    `build(onto, e)` gets the ontology and a lookup function e("Name") that
    returns a KB entity (and fails if the name does not exist in the KB).
    It returns a dict {label: class} of the classes we want to read.
    Returns (world, e, classes, consistent, seconds).
    """
    world, onto = fresh_copy(nt)

    def e(name):
        entity = world[BASE + name]
        if entity is None:
            raise KeyError(f"'{name}' is not a name in the KB")
        return entity

    classes = {}
    if build:
        with onto:  # everything added here goes into the in-memory copy only
            classes = build(onto, e) or {}

    start = time.perf_counter()
    try:
        o2.sync_reasoner_hermit(world, infer_property_values=True, debug=0)
        consistent = True
    except OwlReadyInconsistentOntologyError:
        consistent = False
    seconds = time.perf_counter() - start
    return world, e, classes, consistent, seconds


def tmp(name, expr):
    """Create the temporary class TMP_<name> equivalent to `expr`."""
    cls = o2.types.new_class("TMP_" + name, (Thing,))
    cls.equivalent_to.append(expr)
    return cls


def members(cls):
    """Sorted names of the (inferred) instances of a class."""
    return sorted(i.name for i in cls.instances())


def unsatisfiable(world):
    """Named classes that HermiT proved equivalent to owl:Nothing."""
    return sorted(c.name for c in world.inconsistent_classes() if c is not o2.Nothing)


# ----------------------------------------------------------------------------
# Counts from the parsed graph (rdflib)
# ----------------------------------------------------------------------------

def named(rdf_type):
    return {s for s in GRAPH.subjects(RDF.type, rdf_type) if isinstance(s, URIRef)}


def walk(node):
    """All (predicate, object) pairs inside an anonymous class expression."""
    for p, o in GRAPH.predicate_objects(node):
        yield p, o
        if isinstance(o, BNode):
            yield from walk(o)


# label -> (how to count it, is it part of ALC)
# ("p", X): number of triples with predicate X;  ("t", X): number of nodes of rdf:type X
# a list of such tuples: the sum of their counts
CONSTRUCTS = {
    "intersection (and)": (("p", OWL.intersectionOf), True),
    "union (or)": (("p", OWL.unionOf), True),
    "complement (not)": (("p", OWL.complementOf), True),
    "some (someValuesFrom)": (("p", OWL.someValuesFrom), True),
    "only (allValuesFrom)": (("p", OWL.allValuesFrom), True),
    "nominals (oneOf)": (("p", OWL.oneOf), False),
    "hasValue": (("p", OWL.hasValue), False),
    "inverse property (inverseOf)": (("p", OWL.inverseOf), False),
    "qualified cardinality (min/max/exact)": (("p", OWL.minQualifiedCardinality, OWL.maxQualifiedCardinality, OWL.qualifiedCardinality), False),
    "unqualified cardinality": (("p", OWL.minCardinality, OWL.maxCardinality, OWL.cardinality), False),
    "property chain": (("p", OWL.propertyChainAxiom), False),
    "AllDifferent": (("t", OWL.AllDifferent), False),
    "differentFrom / sameAs": (("p", OWL.differentFrom, OWL.sameAs), False),
    "disjointWith (pairs)": (("p", OWL.disjointWith), False),
    "AllDisjointClasses": (("t", OWL.AllDisjointClasses), False),
    "disjoint object properties": ([("p", OWL.propertyDisjointWith), ("t", OWL.AllDisjointProperties)], False),
    "domain": (("p", RDFS.domain), False),
    "range": (("p", RDFS.range), False),
}
# Disjointness, domain and range are axioms that ALC can already express
# (A and B SubClassOf Nothing, (some R Thing) SubClassOf C, Thing SubClassOf (R only C)).
# Disjoint object properties are NOT in this set: role disjointness is the R of SROIQ.
EXPRESSIBLE_IN_ALC = {"disjointWith (pairs)", "AllDisjointClasses", "domain", "range", "unqualified cardinality"}


def count_construct(kind, pairs=None):
    if isinstance(kind, list):
        return sum(count_construct(k, pairs) for k in kind)
    how, *iris = kind
    if pairs is not None:  # count inside the definitions only
        return sum(1 for p, o in pairs if (how == "p" and p in iris) or (how == "t" and p == RDF.type and o in iris))
    if how == "p":
        return sum(len(list(GRAPH.subject_objects(i))) for i in iris)
    return sum(len(list(GRAPH.subjects(RDF.type, i))) for i in iris)


def graph_counts():
    definitions = sorted((s, o) for s, o in GRAPH.subject_objects(OWL.equivalentClass) if isinstance(o, BNode))
    inside_defs = [pair for _, o in definitions for pair in walk(o)]
    constructs = {label: (count_construct(kind), count_construct(kind, inside_defs), alc)
                  for label, (kind, alc) in CONSTRUCTS.items()}
    return {
        "classes": len(named(OWL.Class)),
        "object_properties": len(named(OWL.ObjectProperty)),
        "data_properties": len(named(OWL.DatatypeProperty)),
        "individuals": len(named(OWL.NamedIndividual)),
        "definitions": [str(s).replace(BASE, "") for s, _ in definitions],
        "atomic_equivalences": sum(1 for _, o in GRAPH.subject_objects(OWL.equivalentClass) if isinstance(o, URIRef)),
        "constructs": constructs,
    }


# ----------------------------------------------------------------------------
# The competency questions
# Each entry: (CQ id, question, list of (query in Manchester syntax, builder)).
# A builder gets e("Name") and returns the class to read (named or TMP_).
# ----------------------------------------------------------------------------

def hasFlavour_value(e, flavour):
    return e("hasFlavour").value(e(flavour))


CQS = [
    ("CQ1", "Which drinks can Sara drink?", [
        ("DrinkForSara", lambda e: e("DrinkForSara")),
    ]),
    ("CQ2", "Which drinks fit both Marco and Sara?", [
        ("DrinkForMarco", lambda e: e("DrinkForMarco")),
        ("DrinkForSara", lambda e: e("DrinkForSara")),
        ("DrinkForMarco and DrinkForSara",
         lambda e: tmp("CQ2", e("DrinkForMarco") & e("DrinkForSara"))),
    ]),
    ("CQ3", "Which drinks are vegan?", [
        ("VeganDrink", lambda e: e("VeganDrink")),
        ("Drink and (hasIngredient some AnimalProduct)  [control]",
         lambda e: tmp("CQ3_control", e("Drink") & e("hasIngredient").some(e("AnimalProduct")))),
    ]),
    ("CQ4", "Which drinks are strong (at least two different spirits)?", [
        ("StrongDrink", lambda e: e("StrongDrink")),
    ]),
    ("CQ5", "Which drinks have both a citrus and a bitter taste?", [
        ("Drink and (hasFlavour value bitter) and (hasFlavour value citrus)",
         lambda e: tmp("CQ5", e("Drink") & hasFlavour_value(e, "bitter") & hasFlavour_value(e, "citrus"))),
    ]),
    ("CQ6", "Is it a mistake to serve this drink to Sara?", [
        ("DrinkForSara  [safe for Sara]", lambda e: e("DrinkForSara")),
        ("Drink and not DrinkForSara  [proven mistake]",
         lambda e: tmp("CQ6_mistake", e("Drink") & Not(e("DrinkForSara")))),
        ("Drink and not Mocktail  [reason: alcohol]",
         lambda e: tmp("CQ6_not_mocktail", e("Drink") & Not(e("Mocktail")))),
        ("Drink and not VeganDrink  [reason: animal product]",
         lambda e: tmp("CQ6_not_vegan", e("Drink") & Not(e("VeganDrink")))),
    ]),
    ("CQ7", "Can a mocktail be strong?", [
        ("Mocktail and StrongDrink", lambda e: tmp("CQ7", e("Mocktail") & e("StrongDrink"))),
    ]),
    ("CQ8", "Which drinks would a customer who likes gin enjoy, based on the flavours of gin?", [
        ("DrinkForGinLover", lambda e: e("DrinkForGinLover")),
    ]),
    ("CQ9", "Is there a customer for whom no drink fits?", [
        ("DrinkForSara", lambda e: e("DrinkForSara")),
        ("DrinkForMarco", lambda e: e("DrinkForMarco")),
        ("DrinkForLuca", lambda e: e("DrinkForLuca")),
        ("DrinkForNoor", lambda e: e("DrinkForNoor")),
        ("DrinkForTom", lambda e: e("DrinkForTom")),
        ("DrinkForEva", lambda e: e("DrinkForEva")),
        ("Mocktail and (hasIngredient only (hasFlavour only (not {sweet, citrus})))  [Tom, ingredient level]",
         lambda e: tmp("CQ9_tom_ingredients", e("Mocktail") & e("hasIngredient").only(
             e("hasFlavour").only(Not(OneOf([e("sweet"), e("citrus")])))))),
        ("Mocktail and (hasIngredient only (hasFlavour only (not {sweet, bitter})))  [Eva, ingredient level]",
         lambda e: tmp("CQ9_eva_ingredients", e("Mocktail") & e("hasIngredient").only(
             e("hasFlavour").only(Not(OneOf([e("sweet"), e("bitter")])))))),
        ("Mocktail and not (hasIngredient only (not (hasFlavour value sweet or hasFlavour value bitter)))  [proven unsuitable for Eva]",
         lambda e: tmp("CQ9_eva_unsuitable", e("Mocktail") & Not(e("hasIngredient").only(
             Not(hasFlavour_value(e, "sweet") | hasFlavour_value(e, "bitter")))))),
    ]),
    ("CQ10", "Which non-alcoholic drink could replace a gin tonic?", [
        ("ReplacementForGinTonic", lambda e: e("ReplacementForGinTonic")),
        ("Mocktail and (hasFlavour some (inverse hasFlavour value gin_tonic))  [report table: shares a flavour]",
         lambda e: tmp("CQ10_shares", e("Mocktail") & e("hasFlavour").some(Inverse(e("hasFlavour")).value(e("gin_tonic"))))),
        ("Mocktail and (hasFlavour only (inverse hasFlavour value gin_tonic))  [report table: only its flavours]",
         lambda e: tmp("CQ10_only", e("Mocktail") & e("hasFlavour").only(Inverse(e("hasFlavour")).value(e("gin_tonic"))))),
    ]),
]

# CQ6 (b): each fact is added alone to a fresh copy (isServed rules of D14).
SERVING_TESTS = [("sara", "negroni"), ("sara", "lemon_lime_bitters"), ("sara", "honey_lemonade"),
                 ("sara", "lemonade"), ("sara", "virgin_mojito"), ("eva", "negroni"),
                 ("marco", "white_russian")]

# CQ9: the class of each customer.
CUSTOMER_CLASS = {"sara": "DrinkForSara", "marco": "DrinkForMarco", "luca": "DrinkForLuca",
                  "noor": "DrinkForNoor", "tom": "DrinkForTom", "eva": "DrinkForEva"}


# Covering axioms (D21): test classes that should be unsatisfiable with the
# covering axioms on Ingredient, and the same classes without them.
COVERING_TESTS = [
    ("Drink and not AlcoholicDrink and not Mocktail",
     lambda e: tmp("COVER_mocktail", e("Drink") & Not(e("AlcoholicDrink")) & Not(e("Mocktail")))),
    ("VeganDrink and not (hasIngredient only PlantBased)",
     lambda e: tmp("COVER_vegan", e("VeganDrink") & Not(e("hasIngredient").only(e("PlantBased"))))),
]


# Disjoint properties (D22): a customer who likes a flavour now also dislikes it.
DISJOINT_TEST = ("noor", "citrus")


def covering_run(remove):
    """One HermiT call with the covering test classes, with or without the covering axioms.

    Returns ({label: satisfiable}, number of axioms removed, consistent, seconds).
    """
    removed = []

    def build(onto, e):
        if remove:  # take the union superclasses off Ingredient, in the in-memory copy only
            ingredient = e("Ingredient")
            removed.extend(c for c in ingredient.is_a if isinstance(c, o2.Or))
            for c in removed:
                ingredient.is_a.remove(c)
        return {label: make(e) for label, make in COVERING_TESTS}

    world, e, classes, consistent, seconds = run(build)
    unsat = set(world.inconsistent_classes()) if consistent else set()
    return {label: cls not in unsat for label, cls in classes.items()}, len(removed), consistent, seconds


def answer_cq(queries, nt=NT):
    """One reasoner call for one CQ: all its query classes in the same fresh copy."""
    def build(onto, e):
        return {label: make(e) for label, make in queries}
    world, e, classes, consistent, seconds = run(build, nt=nt)
    answers = {label: members(cls) for label, cls in classes.items()}
    return world, e, classes, answers, consistent, seconds


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

def shell(*cmd):
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        return (r.stdout + r.stderr).strip()
    except OSError:
        return "n/a"


def names(items):
    return ", ".join(f"`{i}`" for i in items) if items else "(empty)"


def main():
    md = []  # lines of owl_results.md
    out = md.append

    # --- Environment, so the numbers can be reproduced -----------------------
    sha = hashlib.sha256(KB.read_bytes()).hexdigest()[:12]
    commit = shell("git", "rev-parse", "--short", "HEAD")
    kb_status = shell("git", "status", "--porcelain", "--", KB.name) or "unchanged since that commit"
    java = shell(o2.JAVA_EXE, "-version").splitlines()[0]
    hermit_jars = sorted(p.name for p in (Path(o2.__file__).parent / "hermit").glob("*.jar"))

    out("# HermiT results for the OWL knowledge base")
    out("")
    out("Generated by `evaluation/owl_cqs.py`. Do not edit by hand: run the script again.")
    out("")
    out(f"1. Date: {datetime.datetime.now():%Y-%m-%d %H:%M}")
    out(f"2. KB: `{KB.name}`, git commit `{commit}` ({kb_status}), SHA-256 `{sha}...`")
    out(f"3. owlready2 {o2.VERSION}, rdflib {rdflib.__version__}, Python {platform.python_version()}, "
        f"{java}, HermiT jar(s) bundled with owlready2: {', '.join(hermit_jars)}")
    load_avg = (
        " / ".join(f"{value:.1f}" for value in os.getloadavg())
        if hasattr(os, "getloadavg")
        else "n/a (not supported on this platform)"
    )
    out(f"4. Machine: {platform.platform()}, {platform.processor() or platform.machine()}, "
        f"load average at start (1/5/15 min): {load_avg}")
    out("5. Reasoner call: `sync_reasoner_hermit(world, infer_property_values=True)`. "
        "Every time is the wall clock of that one call, so it includes the start of the Java VM "
        "and the transfer of the ontology to HermiT.")
    out("6. Queries that are not a named class are TEMPORARY classes (`TMP_...`) added to an in-memory copy. "
        "The `.ttl` file is never written.")
    out("7. The triples are given to owlready2 in canonical sorted order (fixed blank node labels), "
        "so every run on the same KB gets exactly the same input.")
    out("")

    # --- 1 and 2: consistency, coherence, time (3 fresh Worlds) --------------
    baseline = [run() for _ in range(3)]
    world, e, _, consistent, _ = baseline[0]
    times = [b[4] for b in baseline]
    unsat = unsatisfiable(world) if consistent else ["(not checked: KB inconsistent)"]
    by_type = {c: len(members(e(c))) for c in ["Drink", "Ingredient", "Flavour", "Person"]}

    out("## 1. Consistency and coherence")
    out("")
    out(f"1. Consistent: **{'yes' if all(b[3] for b in baseline) else 'NO'}** (all 3 runs)")
    out(f"2. Unsatisfiable named classes: **{names(unsat) if unsat else 'none'}**")
    out("")
    out("## 2. Reasoning time (KB without any query class)")
    out("")
    out("Three runs, each in a fresh World, with the triples in canonical sorted order.")
    out("")
    out("| Run | Seconds |")
    out("| :- | -: |")
    for i, t in enumerate(times, 1):
        out(f"| {i} | {t:.2f} |")
    out(f"| **median** | **{statistics.median(times):.2f}** |")
    out("")

    # The same triples in another order can take a very different time, so we
    # also time a few fixed shuffles of the input (same KB, same answers).
    order_times = []
    for seed in ORDER_SEEDS:
        lines = NT_LINES[:]
        random.Random(seed).shuffle(lines)
        order_times.append(run(nt=("\n".join(lines) + "\n").encode("utf-8"))[4])
    out("**Order check.** The same triples, shuffled with fixed seeds, one run each:")
    out("")
    out("| Seed | " + " | ".join(str(s) for s in ORDER_SEEDS) + " | min | median | max |")
    out("| :- |" + " -: |" * (len(ORDER_SEEDS) + 3))
    out("| Seconds | " + " | ".join(f"{t:.2f}" for t in order_times)
        + f" | {min(order_times):.2f} | {statistics.median(order_times):.2f} | {max(order_times):.2f} |")
    out("")
    out("Only the order of the input changes here, not its content. "
        "The times of the CQ calls below should be read with this spread in mind.")
    out("")

    # --- 3: counts ------------------------------------------------------------
    c = graph_counts()
    total = c["classes"] + c["object_properties"] + c["data_properties"] + c["individuals"]
    out("## 3. Size of the KB")
    out("")
    out("Counted from the parsed `.ttl` (rdflib); individuals by type from the HermiT result.")
    out("")
    out("| What | Count |")
    out("| :- | -: |")
    out(f"| Named classes | {c['classes']} |")
    out(f"| Object properties | {c['object_properties']} |")
    out(f"| Data properties | {c['data_properties']} |")
    out(f"| Named individuals | {c['individuals']} |")
    for cls, n in by_type.items():
        out(f"| ... of which `{cls}` | {n} |")
    out(f"| **Total names** (classes + properties + individuals) | **{total}** |")
    out(f"| Complex definitions (EquivalentClasses with a non-atomic expression) | {len(c['definitions'])} |")
    out(f"| EquivalentClasses between two named classes | {c['atomic_equivalences']} |")
    out("")
    out(f"Complex definitions: {names(c['definitions'])}.")
    out("")
    out("### OWL constructs")
    out("")
    out("\"Whole KB\" counts every use; \"in definitions\" counts the uses inside the complex definitions above "
        "(the rest are mostly closure axioms on individuals and general axioms).")
    out("")
    out("| Construct | ALC | Whole KB | In definitions |")
    out("| :- | :- | -: | -: |")
    for label, (n_all, n_def, alc) in c["constructs"].items():
        out(f"| {label} | {'yes' if alc else ''} | {n_all} | {n_def} |")
    out("")
    alc_missing = [label for label, (n, _, alc) in c["constructs"].items() if alc and n == 0]
    beyond = [label for label, (n, _, alc) in c["constructs"].items()
              if not alc and n > 0 and label not in EXPRESSIBLE_IN_ALC]
    out(f"1. All of ALC used: **{'yes' if not alc_missing else 'NO, missing: ' + ', '.join(alc_missing)}**")
    out(f"2. Constructs beyond ALC used ({len(beyond)}): {', '.join(beyond)}. "
        "(`hasValue` is a short form of `some` with a nominal, so a strict count may merge it with nominals. "
        "Disjoint object properties (role disjointness, the R in SROIQ) were tested and left out of the KB: "
        "D22, section 7.)")
    out("3. Class disjointness, domain and range are also used, but ALC can already express them, "
        "so they are not counted as beyond ALC.")
    out("")

    # --- 4: the competency questions -------------------------------------------
    out("## 4. Competency questions")
    out("")
    out("One HermiT call per CQ, on a fresh copy with all the query classes of that CQ.")
    out("")
    summary = []
    cq_times = {}
    cq_answers = {}
    for cq, question, queries in CQS:
        world, e, classes, answers, consistent, seconds = answer_cq(queries)
        cq_times[cq] = seconds
        cq_answers[cq] = answers
        out(f"### {cq}. {question}")
        out("")
        out(f"Reasoner call: {seconds:.2f} s, consistent: {'yes' if consistent else 'NO'}.")
        out("")
        out("| Query | # | Instances |")
        out("| :- | -: | :- |")
        for label, result in answers.items():
            out(f"| `{label}` | {len(result)} | {names(result)} |")
        out("")
        first = next(iter(answers.values()))
        summary.append(f"{cq}: {len(first)} ({next(iter(answers))})")

        if cq == "CQ6":
            out("**CQ6 (b): serving tests.** Each fact is added alone to a fresh copy, then HermiT runs. "
                "Rules in the KB (D14): `NonDrinker SubClassOf isServed only Mocktail`, "
                "`Vegan SubClassOf isServed only VeganDrink`.")
            out("")
            out("| Fact added | Result | Seconds |")
            out("| :- | :- | -: |")
            for person, drink in SERVING_TESTS:
                *_, ok, secs = run(lambda onto, e: e(person).isServed.append(e(drink)))
                out(f"| `{person} isServed {drink}` | {'consistent' if ok else '**inconsistent** (mistake)'} | {secs:.2f} |")
                summary.append(f"  {person} isServed {drink}: {'consistent' if ok else 'INCONSISTENT'}")
            out("")

        if cq == "CQ7":
            q = classes["Mocktail and StrongDrink"]
            strong = e("StrongDrink")
            supers = sorted(a.name for a in strong.ancestors() if a not in (strong, Thing))
            out(f"1. `Mocktail and StrongDrink` unsatisfiable: **{'yes' if q.name in unsatisfiable(world) else 'no'}** "
                f"(unsatisfiable classes in this run: {names(unsatisfiable(world))})")
            out(f"2. Named superclasses of `StrongDrink` after reasoning: {names(supers)}. "
                "Asserted in the KB: none (`StrongDrink` has only its definition).")
            out("")
            summary.append(f"  Mocktail and StrongDrink unsatisfiable: {q.name in unsatisfiable(world)}; "
                           f"StrongDrink superclasses: {', '.join(supers)}")

        if cq == "CQ9":
            empty = [p for p, cls in CUSTOMER_CLASS.items() if not answers[cls]]
            out(f"Customers whose class is empty: **{names(empty)}**.")
            out("")
            summary.append(f"  empty customer classes: {', '.join(empty) or 'none'}")

        if cq == "CQ10":
            flav = {d: sorted(f.name for f in e(d).hasFlavour) for d in ["gin_tonic", "na_gin_tonic"]}
            out("Flavours inferred through the property chain: "
                + "; ".join(f"`{d}`: {names(f)}" for d, f in flav.items()) + ".")
            out("")

    out("## 5. Time of each CQ call")
    out("")
    out("| CQ | Seconds |")
    out("| :- | -: |")
    for cq, t in cq_times.items():
        out(f"| {cq} | {t:.2f} |")
    out("")

    # --- 6: covering axioms (D21) ------------------------------------------------
    with_cov = [covering_run(remove=False) for _ in range(3)]
    without_cov = [covering_run(remove=True) for _ in range(3)]
    sat_with, sat_without = with_cov[0][0], without_cov[0][0]
    stable = all(r[0] == sat_with for r in with_cov) and all(r[0] == sat_without for r in without_cov)
    out("## 6. Covering axioms (class level)")
    out("")
    out("Axioms in the KB (D21): `Ingredient SubClassOf AlcoholicIngredient or NonAlcoholicIngredient`, "
        "`Ingredient SubClassOf AnimalProduct or PlantBased`. Each test class is added to a fresh copy. "
        f"\"Without covering\" removes the union superclasses of `Ingredient` from the in-memory copy "
        f"({without_cov[0][1]} axioms removed). Three runs each; the results were the same in every run: "
        f"{'yes' if stable else 'NO'}.")
    out("")
    out("| Test class | With covering (KB) | Without covering |")
    out("| :- | :- | :- |")
    word = {True: "satisfiable", False: "**unsatisfiable**"}
    for label, _ in COVERING_TESTS:
        out(f"| `{label}` | {word[sat_with[label]]} | {word[sat_without[label]]} |")
    out("")
    out(f"Consistent: with covering {'yes' if all(r[2] for r in with_cov) else 'NO'}, "
        f"without covering {'yes' if all(r[2] for r in without_cov) else 'NO'}.")
    out("")
    out("| Reasoner call | Run 1 | Run 2 | Run 3 | median |")
    out("| :- | -: | -: | -: | -: |")
    for name, rows in [("With covering", with_cov), ("Without covering", without_cov)]:
        ts = [r[3] for r in rows]
        out(f"| {name} | " + " | ".join(f"{t:.2f}" for t in ts) + f" | {statistics.median(ts):.2f} |")
    out("")
    summary.append("Covering tests (satisfiable with / without covering): "
                   + "; ".join(f"{label}: {sat_with[label]} / {sat_without[label]}" for label, _ in COVERING_TESTS))
    summary.append(f"Covering test times (median): with {statistics.median(r[3] for r in with_cov):.2f} s, "
                   f"without {statistics.median(r[3] for r in without_cov):.2f} s; stable: {stable}")

    # --- 7: the rejected option of D22 (disjoint properties) ---------------------
    # The axiom is NOT in the KB. It is added to an in-memory copy (NT_WITH_DISJOINT).
    def add_dislike(onto, e):
        e(DISJOINT_TEST[0]).dislikesFlavour.append(e(DISJOINT_TEST[1]))

    fact = f"{DISJOINT_TEST[0]} dislikesFlavour {DISJOINT_TEST[1]}"
    fact_with = [run(add_dislike, nt=NT_WITH_DISJOINT) for _ in range(3)]
    fact_without = [run(add_dislike) for _ in range(3)]
    noor = fact_without[0][1](DISJOINT_TEST[0])
    noor_types = sorted(c.name for c in noor.is_a if isinstance(c, o2.ThingClass)) if fact_without[0][3] else []
    kb_with = [run(nt=NT_WITH_DISJOINT) for _ in range(3)]
    cq_with = {cq: answer_cq(queries, nt=NT_WITH_DISJOINT) for cq, _, queries in CQS}
    equal = {cq: r[3] == cq_answers[cq] for cq, r in cq_with.items()}
    verdict = {True: "consistent", False: "**inconsistent**"}
    stable_d = len({r[3] for r in fact_with}) == 1 and len({r[3] for r in fact_without}) == 1
    med = lambda rows: statistics.median(r[4] for r in rows)

    out("## 7. Rejected option: disjoint properties (test version, not in the KB)")
    out("")
    out("The KB does **not** contain `DisjointObjectProperties(likesFlavour, dislikesFlavour)` (D22). "
        "Here the axiom is added to an in-memory copy only (one triple, "
        "`dislikesFlavour owl:propertyDisjointWith likesFlavour`, in the same sorted order). "
        "\"Without the axiom\" is the KB itself.")
    out("")
    out(f"**(a) A contradictory profile.** In the data, `{DISJOINT_TEST[0]}` likes `bitter` and `citrus`. "
        f"The fact `{fact}` is added to a fresh copy. Three runs each; the results were the same in every run: "
        f"{'yes' if stable_d else 'NO'}.")
    out("")
    out("| Fact added | With the axiom (test version) | Without the axiom (KB) | median s (with / without) |")
    out("| :- | :- | :- | -: |")
    out(f"| `{fact}` | {verdict[fact_with[0][3]]} | {verdict[fact_without[0][3]]} | "
        f"{med(fact_with):.2f} / {med(fact_without):.2f} |")
    out("")
    if noor_types:
        out(f"Without the axiom, the direct named types of `{DISJOINT_TEST[0]}` after reasoning: {names(noor_types)}.")
        out("")
    out("**(b) Reasoning time.** The KB without any query class. \"Without the axiom\" repeats the 3 runs "
        "of section 2.")
    out("")
    out("| Reasoner call | Run 1 | Run 2 | Run 3 | median | consistent |")
    out("| :- | -: | -: | -: | -: | :- |")
    for name, rows in [("KB with the axiom (test version)", kb_with), ("KB without the axiom", baseline)]:
        out(f"| {name} | " + " | ".join(f"{r[4]:.2f}" for r in rows)
            + f" | {med(rows):.2f} | {'yes' if all(r[3] for r in rows) else 'NO'} |")
    out("")
    out("**(c) CQ answers.** One call per CQ, as in section 4, on the test version. "
        f"All answers equal to section 4: **{'yes' if all(equal.values()) else 'NO'}**.")
    out("")
    out("| CQ | Answers equal | Seconds without (section 4) | Seconds with the axiom |")
    out("| :- | :- | -: | -: |")
    for cq, r in cq_with.items():
        out(f"| {cq} | {'yes' if equal[cq] else '**NO**'} | {cq_times[cq]:.2f} | {r[5]:.2f} |")
    out("")
    summary.append(f"D22 test version ({fact}): with axiom "
                   f"{'consistent' if fact_with[0][3] else 'INCONSISTENT'}, without axiom "
                   f"{'consistent' if fact_without[0][3] else 'INCONSISTENT'}; stable: {stable_d}; "
                   f"noor types without axiom: {', '.join(noor_types) or '-'}")
    summary.append(f"D22 test version KB time (median): with {med(kb_with):.2f} s, without {med(baseline):.2f} s; "
                   f"CQ answers equal: {all(equal.values())}; CQ seconds with axiom: "
                   + ", ".join(f"{cq} {r[5]:.2f}" for cq, r in cq_with.items()))

    OUT.write_text("\n".join(md), encoding="utf-8")

    # --- short summary on the terminal ------------------------------------------
    print(f"Consistent: {all(b[3] for b in baseline)}; unsatisfiable: {unsat or 'none'}")
    print(f"HermiT times: {', '.join(f'{t:.2f}' for t in times)} s; median {statistics.median(times):.2f} s; "
          f"shuffled orders: min {min(order_times):.2f}, max {max(order_times):.2f} s")
    print(f"Names: {c['classes']} classes, {c['object_properties']} object properties, "
          f"{c['individuals']} individuals ({by_type}), total {total}; "
          f"{len(c['definitions'])} complex definitions")
    print(f"ALC complete: {not alc_missing} {('missing ' + ', '.join(alc_missing)) if alc_missing else ''}; "
          f"beyond ALC: {len(beyond)}")
    print("\n".join(summary))
    print(f"Written: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
