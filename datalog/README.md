# Datalog version of the drinks knowledge base

This folder holds the second formalism of the project: the drinks knowledge base written in Datalog with negation, for the engine [Nemo](https://github.com/knowsys/nemo).

**Status (step 2 of the plan):** facts from the five CSV files, the class hierarchy, the integrity checks, the drink classes (alcoholic, mocktail, vegan, strong), and the competency questions CQ3, CQ4 and CQ7. Flavours and customers are imported but not used yet (planned for the next step: CQ1, 2, 5, 6, 8, 9, 10).

## How to run

Engine: **Nemo v0.10.1** (`nemo-cli 0.10.1`, official release binary at `~/.local/bin/nmo`). Measured on an Apple MacBook Air (M1), macOS 15.6.1.

From the project root:

```sh
~/.local/bin/nmo -I . -D datalog/results -o datalog/drinks.rls
```

1. `-I .`: the CSV paths in the program (`script/cocktails.csv`, ...) are relative to the project root.
2. `-D datalog/results`: the folder for the result files.
3. `-o`: overwrite the results of the previous run.

Or, to run it and print all answers:

```sh
bash datalog/run.sh
```

Run times (median of 3 runs):

```sh
python3 datalog/time_runs.py
```

## Files

| File | What it is |
| :- | :- |
| `drinks.rls` | The Datalog program (facts import, hierarchy, checks, drink classes, CQs) |
| `run.sh` | Runs the program once and prints the answers |
| `time_runs.py` | Runs the program 3 times and prints the median times (standard library only) |
| `results/` | Output of the last run: one CSV file per exported predicate |

The program has six parts:

1. **Facts.** The five CSV files of `script/` are imported directly with `@import`, the same files that built the OWL KB. List cells are split inside Nemo with the string functions `STRBEFORE`, `STRAFTER` and `CONTAINS` ("AnimalProduct and Liqueur" gives two types, "sour;citrus" gives two flavours). No Python generator is needed.
2. **Class hierarchy.** One rule per `rdfs:subClassOf` axiom of `KnowledgeBase-Drink.ttl`, for example `isa(?X, "Spirit") :- isa(?X, "Gin").  % Gin ⊑ Spirit`.
3. **Domain and range.** One rule per `rdfs:domain` and `rdfs:range` axiom of the properties that have facts.
4. **Integrity checks.** Disjoint classes and D11 (every drink has an ingredient) produce rows in `error`, which must be empty. A `warning` lists ingredients whose type is incomplete.
5. **Drink classes.** `alcoholicDrink`, `mocktail`, `veganDrink`, `strongDrink`, with the same meaning as the OWL definitions.
6. **Competency questions.** `cq3_vegan`, `cq4_strong`, `cq7_strong_mocktail`, and a `summary` with the number of answers.

## Results and comparison with OWL (HermiT)

The OWL answers come from HermiT (owlready2 0.51) on `KnowledgeBase-Drink.ttl`, run on 4 December 2026. The Datalog answers come from `results/`.

| Question | OWL class | OWL (HermiT) | Datalog (Nemo) | Same answer set? |
| :- | :- | :- | :- | :- |
| Alcoholic drinks | `AlcoholicDrink` | 19 | 19 | equal |
| Mocktails | `Mocktail` | 9 | 9 | equal |
| CQ3 Which drinks are vegan? | `VeganDrink` | 23 | 23 | equal |
| CQ4 Which drinks are strong? | `StrongDrink` | `long_island_iced_tea` | `long_island_iced_tea` | equal |
| CQ7 Can a mocktail be strong? | `Mocktail ⊓ StrongDrink` | unsatisfiable class: impossible for every drink | no drink in our data | same "no", different meaning (see below) |
| Integrity | consistency | consistent, no unsatisfiable class | `error` empty, `warning` empty | equal |

The four answer sets were compared name by name, not only by size. The not vegan drinks are `baileys_coffee`, `bees_knees`, `honey_lemonade`, `whiskey_sour` and `white_russian` in both formalisms.

The imported facts were also checked against an independent Python reading of the CSV files: 86 class assertions, 83 recipe rows, 41 ingredient flavours, 2 `likesIngredient`, 2 `likesFlavour` and 4 `dislikesFlavour` facts, all equal.

### CQ7: what Datalog can and cannot say

The query is `cq7_strong_mocktail(?D) :- mocktail(?D), strongDrink(?D).` and its answer is **empty**.

**What OWL says.** HermiT proves that the class `Mocktail ⊓ StrongDrink` is unsatisfiable: no drink can ever be in it, also drinks that are not in our KB. (Checked on a scratch copy of the KB with a test class `StrongMocktailTest ≡ Mocktail ⊓ StrongDrink`: HermiT lists it as unsatisfiable.) The reason: a strong drink has two spirits, a spirit is an `AlcoholicIngredient`, `AlcoholicIngredient` is disjoint from `NonAlcoholicIngredient`, so not all ingredients are non-alcoholic.

**What Datalog says.** Only: "none of our 28 drinks is both". A Datalog program computes facts about the constants in the data. It has no classes as objects and no way to talk about "every possible drink". An empty answer is a fact about this database, not a theorem.

**We can still argue about the program by hand.** Reading the rules, `strongDrink(D)` needs an ingredient that is a `Spirit`, so an `AlcoholicIngredient`. `mocktail(D)` needs every ingredient to be a `NonAlcoholicIngredient`. Both together are only possible if one ingredient is in both classes, and then the disjointness check writes a row in `error`. So, for any data: if `error` is empty, `cq7_strong_mocktail` is empty. But this argument is made by us, about the rules. Nemo does not prove it.

**Test with contradictory data** (scratch copy, real CSV files not touched): we added `fake_gin` (types `Gin and NonAlcoholicIngredient`), `fake_rum` (`Rum and NonAlcoholicIngredient`) and a drink `test_contradiction` with these two ingredients. Nemo answered CQ7 with `test_contradiction`, and `error` had two rows (`fake_gin` and `fake_rum` are "in two disjoint classes: AlcoholicIngredient and NonAlcoholicIngredient"). Datalog keeps answering and only reports the violation. In OWL the same assertions violate the disjointness axiom, so the KB would be inconsistent (not run in HermiT).

## Reasoning times

Command: `python3 datalog/time_runs.py` (3 runs of the run command above, 4 December 2026). A second measurement gave medians within 12 ms (wall clock 102 ms, engine total 88 ms, data import 76 ms, reasoning 11 ms); the reasoning time was the same.

| Measure | Median of 3 runs |
| :- | :- |
| Wall clock (whole `nmo` process) | 90 ms |
| Nemo "Reasoning completed in" (engine total) | 80 ms |
| of which data import | 67 ms |
| of which reasoning | 11 ms |
| of which data export | 0 ms |

Nemo also has `--report time`, which gives a time per rule. Every rule took 0 ms, so a time per CQ is not meaningful at this size.

## Differences with OWL

Observed in step 2. Each point has an example from our data. Experiments with changed data were run on copies of the CSV files in a scratch folder; the real files in `script/` were never changed.

### 1. Closed world: no closure axioms needed

OWL uses the open world assumption. `Mocktail` and `VeganDrink` use `only`, so in OWL every drink needs a closure axiom (`gin_tonic: hasIngredient only {gin, tonic_water}`, decision D7, discovery S1). Datalog uses the closed world assumption: the recipe rows ARE the complete list. The column `close` of `cocktails.csv` is imported but not used. Without any closure, `glass_of_lemon_soda` is a mocktail in Datalog, which is exactly the answer that was missing in OWL in S1.

### 2. "For all" becomes a double negation (negation as failure)

Datalog has no `only` (∀). The rule for `Mocktail ≡ Drink ⊓ ∀hasIngredient.NonAlcoholicIngredient` is written as "there is no ingredient that is not known to be non-alcoholic":

```
hasIngredientNotNonAlcoholic(?D) :- hasIngredient(?D, ?I), ~isa(?I, "NonAlcoholicIngredient").
mocktail(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotNonAlcoholic(?D).
```

`~` is negation as failure: `~A` is true when `A` cannot be derived. This is not the same as the classical `not` of OWL.

**"Not alcoholic" is not the same as "all ingredients non-alcoholic".** `discoveries.md` (idea 3) proposed the shorter rule `mocktail(D) :- drink(D), hasIngredient(D, _), not alcoholic(D).` The two rules differ when an ingredient is neither known as alcoholic nor known as non-alcoholic. Test (scratch copy): an ingredient `mystery_syrup` with only the type `PlantBased`, in a drink `test_syrup_drink` with lemon juice.

| | `test_syrup_drink` is a mocktail? |
| :- | :- |
| Short rule (`~alcoholicDrink`) | yes |
| Our rule (double negation) | no |
| OWL (HermiT, same test individuals with a closure axiom) | no (only `Drink` and `VeganDrink`) |

So our rule keeps the OWL meaning; the short rule turns "unknown" into "non-alcoholic". On the real data both rules give the same 9 mocktails, because every ingredient has a known alcohol status (`warning` is empty).

**Negation as failure can still differ from OWL.** `VeganDrink ≡ Drink ⊓ ∀hasIngredient.¬AnimalProduct` becomes "no ingredient is known to be an animal product". Test (scratch copy): `mystery_liqueur` with only the type `Liqueur` (a liqueur can be plant-based or not, D6), in `test_liqueur_drink` with lemon juice. Nemo: `test_liqueur_drink` is vegan. HermiT: it is an `AlcoholicDrink`, but **not** a `VeganDrink`, because nothing proves that `mystery_liqueur` is not an animal product. Datalog read "not known" as "false". The `warning` check reports such ingredients ("neither plant-based nor animal product"); on the real data it is empty, so CQ3 is equal.

### 3. Unique names

`strongDrink` needs two spirits with different names (`?S1 != ?S2`). Datalog has the unique name assumption: `"gin"` and `"vodka"` are different constants, so they are different things. OWL has no unique name assumption: the KB needs the disjoint spirit classes (`AllDisjointClasses(Gin, Rum, Tequila, Vodka, Whiskey)`, D5) to know that `gin` and `vodka` are two individuals. Example: `long_island_iced_tea` (vodka, gin, rum, tequila) is strong in both, but in Datalog the disjointness of the spirit classes plays no role in the answer.

### 4. Disjointness is a check, not an inconsistency

Datalog has no classical negation, so a Datalog program cannot be inconsistent. Each disjointness axiom becomes a `disjoint(...)` fact, and one rule writes a row in `error` when an individual is in two disjoint classes. The program still computes all the other answers. Example: the `test_contradiction` drink above (section CQ7).

### 5. Stratification

Negation is only allowed when the program can be split into layers (strata), so that a predicate never depends on its own negation. This is why the defined drink classes are separate predicates (`mocktail(?D)`) and not `isa(?D, "Mocktail")`. Test with a two-line program:

```
isa("a", "Drink").
isa(?D, "Mocktail") :- isa(?D, "Drink"), ~isa(?D, "AlcoholicDrink").
```

Nemo refuses it: `error: The rules of the program are not stratified.` In OWL there is no such restriction: `Mocktail` is a class like any other.

### 6. A missing recipe row (incomplete data)

Tests on scratch copies of `recipes.csv`:

| Change | Datalog result | Comment |
| :- | :- | :- |
| All rows of `glass_of_lemon_soda` removed | `error`: "glass_of_lemon_soda, drink without ingredients (D11)"; it is no longer a mocktail or vegan (8 mocktails, 22 vegan drinks) | The D11 check finds the mistake. With the short rule of idea 3 without `hasIngredient` (`~alcoholicDrink` only), Nemo still listed `glass_of_lemon_soda` as a mocktail: the "empty drink" problem of OWL also exists in Datalog |
| Row `gin_tonic,gin` removed | `gin_tonic` becomes a **mocktail** (10 mocktails, 18 alcoholic drinks). No error, no warning | Silent and dangerous: a gin tonic would be offered to Sara |
| Row `white_russian,cream` removed | `white_russian` becomes **vegan** (24 vegan drinks). No error, no warning | Silent |

Under the closed world assumption, a forgotten fact is read as false. In OWL, the effect depends on the closure axiom. `script/buildkb.py` generates each closure from the rows that are in the CSV files, so a closure built from the incomplete file would also say "only tonic water", and OWL would make the same mistake. Without a closure, OWL would not classify `gin_tonic` as a mocktail at all (discovery S1). Only a missing drink (no rows at all) can be detected, in both formalisms, thanks to D11.

### 7. Existential axioms

D11 is `Drink ⊑ ∃hasIngredient.Ingredient`: every drink has some ingredient, maybe an unknown one. Plain Datalog cannot invent an unknown object, so in our program D11 is a check (section 4 of the program) plus `hasIngredient(?D, ?I)` in the bodies of `mocktail` and `veganDrink`.

Nemo has an extension beyond plain Datalog: existential rules with `!` variables. Experiment (scratch copy, data with no rows for `glass_of_lemon_soda`): we added `hasIngredient(?D, !I), isa(!I, "Ingredient") :- isa(?D, "Drink").` Nemo invented an unnamed ingredient for `glass_of_lemon_soda` only (the other drinks already have one). Result: the D11 error disappeared, `glass_of_lemon_soda` was not a mocktail (the unknown ingredient is not known to be non-alcoholic), but it **was** vegan (the unknown ingredient is not known to be an animal product), and `warning` counted 2 rows for the unnamed ingredient. This mixes the open world of `∃` with the closed world of `~`. We do not use existential rules in the program.

### 8. Class-level reasoning (CQ7)

OWL reasons about classes: it proves that `Mocktail ⊓ StrongDrink` is empty for every possible drink. Datalog only computes facts about the individuals in the data. See the CQ7 section above.

## Engine notes (Nemo 0.10.1)

1. **Empty aggregates.** `#count` over an empty set produces no row, not 0. A missing line in `summary.csv` means 0 (for example "errors" and "warnings").
2. **Exports.** Strings are exported as plain text only with `format=(string, ...)` in the `@export`; without it, Nemo writes quoted string literals.
3. **Derived facts.** With the exports of the program, Nemo reports "Derived 769 facts"; with `-e idb` (export every rule predicate) it reports 958. Nemo only computes what the exports need. The exported answers are identical in both modes.
