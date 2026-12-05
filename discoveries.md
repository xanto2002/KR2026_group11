
# Discoveries

Surprises from the reasoner: what we expected, what happened, why, and how we fixed it. This is the material for the "discoveries" part of the report. Each entry points to the ontology versions before and after the fix.

## S1. "Where are the mocktails?"

**What we expected:** `glass_of_lemon_soda` (type `Drink`, `hasIngredient lemon_soda`, and `lemon_soda` is a `CarbonatedMixer`, so non-alcoholic) should be classified as a `Mocktail`.

**Definition used:** `Mocktail` Equivalent To `Drink and (hasIngredient only NonAlcoholicIngredient)`

**What happened:** the DL Query `Mocktail` (Instances) returned no individuals.

**Why:** the **Open World Assumption**. What is not written is unknown, not false. The reasoner knows that the drink has `lemon_soda`, but nobody said that this is its only ingredient. There is a possible model where the drink also has an unknown alcoholic ingredient, so the reasoner cannot conclude that ALL its ingredients are non-alcoholic.

**Contrast with `some`:** `AlcoholicDrink` (`hasIngredient some AlcoholicIngredient`) worked at once for `gin_tonic` and `gin_lemon`, because one known alcoholic ingredient is enough, and adding more ingredients can never remove it. `only` instead needs the list of ingredients to be complete.

| | `some` (∃) | `only` (∀) |
| :- | :- | :- |
| Checks | at least one ingredient of the type | every ingredient of the type |
| Works under the OWA | yes, one known example is enough | no, it needs a closed list |

**Fix:** a **closure axiom** that says the list is complete. On `glass_of_lemon_soda`, Types: `hasIngredient only {lemon_soda}`. The property assertion `hasIngredient lemon_soda` stays: the assertion says the drink HAS lemon soda, the closure says it has NOTHING ELSE. `{lemon_soda}` is a **nominal**: the class whose only member is `lemon_soda`.

**Result after the fix:** the DL Query `Mocktail` (Instances) returns `glass_of_lemon_soda`. With the closure, every ingredient of the drink is `lemon_soda`, `lemon_soda` is a `CarbonatedMixer`, so a `NonAlcoholicIngredient`: all its ingredients are non-alcoholic, and the drink is a `Mocktail`.

**Led to:** decision **D7** (see `modelling_decisions.md`): the closure axiom is added to every drink, not only to `glass_of_lemon_soda`, because the same problem affects every definition with `only` (Mocktail, VeganDrink).

**Versions:**
1. Before: Git tag `s1-before-mocktails-missing` (file `KnowledgeBase-Drink_V1.ttl` at that tag)
2. After: Git tag `s1-after-closure-axioms` (file `KnowledgeBase-Drink_V2_closure.ttl` at that tag, with the closure axiom)

**For the comparison with the second formalism:** Datalog uses the **Closed World Assumption**: what is not written is false. There, this problem does not exist and no closure axiom is needed.

## S2. "The empty drink is a vegan mocktail"

**What we expected:** with the recipes in a separate file (D12), a cocktail can be added to `cocktails.csv` while its rows in `recipes.csv` are forgotten. Its closure axiom then says that it has no ingredients at all. We expected such an empty drink to be neither a `Mocktail` nor a `VeganDrink`, because nothing is known about it.

**Test setup:** a test drink `new_drink` in `cocktails.csv` with `close = hasIngredient` and no rows in `recipes.csv`. Its closure axiom therefore became `hasIngredient only owl:Nothing`.

**Definitions used:**
1. `Mocktail` Equivalent To `Drink and (hasIngredient only NonAlcoholicIngredient)`
2. `VeganDrink` Equivalent To `Drink and (hasIngredient only (not AnimalProduct))`

**What happened:** the queries `Mocktail` and `VeganDrink` (Instances) both returned `new_drink`.

**Why:** `only` means "every ingredient is ...". A drink with no ingredients has no ingredient that breaks this rule, so the condition is true (in logic it is *vacuously* true, like "all the cookies in an empty jar are chocolate cookies"). `only` never requires an ingredient to exist; only `some` does. Compare with S1: there the list of ingredients was not closed, so `only` could not be proven; here the list is closed, but empty, so `only` is proven for every class at once.

**Fix:** every drink must have at least one ingredient: `Drink SubClassOf hasIngredient some Ingredient` (D11).

**Result after the fix:** with `new_drink` still present, the reasoner reported the ontology as **inconsistent**, so the mistake became visible. After removing `new_drink`, the ontology was consistent again, with 9 mocktails and 23 vegan drinks, the same as before the fix.

**Led to:** decision **D11** (see `modelling_decisions.md`).

**Versions:** the test drink was never committed. The fix is commit `568adda`, which adds the D11 axiom to `KnowledgeBase-Drink.ttl` together with this entry (then idea 3) and D11. The KB before the fix is its parent, commit `78d983e`. Re-checked with HermiT (owlready2 0.51, OpenJDK 21.0.1), with `new_drink` and its closure added in memory to each version:
1. `78d983e` plus `new_drink`: consistent; `new_drink` is a `Mocktail` and a `VeganDrink` (10 mocktails and 24 vegan drinks instead of 9 and 23).
2. `568adda` plus `new_drink`: **inconsistent**.
3. Both versions without `new_drink`: consistent, 9 mocktails and 23 vegan drinks.

**For the comparison with the second formalism:** this is a modelling problem, not only an OWL problem. In Datalog, the rule `mocktail(D) :- drink(D), not alcoholic(D).` is also true for a drink with no ingredients, because no alcoholic ingredient is found. The fix there is to require an ingredient in the rule, for example `mocktail(D) :- drink(D), hasIngredient(D, _), not alcoholic(D).`

**Update:** tested in Nemo. The empty drink problem is real in Datalog too, and requiring an ingredient fixes it. But the short rule above is not the same as the OWL `Mocktail` for an ingredient of unknown alcohol status (S4). The Datalog program uses a double negation instead (D16).

## S3. "The drink that fits Tom is invisible"

**What we expected:** Tom (`tom`: `NonDrinker and NonVegan`, `dislikesFlavour sweet`, `dislikesFlavour citrus`) should get `na_gin_tonic` (competency question 9). It is a mocktail, and its only ingredients are `non_alcoholic_gin` (flavour `herbal`) and `tonic_water` (flavour `bitter`): neither sweet nor citrus.

**Queries used** (as temporary classes on copies of the KB):
1. Drink level: `Mocktail and not (hasFlavour value sweet) and not (hasFlavour value citrus)`. The class `DrinkForTom`, added later, has the same definition.
2. Ingredient level: `Mocktail and (hasIngredient only (not (hasFlavour value sweet or hasFlavour value citrus)))`. D13 writes it as `Mocktail and (hasIngredient only (hasFlavour only (not {sweet, citrus})))`.

**What happened:** both queries returned nothing. We then tested four set-ups on copies of the KB:

| Set-up | Drink level query | Ingredient level query |
| :- | :- | :- |
| A. The KB as it was | empty | empty |
| B. + closure on the flavours of each ingredient (`hasFlavour only {...}`) | empty | empty |
| C. + flavour closures + `AllDifferent` on the six flavours | empty | **`na_gin_tonic`** |
| D. + `AllDifferent` only | empty | empty |

**Why:**
1. A is empty because of the **Open World Assumption**: the flavour lists of the ingredients are open, so the reasoner cannot prove that `tonic_water` is not also sweet.
2. B is still empty because OWL has no **unique name assumption**. The six flavours are individuals of the same class, so for the reasoner `herbal` and `sweet` could be the same object.
3. D is empty because the flavour lists are still open.
4. The drink level query is always empty: the property chain gives a drink flavours, but never says that these are its only flavours.

**Fix:** set-up C, decision **D13**: a closure on the flavours of every ingredient (`gin`: `hasFlavour only {herbal}`; `hasFlavour only owl:Nothing` for the ingredients without a flavour), plus `AllDifferent(sweet, sour, bitter, citrus, fruity, herbal)`. Commit `438a94b` ("Close ingredient flavour and made flavours diverse").

**Result after the fix:** the ingredient level query returns `na_gin_tonic`. The drink level query stays empty, so the fix works only in part. This is still the state of the KB: in `evaluation/owl_results.md` (CQ9), `DrinkForTom` is empty and the ingredient level query returns `na_gin_tonic`. Questions about disliked flavours must therefore be asked about the ingredients (D13, Limit).

**Led to:** decision **D13** (see `modelling_decisions.md`), and its update to D9.

**Versions:**
1. Before: commit `fb4473c` (the parent of `438a94b`).
2. After: commit `438a94b`.

Re-checked with HermiT (owlready2 0.51 with its bundled `HermiT.jar`, OpenJDK 21.0.1, Python 3.13.3, rdflib 7.6.0), both query forms of point 2 as temporary classes, the files themselves not changed:

| Version | Drink level query | Ingredient level query (both forms) |
| :- | :- | :- |
| `fb4473c` | empty | empty |
| `438a94b` | empty | `na_gin_tonic` |

Both versions are consistent, with no unsatisfiable class and 9 mocktails.

**For the comparison with the second formalism:** Datalog finds `na_gin_tonic` for Tom directly, with the one to one translation of the drink level query and no closure at all (S5).

## S4. "Not alcoholic is not the same as mocktail"

**What we expected:** S2 (first written as idea 3) proposed this Datalog rule for mocktails: `mocktail(D) :- drink(D), hasIngredient(D, _), not alcoholic(D).` We expected it to have the same meaning as the OWL definition.

**Definition used:** OWL: `Mocktail` Equivalent To `Drink and (hasIngredient only NonAlcoholicIngredient)`. Datalog (Nemo): the short rule above, with `~alcoholicDrink(D)` for "not alcoholic".

**What happened:** on the real data, the short rule gives the same 9 mocktails as OWL. Then we tested an ingredient of unknown alcohol status, on a scratch copy of the CSV files: `mystery_syrup` with only the type `PlantBased`, in a test drink `test_syrup_drink` with `lemon_juice`.

| | `test_syrup_drink` is a mocktail? |
| :- | :- |
| Short rule (Nemo) | yes |
| Double negation (Nemo, D16) | no |
| OWL (HermiT, same test individuals with a closure axiom) | no (only `Drink` and `VeganDrink`) |

**Why:** "not alcoholic" means "no ingredient is known to be alcoholic". The OWL definition means "every ingredient is proven non-alcoholic". The two are the same only when every ingredient is known to be one or the other. At the time of this test the OWL KB did not say this (there was no covering axiom), and `mystery_syrup` is neither. D21 later added the covering axiom. It says that `mystery_syrup` must be one of the two, but not which one, so HermiT still cannot prove that it is non-alcoholic. The short rule turns "unknown" into "non-alcoholic"; HermiT, under the Open World Assumption, does not.

**Fix:** decision **D16**: "there is no ingredient that is not known to be non-alcoholic" (a double negation), with `hasIngredient` in the body, plus a warning that lists ingredients of unknown alcohol status.

**Result after the fix:** `test_syrup_drink` is not a mocktail, as in HermiT. On the real data there are 9 mocktails and the warning is empty.

**What S2 got right (expected, and confirmed):** the empty drink. With only `~alcoholicDrink` in the body (no `hasIngredient`) and no recipe rows for `glass_of_lemon_soda`, Nemo still listed `glass_of_lemon_soda` as a mocktail. With `hasIngredient` in the body it is not, and the D11 check reports it (D18).

**Same weak point in `VeganDrink`, now fixed:** our first `VeganDrink` rule ("no ingredient is known to be an animal product") had the same weak point. Test: `mystery_liqueur` with only the type `Liqueur`, in `test_liqueur_drink`. Nemo: vegan. HermiT: not a `VeganDrink`. The rule now mirrors `Mocktail`: "there is no ingredient that is not known to be `PlantBased`" (D16, Update). With it, Nemo says not vegan, as HermiT. The warning "neither plant-based nor animal product" still reports `mystery_liqueur`. On the real data nothing changed: 23 vegan drinks.

**Led to:** decision **D16** (see `modelling_decisions.md`).

**Versions:** the short rule was only tested on scratch copies and never committed. The program with the double negation is in `datalog/drinks.rls`.

**For the comparison with OWL:** a rule with negation as failure does not keep the meaning of an OWL definition by itself. The translation must keep "unknown" apart from "false".

## S5. "Tom's drink appears in Datalog"

**What we expected:** in OWL the drink level class `DrinkForTom` stays empty even with all closures, and D13 (Limit) concluded that questions about disliked flavours must be asked about the ingredients. D13 option C already said that dislikes could be answered in Datalog, so an answer for Tom in some form was expected. What we did not expect: that the one to one translation of the drink level class, which fails in OWL, works in Datalog.

**Definition used:** OWL: `DrinkForTom` Equivalent To `Mocktail and not (hasFlavour value citrus) and not (hasFlavour value sweet)`. Datalog: `drinkForTom(?D) :- mocktail(?D), ~hasFlavour(?D, "citrus"), ~hasFlavour(?D, "sweet").`

**What happened:** Nemo answers `na_gin_tonic`; HermiT answers nothing. `datalog/compare_owl.py` reports 29 equal and 4 different answer sets, and all 4 differences have this cause: `DrinkForTom`, the two CQ9 lists of customers without a drink (OWL: `tom` and `eva`; Datalog: only `eva`), and CQ10 (b) `Mocktail and (hasFlavour only (inverse hasFlavour value gin_tonic))` (OWL: empty; Datalog: `na_gin_tonic`).

**Why:** the closed world also covers **derived** facts. The property chain rule derives `hasFlavour(na_gin_tonic, herbal)` and `hasFlavour(na_gin_tonic, bitter)`, and no rule can derive any other flavour for it. So `~hasFlavour(na_gin_tonic, "sweet")` is true, and the unique name assumption makes `bitter` and `sweet` different. In OWL the chain adds flavours but never says that these are the only ones, so a model where `na_gin_tonic` is also sweet is possible.

**Fix:** none: this is a real difference between the two formalisms, not a mistake. We keep the literal translation, so the comparison shows the difference. The OWL ingredient level query (D13) also gives `na_gin_tonic`, equal to Datalog.

**Versions:** Datalog: `datalog/drinks.rls`. OWL: `KnowledgeBase-Drink.ttl` (answers in `evaluation/owl_results.md`).

**For the comparison with OWL:** in OWL a closure covers only what we wrote by hand (D13: the ingredients, not the drinks). In Datalog every derived fact is complete as well. This is why one negated condition is enough for Tom in Datalog, and it is also the price of Datalog (S6).

## S6. "A missing row is silently trusted" (expected, and confirmed)

**What we expected:** if an ingredient is missing from the data, Datalog treats it as absent and may recommend a wrong drink, while OWL would answer "unknown". So this was predicted, not a real surprise. We record it because the engine confirmed it on our data, and because the OWL half of the expectation needs a correction.

**What happened:** tests on scratch copies of the CSV files (the real files were not changed):

| Change | Result in Nemo |
| :- | :- |
| Row `gin_tonic,gin` removed | `gin_tonic` becomes a **mocktail** (10 mocktails, 18 alcoholic drinks). No error, no warning |
| Row `white_russian,cream` removed | `white_russian` becomes **vegan** (24 vegan drinks). No error, no warning |
| Flavours of `lemon_soda` (`sweet;citrus`) removed | `glass_of_lemon_soda` fits Tom and Eva (`cq9_no_fit` becomes empty) and is in `cq10_only_its_flavours`. No error, no warning |
| All rows of `glass_of_lemon_soda` removed | `error`: "drink without ingredients (D11)"; 8 mocktails, 22 vegan drinks |

**Why:** under the Closed World Assumption a forgotten fact is read as false. With negation, a false fact can make an answer appear: without the gin row, `gin_tonic` has no ingredient that is not non-alcoholic. Only a drink with no rows at all is caught, by the D11 check (D18).

**The correction:** "OWL would answer unknown" holds only for an OWL KB without closures. `buildkb.py` writes each closure from the rows in the CSV files (D12), so a closure built from the incomplete file would say `hasIngredient only {tonic_water}`, and OWL would make the same mistake (argued from the axioms, not run in HermiT). Without a closure, OWL would not classify `gin_tonic` as a mocktail at all (S1).

**Fix:** none in the program. The warning of D16 covers ingredients of unknown type, not missing rows. A Datalog answer is only as good as the completeness of the data.

**Versions:** the recipe tests and the flavour test on `datalog/drinks.rls`.

**For the comparison with OWL:** an OWL answer is true in every model; a Datalog answer is true for the data as written. The expectation is confirmed for Datalog. For OWL it holds only where no closure was generated from the same incomplete data.

## Ideas to test (not yet observed)

These are problems we expect, but the reasoner has not shown them yet. An idea becomes a real discovery (S2, S3, ...) only if we build the model the simple way first and the problem really appears.

### 1. "Likes gin, gets lemon juice?"

**The idea:** when a customer likes an ingredient, the property chain `likesIngredient o hasFlavour` lets the reasoner conclude that the customer likes ALL the flavours of that ingredient. Gin has juniper, citrus and herbal flavours, so a customer who likes gin would also "like" citrus, and the reasoner might suggest drinks that share only this secondary flavour (for example something with lemon juice).

**How to test it:** after building flavours and preferences, give a customer `likesIngredient gin` and check which drinks the reasoner suggests.

**Possible fix: `hasSignatureFlavour`**. A second property, next to `hasFlavour`, that links an ingredient only to its MOST TYPICAL flavour, the one that makes it recognisable:
1. `gin hasFlavour juniper`, `gin hasFlavour citrus`, `gin hasFlavour herbal` (all its flavours)
2. `gin hasSignatureFlavour juniper` (only the typical one)

Preferences then follow the signature flavour: liking gin means liking juniper, not citrus. A zero gin (also juniper) still matches, a lemon juice no longer does. We could make `hasSignatureFlavour` a sub property of `hasFlavour`, so every signature flavour is automatically also a normal flavour. The fix works only if the preference chain changes too: it must become `likesIngredient o hasSignatureFlavour`. If the chain still uses `hasFlavour`, the customer still "likes" citrus and nothing is fixed.

### 2. "Does adding soda water make a cocktail plain?"

**Status:** a worked logical example and a proposed reasoner test, not an observed reasoner result. The flavour propagation chain is now in the KB (D10), but this test has not been run, so there are no before/after ontology tags for it.

**The assumption to test:** the candidate label `plain` for soda water, cream and egg white describes a neutral ingredient. With unrestricted flavour propagation, that label would also transfer to any cocktail containing one of them.

**Test setup:** create a test drink with `campari`, `lemon_juice` and `soda_water`. Campari supplies `bitter` and `herbal`; lemon juice supplies `sour` and `citrus`. Temporarily give soda water `hasFlavour plain` in a separate test ontology, then add the chain `hasIngredient o hasFlavour ⊑ hasFlavour`. Compare the inferred flavours with and without soda water.

**Expected result:** without soda water, the drink inherits `bitter`, `herbal`, `sour` and `citrus`. Adding soda water with the candidate label makes the reasoner infer `hasFlavour plain` as well, while retaining all the other labels. The chain transfers every recorded label; it does not assess the overall taste or dilution.

**Why this matters:** "contains a neutral ingredient" does not mean "the whole drink tastes plain". In this example, interpreting the inherited label as the overall taste would be misleading.

**Decision:** we decided to **exclude `plain`** because it does not make sense as a flavour of a drink under this model. The current CSVs already reflect this choice: `plain` is absent from `flavours.csv`, and soda water, cream and egg white have no recorded flavour labels in `ingredients.csv`. With the chain in the KB, they contribute no flavour labels, while the drink still inherits the flavours of its other ingredients. Empty cells do not assert that these ingredients have no possible flavours under the Open World Assumption. In the KB, D13 later closed them with `hasFlavour only owl:Nothing`, so there they have no flavour.

**Follow-up check (not yet run):** run the test in a separate ontology with the temporary `plain` assignment, then repeat without that assignment and check that `hasFlavour plain` is no longer inferred. The choice and its limits are documented in D9 and D10 of `modelling_decisions.md`.

### 3. "The empty drink is a vegan mocktail"

Tested: now discovery **S2** above.
