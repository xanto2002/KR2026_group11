# Datalog version of the drinks knowledge base

This folder holds the second formalism of the project: the drinks knowledge base written in Datalog with negation, for the engine [Nemo](https://github.com/knowsys/nemo).

**Status (4 December 2026):** the program has facts from the five CSV files, the class hierarchy, the integrity checks, the drink classes, the flavour property chain, the customers with their DrinkForX classes, the serving rules, a general `fits` rule for every customer, and all ten competency questions.

## How to run

Engine: **Nemo v0.10.1** (`nemo-cli 0.10.1`, official release binary at `~/.local/bin/nmo`). Measured on a MacBook Air (Apple silicon, arm64), macOS 15.6.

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

`run.sh` ends with the name by name comparison with HermiT. To run only the comparison (after a run):

```sh
python3 datalog/compare_owl.py
```

Run times (median of 3 runs):

```sh
python3 datalog/time_runs.py
```

## Files

| File | What it is |
| :- | :- |
| `drinks.rls` | The Datalog program (facts import, hierarchy, checks, drink and customer classes, serving rules, `fits`, CQs) |
| `test_servings.csv` | 7 test servings for CQ6 (`sara,negroni`, ...), the same ones that `evaluation/owl_cqs.py` adds to the OWL KB |
| `run.sh` | Runs the program once, prints the answers and the comparison with HermiT |
| `compare_owl.py` | Compares the answers with `evaluation/owl_results.md`, name by name (standard library only) |
| `time_runs.py` | Runs the program 3 times and prints the median times (standard library only) |
| `results/` | Output of the last run: one CSV file per exported predicate |

The program has nine parts:

1. **Facts.** The five CSV files of `script/` are imported directly with `@import`, the same files that built the OWL KB. Each table is read once and copied into a normal predicate. List cells are split inside Nemo with the string functions `STRBEFORE`, `STRAFTER` and `CONTAINS` ("AnimalProduct and Liqueur" gives two types, "sour;citrus" gives two flavours). No Python generator is needed. The test servings of `test_servings.csv` give `isServed` facts.
2. **Class hierarchy.** One rule per `rdfs:subClassOf` axiom of `KnowledgeBase-Drink.ttl`, for example `isa(?X, "Spirit") :- isa(?X, "Gin").  % Gin ⊑ Spirit`.
3. **Property axioms.** One rule per `rdfs:domain` and `rdfs:range` axiom, and one rule for the property chain `hasIngredient o hasFlavour ⊑ hasFlavour` (D10).
4. **Integrity checks.** Disjoint classes, D11 (every drink has an ingredient) and a Datalog-only check that nobody likes and dislikes the same flavour (D22: OWL could state it as disjoint properties, but the axiom was left out of the KB) produce rows in `error`, which must be empty. A `warning` lists ingredients whose type is incomplete.
5. **Drink classes.** `alcoholicDrink`, `mocktail`, `veganDrink`, `strongDrink`, `replacementForGinTonic`, with the same meaning as the OWL definitions.
6. **Customers.** The six `DislikesX` classes and one rule per `DrinkForX` class (Sara, Marco, Luca, Noor, Tom, Eva, GinLover), collected in one relation `fitsByClass(Person, Drink)`.
7. **Serving rules (D14) and mistakes (CQ6).** `mistake(Person, Drink, Reason)` for every NonDrinker and Vegan, and the check of the test servings (`servingViolation`, `servingOk`).
8. **Beyond OWL.** One general rule `fits(Person, Drink)` for every customer, computed from the profile, and `fitsDifference` to compare it with `fitsByClass`.
9. **Competency questions.** `cq1_sara` to `cq10_replacement`, and a `summary` with the number of answers.

## Results and comparison with OWL (HermiT)

The OWL answers come from HermiT (owlready2 0.51) on `KnowledgeBase-Drink.ttl`, in `evaluation/owl_results.md` (KB at commit `97092e1`, run on 4 December 2026). The Datalog answers come from `results/`. Every answer set is compared name by name by `compare_owl.py`, not only by size. Its last line: **29 equal, 4 different**. The 4 differences have one cause: the drink flavours are complete under the closed world (see "Tom" below and difference 9). Its symptoms are `DrinkForTom` (empty in OWL, `na_gin_tonic` in Datalog), the two CQ9 lists of customers without a drink (OWL: `tom` and `eva`; Datalog: `eva`), and CQ10 (b) (empty in OWL, `na_gin_tonic` in Datalog).

| CQ | OWL query | OWL (HermiT) | Datalog predicate | Datalog (Nemo) | Same? | Why |
| :- | :- | :- | :- | :- | :- | :- |
| | `AlcoholicDrink` | 19 | `alcoholicDrink` | 19 | equal | |
| | `Mocktail` | 9 | `mocktail` | 9 | equal | closures not needed (difference 1) |
| CQ1 | `DrinkForSara` | 8 | `cq1_sara` | 8 | equal | |
| CQ2 | `DrinkForMarco` | 10 | `fitsByClass(marco, D)` | 10 | equal | inverse properties are swapped arguments (difference 10) |
| CQ2 | `DrinkForMarco and DrinkForSara` | `na_gin_tonic`, `virgin_mojito` | `cq2_marco_and_sara` | `na_gin_tonic`, `virgin_mojito` | equal | |
| CQ3 | `VeganDrink` | 23 | `cq3_vegan` | 23 | equal | |
| CQ4 | `StrongDrink` | `long_island_iced_tea` | `cq4_strong` | `long_island_iced_tea` | equal | unique names (difference 3) |
| CQ5 | `Drink and (hasFlavour value bitter) and (hasFlavour value citrus)` | 8 | `cq5_bitter_citrus` | 8 | equal | the chain gives the same 90 drink flavours (see below) |
| CQ6 | `DrinkForSara` [safe for Sara] | 8 | `cq6_sara_safe` | 8 | equal | |
| CQ6 | `Drink and not DrinkForSara` [proven mistake] | 20 | `cq6_sara_mistake` | 20 | equal | |
| CQ6 | `Drink and not Mocktail` [reason: alcohol] | 19 | `mistake(sara, D, "alcohol")` | 19 | equal | |
| CQ6 | `Drink and not VeganDrink` [reason: animal product] | 5 | `mistake(sara, D, "animal product")` | 5 | equal | |
| CQ6 | 7 test servings | 4 inconsistent, 3 consistent | `servingViolation`, `servingOk` | 4 violations, 3 ok | equal (7 of 7) | inconsistent KB in OWL, a row in Datalog (difference 14) |
| CQ7 | `Mocktail and StrongDrink` | unsatisfiable class: impossible for every drink | `cq7_strong_mocktail` | no drink in our data | same "no", different meaning | see CQ7 below |
| CQ8 | `DrinkForGinLover` | 10 | `cq8_gin_lover` | 10 | equal | |
| CQ9 | `DrinkForSara`, `DrinkForMarco`, `DrinkForLuca`, `DrinkForNoor` | 8, 10, 9, 8 | `fitsByClass(P, D)` | 8, 10, 9, 8 | equal | |
| CQ9 | `DrinkForTom` | (empty) | `fitsByClass(tom, D)` | `na_gin_tonic` | **different** | the drink flavours are complete under the closed world (see "Tom" below) |
| CQ9 | Tom, ingredient level query | `na_gin_tonic` | `fitsByClass(tom, D)` | `na_gin_tonic` | equal | |
| CQ9 | `DrinkForEva`, and Eva ingredient level | (empty), (empty) | `fitsByClass(eva, D)` | (empty) | equal | |
| CQ9 | mocktails proven unsuitable for Eva | 9 | `cq9_eva_disliked_mocktail` | 9 | equal | every mocktail is sweet or bitter |
| CQ9 | customers with an empty class | `tom`, `eva` | `cq9_no_fit_by_class` and `cq9_no_fit` | `eva` | **different** | because of Tom |
| CQ10 | `ReplacementForGinTonic` | `na_gin_tonic` | `cq10_replacement` | `na_gin_tonic` | equal | |
| CQ10 | (a) mocktail sharing a flavour with `gin_tonic` | `na_gin_tonic`, `virgin_mojito` | `cq10_shares_flavour` | `na_gin_tonic`, `virgin_mojito` | equal | |
| CQ10 | (b) mocktail with only flavours of `gin_tonic` | (empty) | `cq10_only_its_flavours` | `na_gin_tonic` | **different** | same cause as Tom: `only` on the drink flavours |
| | consistency | consistent, no unsatisfiable class | `error`, `warning` | both empty | equal | |

**Drink flavours.** The property chain rule gives 90 pairs (drink, flavour). A scratch script (not in the repo) asked HermiT for the `hasFlavour` values of every drink after reasoning: the same 90 pairs. The `DislikesX` classes also have the same members in both: `DislikesSweet` = `eva`, `tom`; `DislikesBitter` = `eva`; `DislikesCitrus` = `tom`; the other three are empty.

The imported facts were also checked against an independent Python reading of the CSV files: 86 class assertions, 83 recipe rows, 41 ingredient flavours, 2 `likesIngredient`, 2 `likesFlavour` and 4 `dislikesFlavour` facts, all equal.

### Tom: the reasoning example (CQ9)

Tom does not drink alcohol and dislikes sweet and citrus. OWL: `DrinkForTom ≡ Mocktail ⊓ ¬∃hasFlavour.{citrus} ⊓ ¬∃hasFlavour.{sweet}`. Datalog:

```
drinkForTom(?D) :- mocktail(?D), ~hasFlavour(?D, "citrus"), ~hasFlavour(?D, "sweet").
```

**Datalog answers `na_gin_tonic`.** Step by step:

1. `customers.csv`, row `tom,NonDrinker and NonVegan,,,sweet;citrus`: `isa(tom, NonDrinker)`, `dislikesFlavour(tom, sweet)`, `dislikesFlavour(tom, citrus)`.
2. `recipes.csv`: `hasIngredient(na_gin_tonic, non_alcoholic_gin)` and `hasIngredient(na_gin_tonic, tonic_water)`. No other row.
3. `ingredients.csv`: `non_alcoholic_gin` is a `NonAlcoholicSpirit` with flavour `herbal`; `tonic_water` is a `CarbonatedMixer` with flavour `bitter`.
4. Hierarchy (Part 2): `NonAlcoholicSpirit ⊑ NonAlcoholicIngredient` and `CarbonatedMixer ⊑ NonAlcoholicIngredient`, so both ingredients are non-alcoholic.
5. Mocktail (Part 5): no ingredient that is not non-alcoholic, so `mocktail(na_gin_tonic)`.
6. Property chain (Part 3): `hasFlavour(na_gin_tonic, herbal)` and `hasFlavour(na_gin_tonic, bitter)`. No rule can derive any other flavour for it.
7. So `hasFlavour(na_gin_tonic, citrus)` and `hasFlavour(na_gin_tonic, sweet)` are not derivable, and both negated conditions are true: `drinkForTom(na_gin_tonic)`.
8. The other 8 mocktails are all sweet (for example `lemonade` has `sugar_syrup`), so they fail the last condition.

The general rule gives the same answer: Tom has no likes (`tasteOk`), `na_gin_tonic` is a mocktail and Tom is not a Vegan (no `mistake`), and no flavour of the drink is one Tom dislikes (`~dislikedTaste`).

Nemo can print the derivation (`nmo ... --trace 'drinkForTom("na_gin_tonic")'`):

```
drinkForTom("na_gin_tonic") :- mocktail("na_gin_tonic"), ~hasFlavour("na_gin_tonic", "citrus"), ~hasFlavour("na_gin_tonic", "sweet") .
└─ mocktail("na_gin_tonic") :- isa("na_gin_tonic", "Drink"), hasIngredient("na_gin_tonic", "tonic_water"), ~hasIngredientNotNonAlcoholic("na_gin_tonic") .

hasFlavour("na_gin_tonic", "bitter") :- hasIngredient("na_gin_tonic", "tonic_water"), hasFlavour("tonic_water", "bitter") .
```

The negated conditions have no subtree: they are true because there is **no** derivation, which is what negation as failure means. For `drinkForTom("lemonade")` Nemo answers "was not derived".

**OWL answers nothing (the class is empty).** To put `na_gin_tonic` in `DrinkForTom`, HermiT must prove that it has no sweet flavour in every possible model. The chain adds `bitter` and `herbal`, but nothing says that these are its only flavours (D13, Limit). Under the open world a model where `na_gin_tonic` is also sweet is possible, so HermiT cannot classify it. The OWL KB only finds `na_gin_tonic` with the ingredient level query `Mocktail ⊓ ∀hasIngredient.∀hasFlavour.¬{sweet, citrus}`, which needs three extra things: a closure on the ingredients of every drink (D7), a closure on the flavours of every ingredient (D13), and `AllDifferent` on the six flavours (D13). Datalog needs none of them: the closed world reads the two recipe rows and the two flavour cells as complete, and the unique name assumption makes `bitter` and `sweet` different.

**Eva** dislikes sweet and bitter. All 9 mocktails are sweet or bitter, so no drink fits Eva, in both formalisms. In OWL this is proven (9 mocktails "proven unsuitable"), and Datalog lists the same 9 (`cq9_eva_disliked_mocktail`). Eva is empty for a real reason, Tom only in OWL.

### Negative preferences (the research question)

"How well can OWL and Datalog represent negative customer preferences, such as a customer who dislikes certain flavours?" What we observed:

1. **Stating** a dislike is easy in both: `tom dislikesFlavour sweet` and the classes `DislikesSweet`, ... (OWL), or the fact `dislikesFlavour(tom, sweet)` (Datalog). Both give the same `DislikesX` members.
2. **Using** a dislike is hard in OWL. "The drink has no sweet flavour" is a negative statement, and under the open world it needs closures. With closures on drinks and ingredients and `AllDifferent` on flavours, OWL answers Tom only when the question is asked about the ingredients; the drink level class `DrinkForTom` stays empty. Also no OWL rule connects the dislikes to what may be served (D14, Limit 3).
3. **In Datalog** a dislike is one negated condition on the drink flavours, and it works with no closure at all (`na_gin_tonic` for Tom). One general rule applies the dislikes of every customer (Part 8).
4. **The price of Datalog:** a missing flavour fact silently makes a drink fit. Test (scratch copy): with the flavours of `lemon_soda` removed, `glass_of_lemon_soda` fits Tom (and Eva), with no error and no warning (difference 15). An OWL answer is always safe (true in every model); a Datalog answer is only as good as the completeness of the data.
5. **Proving that a drink does NOT fit** works in both, because that is positive evidence: the drink has a disliked flavour (Eva, 9 of 9 equal).

### General rule `fits` versus the per-customer classes

`fitsByClass` (the 6 translated `DrinkForX` classes) and `fits` (one rule for every customer) give the same 36 pairs on our data; `fitsDifference` is empty. They agree because the classes were written by hand from the same profiles: Sara (mocktail and vegan), Marco (herbal, like gin), Luca (vegan and herbal), Noor (mocktail with citrus or bitter), Tom and Eva (mocktail without the disliked flavours). Like `DrinkForNoor`, the general rule puts no condition on `NonVegan` or `Drinker`.

They differ as soon as the data changes, which is the problem of D14 ("an OWL class cannot take the customer as a parameter"). Two tests on scratch copies of `customers.csv`:

| Change | General rule `fits` | Per-customer classes |
| :- | :- | :- |
| Sara becomes `Drinker and Vegan` | 23 drinks (all vegan drinks); `fitsDifference` lists 15 alcoholic vegan drinks as "only the general rule". The test servings `sara,negroni` and `sara,lemon_lime_bitters` are no longer violations | `drinkForSara` still has the 8 mocktails: the class was written for the old profile |
| New customer `ana,NonDrinker and NonVegan,,herbal,sweet` | `fits(ana, na_gin_tonic)` at once, no new rule | no class for `ana`, so `cq9_no_fit_by_class` lists `ana` and `eva`: a wrong "no drink fits" |

In Datalog the serving checks (Part 7) follow the profile too, because they are written on the customer types, as in D14 (the OWL side was not run in HermiT). The lists of suitable drinks follow the profile only with the general rule.

### CQ7: what Datalog can and cannot say

The query is `cq7_strong_mocktail(?D) :- mocktail(?D), strongDrink(?D).` and its answer is **empty**.

**What OWL says.** HermiT proves that the class `Mocktail ⊓ StrongDrink` is unsatisfiable: no drink can ever be in it, also drinks that are not in our KB. (Checked on a scratch copy of the KB with a test class `StrongMocktailTest ≡ Mocktail ⊓ StrongDrink`: HermiT lists it as unsatisfiable.) The reason: a strong drink has two spirits, a spirit is an `AlcoholicIngredient`, `AlcoholicIngredient` is disjoint from `NonAlcoholicIngredient`, so not all ingredients are non-alcoholic.

**What Datalog says.** Only: "none of our 28 drinks is both". A Datalog program computes facts about the constants in the data. It has no classes as objects and no way to talk about "every possible drink". An empty answer is a fact about this database, not a theorem.

**We can still argue about the program by hand.** Reading the rules, `strongDrink(D)` needs an ingredient that is a `Spirit`, so an `AlcoholicIngredient`. `mocktail(D)` needs every ingredient to be a `NonAlcoholicIngredient`. Both together are only possible if one ingredient is in both classes, and then the disjointness check writes a row in `error`. So, for any data: if `error` is empty, `cq7_strong_mocktail` is empty. But this argument is made by us, about the rules. Nemo does not prove it.

**Test with contradictory data** (scratch copy, real CSV files not touched): we added `fake_gin` (types `Gin and NonAlcoholicIngredient`), `fake_rum` (`Rum and NonAlcoholicIngredient`) and a drink `test_contradiction` with these two ingredients. Nemo answered CQ7 with `test_contradiction`, and `error` had two rows (`fake_gin` and `fake_rum` are "in two disjoint classes: AlcoholicIngredient and NonAlcoholicIngredient"). Datalog keeps answering and only reports the violation. In OWL the same assertions violate the disjointness axiom, so the KB would be inconsistent (not run in HermiT).

## Reasoning times

Command: `python3 datalog/time_runs.py` (3 runs of the run command above, 4 December 2026, Apple M-series MacBook Air, macOS 15.6).

| Measure | Median of 3 runs (4 December 2026) |
| :- | -: |
| Wall clock (whole `nmo` process) | 165 ms |
| Nemo "Reasoning completed in" (engine total) | 159 ms |
| of which "Data import" | 131 ms |
| of which reasoning | 21 ms |
| of which data export | 2 ms |

1. Nemo derives 1719 facts (769 at commit `56b3215`). The current program also derives 1719 facts (checked on 4 December 2026).
2. Nemo's timing report (`--report time`) calls the "Data import" phase "Reading & Preprocessing". It grew with the size of the program: without the extra CSV file of test servings it takes the same time.
3. A time per CQ is not meaningful: all the reasoning of all ten CQs together takes 21 ms, and in the timing report no rule takes 1 ms or more.
4. HermiT needs 2.70 s (median) for the KB alone (`evaluation/owl_results.md`, KB at commit `97092e1`, 4 December 2026). HermiT times depend on details of the input that have nothing to do with the logic, and one axiom can change them a lot: see S7 and S8 in `discoveries.md`. The numbers are not directly comparable: the HermiT time includes the start of the Java VM, and HermiT solves a harder problem (open world reasoning over all models, with classification of all classes), while Nemo computes one set of facts.

## Differences with OWL

Observed while building and testing the program (from commit `56b3215` on). Each point has an example from our data. Experiments with changed data were run on copies of the CSV files in a scratch folder; the real files in `script/` were never changed.

### 1. Closed world: no closure axioms needed

OWL uses the open world assumption. `Mocktail` and `VeganDrink` use `only`, so in OWL every drink needs a closure axiom (`gin_tonic: hasIngredient only {gin, tonic_water}`, decision D7, discovery S1). Datalog uses the closed world assumption: the recipe rows ARE the complete list. The column `close` of `cocktails.csv` is imported but not used. Without any closure, `glass_of_lemon_soda` is a mocktail in Datalog, which is exactly the answer that was missing in OWL in S1.

### 2. "For all" becomes a double negation (negation as failure)

Datalog has no `only` (∀). The rule for `Mocktail ≡ Drink ⊓ ∀hasIngredient.NonAlcoholicIngredient` is written as "there is no ingredient that is not known to be non-alcoholic":

```
hasIngredientNotNonAlcoholic(?D) :- hasIngredient(?D, ?I), ~isa(?I, "NonAlcoholicIngredient").
mocktail(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotNonAlcoholic(?D).
```

`~` is negation as failure: `~A` is true when `A` cannot be derived. This is not the same as the classical `not` of OWL.

**"Not alcoholic" is not the same as "all ingredients non-alcoholic".** `discoveries.md` (S2, first written as idea 3) proposed the shorter rule `mocktail(D) :- drink(D), hasIngredient(D, _), not alcoholic(D).` The two rules differ when an ingredient is neither known as alcoholic nor known as non-alcoholic. Test (scratch copy): an ingredient `mystery_syrup` with only the type `PlantBased`, in a drink `test_syrup_drink` with lemon juice.

| | `test_syrup_drink` is a mocktail? |
| :- | :- |
| Short rule (`~alcoholicDrink`) | yes |
| Our rule (double negation) | no |
| OWL (HermiT, same test individuals with a closure axiom) | no (only `Drink` and `VeganDrink`) |

So our rule keeps the OWL meaning; the short rule turns "unknown" into "non-alcoholic". On the real data both rules give the same 9 mocktails, because every ingredient has a known alcohol status (`warning` is empty).

**The same care is needed for `VeganDrink`.** `VeganDrink ≡ Drink ⊓ ∀hasIngredient.¬AnimalProduct`. Our first rule was "no ingredient is known to be an animal product". Test (scratch copy): `mystery_liqueur` with only the type `Liqueur` (a liqueur can be plant-based or not, D6), in `test_liqueur_drink` with lemon juice. With the first rule, Nemo said `test_liqueur_drink` is vegan. HermiT: it is an `AlcoholicDrink`, but **not** a `VeganDrink`, because nothing proves that `mystery_liqueur` is not an animal product. Datalog read "not known" as "false". The rule now mirrors `Mocktail`:

```
hasIngredientNotPlantBased(?D) :- hasIngredient(?D, ?I), ~isa(?I, "PlantBased").
veganDrink(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotPlantBased(?D).
```

In OWL, for an ingredient, "not `AnimalProduct`" is the same as "`PlantBased`": the classes are disjoint (D6) and the covering axiom `Ingredient ⊑ PlantBased ⊔ AnimalProduct` (D21) puts every ingredient in one of them. With the new rule, Nemo says `test_liqueur_drink` is not vegan, as HermiT (D16, Update). The `warning` check still reports such ingredients ("neither plant-based nor animal product"). On the real data the warning is empty and the answers did not change (23 vegan drinks).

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
| All rows of `glass_of_lemon_soda` removed | `error`: "glass_of_lemon_soda, drink without ingredients (D11)"; it is no longer a mocktail or vegan (8 mocktails, 22 vegan drinks) | The D11 check finds the mistake. With the short rule of S2 without `hasIngredient` (`~alcoholicDrink` only), Nemo still listed `glass_of_lemon_soda` as a mocktail: the "empty drink" problem of OWL also exists in Datalog |
| Row `gin_tonic,gin` removed | `gin_tonic` becomes a **mocktail** (10 mocktails, 18 alcoholic drinks). No error, no warning | Silent and dangerous: a gin tonic would be offered to Sara |
| Row `white_russian,cream` removed | `white_russian` becomes **vegan** (24 vegan drinks). No error, no warning | Silent |

Under the closed world assumption, a forgotten fact is read as false. In OWL, the effect depends on the closure axiom. `script/buildkb.py` generates each closure from the rows that are in the CSV files, so a closure built from the incomplete file would also say "only tonic water", and OWL would make the same mistake. Without a closure, OWL would not classify `gin_tonic` as a mocktail at all (discovery S1). Only a missing drink (no rows at all) can be detected, in both formalisms, thanks to D11.

### 7. Existential axioms

D11 is `Drink ⊑ ∃hasIngredient.Ingredient`: every drink has some ingredient, maybe an unknown one. Plain Datalog cannot invent an unknown object, so in our program D11 is a check (section 4 of the program) plus `hasIngredient(?D, ?I)` in the bodies of `mocktail` and `veganDrink`.

Nemo has an extension beyond plain Datalog: existential rules with `!` variables. Experiment (scratch copy, data with no rows for `glass_of_lemon_soda`): we added `hasIngredient(?D, !I), isa(!I, "Ingredient") :- isa(?D, "Drink").` Nemo invented an unnamed ingredient for `glass_of_lemon_soda` only (the other drinks already have one). Result: the D11 error disappeared, `glass_of_lemon_soda` was not a mocktail (the unknown ingredient is not known to be non-alcoholic), and `warning` counted 2 rows for the unnamed ingredient. With the first `VeganDrink` rule it **was** vegan (the unknown ingredient is not known to be an animal product). With the current rule it is not vegan either (the unknown ingredient is not known to be plant-based; 22 vegan drinks). This mixes the open world of `∃` with the closed world of `~`. We do not use existential rules in the program.

### 8. Class-level reasoning (CQ7)

OWL reasons about classes: it proves that `Mocktail ⊓ StrongDrink` is empty for every possible drink. Datalog only computes facts about the individuals in the data. See the CQ7 section above.

### 9. The property chain is one rule, and the drink flavours become complete

`hasIngredient o hasFlavour ⊑ hasFlavour` (D10) becomes `hasFlavour(?D, ?F) :- hasIngredient(?D, ?I), hasFlavour(?I, ?F).` Both formalisms derive the same 90 drink flavours. The difference is what happens to the flavours that are NOT derived. Datalog reads them as false (closed world), so `na_gin_tonic` is not sweet and fits Tom. OWL reads them as unknown, so `DrinkForTom` is empty (see "Tom" above). The same cause explains CQ10 (b): `Mocktail ⊓ ∀hasFlavour.(∃hasFlavour⁻.{gin_tonic})` is empty in OWL and gives `na_gin_tonic` in Datalog (its flavours `bitter` and `herbal` are exactly the flavours of `gin_tonic`).

### 10. Inverse properties and hasValue need no special construct

`DrinkForMarco ≡ Drink ⊓ ∃hasFlavour.(∃hasFlavour⁻.(∃likesIngredient⁻.{marco}))` uses two inverse properties and a nominal. In Datalog an inverse property is the same predicate with the arguments swapped, and `hasValue :marco` is the constant `"marco"`:

```
drinkForMarco(?D) :- isa(?D, "Drink"), hasFlavour(?D, ?F), hasFlavour(?X, ?F), likesIngredient("marco", ?X).
```

The nested restriction becomes a flat join on `?F` and `?X`. The answers of `DrinkForMarco`, `DrinkForLuca`, `DrinkForGinLover` and `ReplacementForGinTonic` are equal in both.

### 11. The complement becomes negation as failure

`¬∃hasFlavour.{sweet}` (OWL) and `~hasFlavour(?D, "sweet")` (Datalog) look the same but are not. OWL `¬` means "it is proven that the drink is not sweet"; Datalog `~` means "it cannot be derived that the drink is sweet". Example: `DrinkForTom` (point 9). For the drinks with a disliked flavour both agree (Eva, 9 mocktails).

### 12. The customer as a parameter (D14)

An OWL class has no parameter, so the KB has one `DrinkForX` class per customer. A Datalog rule can have the customer as a variable: `fits(?P, ?D)` works for every customer from the profile in `customers.csv`. On our data it gives the same 36 pairs as the 6 classes. After a profile change or a new customer, only the general rule follows the data (see the table "General rule `fits` versus the per-customer classes").

### 13. "No drink fits P" is negation over a projection (CQ9)

```
hasFit(?P) :- fits(?P, ?D).
cq9_no_fit(?P) :- isa(?P, "Person"), ~hasFit(?P).
```

`hasFit` first forgets the drink (a projection), and then the negation says "there is no drink at all". In textbook Datalog every variable of a negated atom must also occur in a positive atom (safety), so the helper predicate is needed. Nemo also accepts the one line form `isa(?P, "Person"), ~fits(?P, ?D)` and reads the variable `?D`, which occurs only under the negation, as "there is no `?D`": tested on a scratch copy, it also gives `eva`. We keep the helper, because it shows the projection explicitly. In OWL there is no `fits` property, only one class per customer, so CQ9 was answered outside the KB: `evaluation/owl_cqs.py` checks which `DrinkForX` classes are empty. Datalog answers CQ9 inside the program, and with the general rule also for customers added later.

### 14. A wrong serving is a row, not an inconsistency

`NonDrinker ⊑ ∀isServed.Mocktail` and `Vegan ⊑ ∀isServed.VeganDrink` (D14) become `mistake(P, D, Reason)` and the check `servingViolation(P, D, Reason) :- isServed(P, D), mistake(P, D, Reason)`. The same 7 test servings give the same verdicts (4 wrong, 3 fine). Three differences:

1. In OWL a wrong serving makes the whole KB inconsistent, and an inconsistent KB entails everything. So `evaluation/owl_cqs.py` adds each serving alone to a fresh copy. In Datalog all 7 servings are loaded together (`test_servings.csv`), and all the other answers stay the same.
2. The violations are reported in their own predicate, not in `error`. `error` means "the KB data is wrong" and stays empty; a violation means "this serving breaks a rule".
3. The Datalog rule only checks. In OWL, `NonDrinker ⊑ ∀isServed.Mocktail` can also infer: with `sara isServed X`, a drink `X` without a closure axiom would become a `Mocktail` (D14, Limit 2). In Datalog the rule goes one way: with `sara isServed negroni` loaded, `mocktail` still has 9 drinks and the negroni is not one of them.

### 15. A missing flavour (incomplete data)

Test on a scratch copy of `ingredients.csv`: the flavours of `lemon_soda` (`sweet;citrus`) removed. Result: `glass_of_lemon_soda` has no flavour at all, so it fits Tom (next to `na_gin_tonic`), it fits Eva (`cq9_no_fit` becomes empty), and it is in `cq10_only_its_flavours` (a drink with no flavour has "only" gin tonic flavours). No error, no warning. This is the same danger as the missing recipe row (point 6): under the closed world a forgotten fact is read as false, and with negation a false fact can make an answer appear. In OWL the effect would depend on the D13 closure of `lemon_soda`: a closure written from the incomplete list would close the flavours away, and the ingredient level query would make the same mistake; without that closure OWL would give no answer (not run in HermiT).

## Engine notes (Nemo 0.10.1)

1. **Empty aggregates.** `#count` over an empty set produces no row, not 0. A missing line in `summary.csv` means 0 (for example "errors" and "warnings").
2. **Exports.** Strings are exported as plain text only with `format=(string, ...)` in the `@export`; without it, Nemo writes quoted string literals.
3. **Derived facts.** With the exports of the program, Nemo reports "Derived 1719 facts"; with `-e idb` (export every rule predicate) it reports 1915. Nemo only computes what the exports need. The 28 exported answer files are identical in both modes.
4. **Derivation traces.** `--trace 'fact'` prints the rules and facts that derive a fact (used for Tom above). A negated condition has no subtree.
