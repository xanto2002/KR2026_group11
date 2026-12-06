# Modelling decisions

A modelling decision is a choice where the logic allows more than one valid model. For each one we write the options, what we chose, why, and an example. These go into the report as **modelling assumptions**.

## D1. The four top classes are disjoint

**Question:** can something be, for example, both a Drink and a Person?

**Choice:** no. `Drink`, `Ingredient`, `Flavour` and `Person` are pairwise **disjoint**.

**In DL:** `Drink ⊓ Person ⊑ ⊥` (and the same for the other 5 pairs)

**Why:**
1. Because of the **Open World Assumption**, the reasoner treats anything we have not forbidden as possible. Without this axiom, something could be a drink and a person at the same time.
2. With it, the reasoner catches our mistakes: if an individual ends up in two of these classes, the ontology becomes **inconsistent**.

**Example:** an individual `test` with types `Drink` and `Ingredient` makes the ontology inconsistent.

## D2. A simple drink is a drink with one ingredient

**Question:** lemon soda can be drunk on its own (a drink) and used in a gin lemon (an ingredient). How do we model it?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | Two individuals: the ingredient and the drink | One more individual for each simple drink |
| B | One individual that is both Drink and Ingredient | We must drop the disjointness of Drink and Ingredient; the drink has no ingredients, so it behaves differently in the questions about ingredients |

**Choice:** Option A.

**Example:**
1. `lemon_soda`: type `Ingredient` (the liquid in the bottle)
2. `glass_of_lemon_soda`: type `Drink`, with `hasIngredient lemon_soda`

**Why:**
1. We keep the disjointness of Drink and Ingredient (D1).
2. Every drink works the same way: a drink always has ingredients.
3. The property chain `hasIngredient o hasFlavour ⊑ hasFlavour` (D10, in the KB) gives `glass_of_lemon_soda` the flavours of `lemon_soda` (`sweet` and `citrus`) automatically.
4. Being an ingredient is a **role**: something a thing does in relation to a drink, not what the thing is.

## D3. Drink categories are inferred from the ingredients

**Question:** do we write by hand that a drink (for example Long Island) is alcoholic, or do we let the reasoner find it?

**Choice:** we write by hand only facts about **ingredients** (gin is an `AlcoholicIngredient`, tonic water is a `NonAlcoholicIngredient`). Drink categories such as `AlcoholicDrink` or `Mocktail` are never asserted: the reasoner **infers** them.

**In OWL:**
1. Ingredient types are **primitive classes**: we assert their members, with `SubClass Of` (necessary conditions only).
2. Drink types are **defined classes**: the reasoner classifies the drinks, with `Equivalent To` (necessary and sufficient conditions). Example: `AlcoholicDrink` Equivalent To `Drink and (hasIngredient some AlcoholicIngredient)`.

**Example:** `long_island_iced_tea` has `hasIngredient vodka`, `hasIngredient gin`, `hasIngredient rum`, `hasIngredient tequila`, `hasIngredient triple_sec`, `hasIngredient lemon_juice` and `hasIngredient cola` (`script/recipes.csv`). `vodka` is a `Vodka`, so a `Spirit`, so an `AlcoholicIngredient`, and the reasoner concludes that `long_island_iced_tea` is an `AlcoholicDrink`.

**Why:**
1. One source of truth: "alcoholic or not" is stored only on the ingredient, so drink and ingredient can never disagree.
2. New drinks are classified automatically.
3. The reasoner can make discoveries we did not expect, for example a "virgin" drink that turns out to be alcoholic because of one ingredient.

## D4. "Alcoholic" is a yes/no property

**Question:** does the amount of alcohol matter?

**Choice:** no. An ingredient is either alcoholic or not, and one alcoholic ingredient is enough to make a drink alcoholic. We ignore quantities and alcohol percentages.

**Example:** a drink with a few drops of angostura bitters is an `AlcoholicDrink`, exactly like a Long Island.

**Why:** it keeps the model simple, and quantities are hard to reason about in OWL. This is a simplification of the real world, and we state it as a limit of the model.

## D5. One generic individual per ingredient type, no brands

**Question:** do we model brands (Bombay, Tanqueray, ...)? And if not, do we still need a class like `Gin`?

**Choice:**
1. No brands: none of our competency questions needs them. The competency questions decide what goes into the KB.
2. Each ingredient type stays a **class** (`Gin`, `Vodka`, ...) and gets **one generic individual** used in the recipes (`gin` of type `Gin`, `vodka` of type `Vodka`).

**Example:**
1. `gin`: type `Gin`
2. `vodka`: type `Vodka`
3. `Gin` and `Vodka` are disjoint (sibling classes under `Spirit`)

**Why we keep the classes:** disjoint classes make the individuals different. OWL has no **unique name assumption**: without more information, `gin` and `vodka` could be two names for the same object. But `gin` is a `Gin`, `vodka` is a `Vodka`, and the two classes are disjoint, so the reasoner knows they are two different objects. This way `StrongDrink` (`Drink and (hasIngredient min 2 Spirit)`, CQ4) works for `long_island_iced_tea` (vodka, gin, rum, tequila) without an extra Different Individuals axiom for the spirits.

## D6. Whole ingredient classes are plant-based

**Question:** to answer "Which drinks are vegan?", the reasoner must know which ingredients are not animal products. Do we mark each ingredient one by one, or whole classes?

**Choice:**
1. When ALL members of a class are plant-based, we say it once for the class: `Spirit`, `FortifiedWine`, `Bitters`, `CarbonatedMixer`, `Juice`, `Herb` and `NonAlcoholicSpirit` are subclasses of `PlantBased`.
2. `Liqueur` and `Sweetener` are not, because they have members of both kinds (Baileys contains cream; honey is an animal product). Their individuals get `PlantBased` or `AnimalProduct` one by one.

**In DL:** `Spirit ⊑ PlantBased`, and `PlantBased ⊓ AnimalProduct ⊑ ⊥`

**Example:** `gin` is a `Gin`, and `Gin ⊑ Spirit ⊑ PlantBased`, so the reasoner concludes that `gin` is plant-based and therefore NOT an `AnimalProduct`. We never write this on `gin` itself.

**Why:**
1. An axiom on a class is inherited by all its members: we write it once, and it holds for every ingredient we add later.
2. Under the **Open World Assumption**, "not an animal product" must be derivable. The positive fact (PlantBased) plus the disjointness gives the negative one.

**Simplification (limit of the model):** in reality, some wines and spirits are clarified with animal products (for example gelatine or egg white). We ignore this and treat these classes as fully plant-based.

## D7. Every drink gets a closure axiom

**Origin:** decided after discovery **S1** ("Where are the mocktails?", see `discoveries.md`). In V1, `glass_of_lemon_soda` was not classified as a `Mocktail` because of the **Open World Assumption**. We fixed it with a closure axiom, and then realised that the same problem would happen again with every definition that uses `only`.

**Question:** do we add a closure axiom only where we saw the problem, or to every drink?

**Choice:** every drink gets a **closure axiom** that lists ALL its ingredients, next to its property assertions.

**In OWL:** for each drink, the property assertions say what it HAS, and one extra type says it has NOTHING ELSE:
1. Property assertions: `hasIngredient gin`, `hasIngredient tonic_water`
2. Type (closure): `hasIngredient only {gin, tonic_water}`

**Example:**
1. `gin_tonic`: `hasIngredient only {gin, tonic_water}`
2. `gin_lemon`: `hasIngredient only {gin, lemon_soda}`
3. `glass_of_lemon_soda`: `hasIngredient only {lemon_soda}`

**Why:**
1. Every definition with `only` needs to know that the list of ingredients is complete: `Mocktail` (all ingredients non-alcoholic) and `VeganDrink` (no animal ingredient) both depend on it.
2. Definitions with `some` (such as `AlcoholicDrink`) do not need it, but the closure does not break them: it only adds information, so the drinks that were alcoholic stay alcoholic.
3. Applying the rule to all drinks keeps the KB uniform: every drink is described in the same way.

**Cost:** each ingredient is written twice (assertion and closure). With 20 to 30 drinks this is repetitive, so it is a good candidate for Cellfie or a script.

## D8. `hasIngredient` has a domain, `hasFlavour` does not

**Question:** do we give a domain and a range to our properties?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | No domain and no range | The reasoner cannot catch a property used on the wrong kind of thing |
| B | Domain and range on every property | A domain that is too narrow gives wrong types to individuals |
| C | Decide for each property | We must think about every property |

**Choice:** Option C.
1. `hasIngredient`: domain `Drink`, range `Ingredient`.
2. `hasFlavour`: range `Flavour`, no domain.

**In DL:** `∃hasIngredient.⊤ ⊑ Drink` and `⊤ ⊑ ∀hasIngredient.Ingredient`

**Example:** if someone writes `gin hasIngredient juniper` by mistake, the reasoner concludes that `gin` is a `Drink`. But `gin` is also an `Ingredient`, and the two classes are disjoint (D1), so the ontology becomes inconsistent and we see the mistake.

**Why:**
1. A domain is not a check: it is an inference rule. It does not forbid anything, it adds a type to whatever uses the property.
2. For `hasIngredient` this is what we want: only drinks have ingredients (D2), and together with D1 a wrong use becomes a visible inconsistency.
3. For `hasFlavour` a domain of `Drink` would be wrong: ingredients have flavours too (`gin hasFlavour juniper`), so every ingredient with a flavour would become a `Drink` and break the KB.

## D9. Flavours are qualitative, overlapping labels

**Question:** are flavours exclusive categories, and what does a flavour label describe?

**Choice:** `sweet`, `sour`, `bitter`, `citrus`, `fruity` and `herbal` are **individuals of `Flavour`**, as recorded in `flavours.csv`. An ingredient can have several `hasFlavour` assertions. These labels can occur together: `hasFlavour` is not functional, and having one flavour does not exclude another.

**Example:** `lemon_juice` has both `sour` and `citrus`. If tonic water is assigned both `bitter` and `sweet`, both labels apply together. In the current `ingredients.csv`, `tonic_water` is assigned only `bitter`; the two-label tonic-water example is illustrative.

**Simplification (limit of the model):** flavour descriptions are manually assigned qualitative labels. We do not represent intensity, quantities, dominant flavours, or changes caused by mixing ingredients. The labels describe our simplified model rather than a complete sensory profile.

**Why we exclude `plain`:** the candidate label meant "contains a neutral ingredient" when propagated to a drink, but could easily be read as "the whole drink tastes plain". Those are different claims. A cocktail containing cream, egg white or soda water can still have strong flavours. We decided to exclude `plain` because it does not make sense as a drink flavour under unrestricted propagation (D10), and we do not need a separate neutral-ingredient label for our questions.

**Current data:** `plain` is absent from `flavours.csv`, and cream, egg white and soda water have empty `hasFlavour` cells in `ingredients.csv`. An empty cell means **no flavour label is recorded**; under the Open World Assumption, it does not prove that the ingredient has no flavours.

**Related experiment:** "Does adding soda water make a cocktail plain?" in `discoveries.md` records the proposed test and the reason for this decision.

## D10. Drinks inherit every recorded flavour of their ingredients

**Question:** which ingredient flavours should a drink inherit, and how do we classify drinks by flavour?

**Choice:** every recorded flavour of every ingredient transfers to the drink, using the property chain introduced in D2:

```text
hasIngredient o hasFlavour ⊑ hasFlavour
```

If a drink has an ingredient and that ingredient has a flavour, the drink has that flavour. This is a property-chain inference supported by [OWL 2 object subproperty axioms](https://www.w3.org/TR/owl2-syntax/#Object_Subproperties).

**Example:** a drink containing `lemon_juice` inherits both `sour` and `citrus`. A drink containing `tonic_water` inherits `bitter` from the current CSV. If `sweet` is also recorded for tonic water, the same chain makes the drink inherit both `bitter` and `sweet`.

**Flavour classes (Manchester syntax):**

```text
SweetDrink EquivalentTo Drink and (hasFlavour value sweet)

BitterDrink EquivalentTo Drink and (hasFlavour value bitter)

HerbalDrink EquivalentTo Drink and (hasFlavour value herbal)
```

Here, `value sweet` refers to the **flavour individual** `sweet` in `flavours.csv`. It means that the drink has a `hasFlavour` link to that individual; it does not refer to a class named `sweet`. See [OWL 2 individual value restrictions](https://www.w3.org/TR/owl2-syntax/#Individual_Value_Restriction).

**Overlapping classes:** these drink classes are not disjoint. The same drink can be a `SweetDrink`, a `BitterDrink` and a `HerbalDrink` if its ingredients supply all three labels.

**Simplification (limit of the model):** even a small contribution from one ingredient is sufficient. The reasoner does not calculate the dominant taste, dilution, or whether one flavour masks another. Excluding `plain` (D9) avoids treating the presence of a neutral ingredient as a flavour of the whole drink.

**Status:** the property chain is in `KnowledgeBase-Drink.ttl` (on `hasFlavour`). The flavour classes `SweetDrink`, `BitterDrink` and `HerbalDrink` above are **not** in the KB, and no competency question needs them as named classes. CQ5 is answered with a query instead: `Drink and (hasFlavour value bitter) and (hasFlavour value citrus)` (8 drinks, `evaluation/owl_results.md`). The ingredient flavours in the KB came from `ingredients.csv` (D12).

## D11. Every drink has at least one ingredient

**Origin:** discovery **S2** in `discoveries.md` ("The empty drink is a vegan mocktail", first written as idea 3). A drink whose recipe rows are forgotten gets the closure `hasIngredient only owl:Nothing`, and was then classified as both a `Mocktail` and a `VeganDrink`.

**Question:** how do we stop a drink without ingredients from passing every definition with `only`?

**Choice:** One rule on the class `Drink`: every drink has at least one ingredient. It changes no answer for our data, because every real drink has ingredients.

**In DL:** `Drink ⊑ ∃hasIngredient.Ingredient`

**In OWL:** `Drink` SubClass Of `hasIngredient some Ingredient`

**Example:** a drink with no recipe rows has the closure `hasIngredient only owl:Nothing` ("no ingredients"). Together with this rule ("at least one ingredient") this is a contradiction, so the ontology becomes inconsistent and the mistake is visible.

**Why:**
1. `only` is true when there is nothing to check, so a closure without ingredients satisfies every `only` definition (`Mocktail`, `VeganDrink`). `some` requires at least one ingredient to exist.
2. Like D1 and D8, the rule turns a silent mistake into a visible inconsistency.
3. It is written once, on the class, and holds for every drink we add later.
4. It changes nothing for the current drinks: they all have ingredients, and the reasoner gives the same results as before (9 mocktails, 23 vegan drinks).


## D12. The initial data is loaded from CSV files, with recipes in a separate table

**Question:** entering 28 drinks, their ingredients and a closure axiom for each drink by hand in Protégé is slow and easy to get wrong. How do we enter the initial data, and where do we write which ingredients each cocktail has?

**Choice:**
1. The initial data is listed in CSV files in `script/` and loaded into the ontology once, with the script `buildkb.py`.
2. The recipes are in their own file: `cocktails.csv` has one row per cocktail, `recipes.csv` one row per cocktail and ingredient.
3. After this initial import, the ontology is edited directly in Protégé. The CSV files describe the starting data, not the current ontology.

**Example:**
1. `cocktails.csv`: `negroni,Drink,hasIngredient`
2. `recipes.csv`: `negroni,gin`, `negroni,campari`, `negroni,sweet_vermouth`

From these rows, `buildkb.py` writes the three property assertions `hasIngredient gin`, `hasIngredient campari`, `hasIngredient sweet_vermouth`, and the closure `hasIngredient only {gin, campari, sweet_vermouth}` (D7).

**Why:**
1. Each fact is stored once: one row says that one cocktail contains one ingredient, so there are no long cells to split.
2. The assertions and the closure axiom come from the same rows, so at import time they could not disagree, and no closure could be forgotten (S1, D7).
3. It answers the cost of D7: the repetitive part was done by the script, not by hand.

**Limits:**
1. The CSV files are not updated after the import: later changes, such as the flavour closures (D13), the customer classes and the serving rules (D14), exist only in the ontology.
2. The script starts from the hand-made ontology and adds the CSV content to it. It never removes anything, so it is not a way to rebuild the current ontology from the CSV files.

## D13. Ingredients have closed flavour lists, and flavours are all different

**Origin:** competency question 9 and the customer Tom, who does not drink alcohol and dislikes sweet and citrus flavours. `na_gin_tonic` fits him, but the reasoner could not prove it, for two reasons:
1. Under the **Open World Assumption**, a flavour that is not written is unknown, not absent: `tonic_water` could have an unknown sweet flavour.
2. OWL has no **unique name assumption**: `herbal` and `sweet` could be two names for the same flavour.

**Question:** how can the reasoner prove that a drink has no ingredient with a flavour the customer dislikes?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | Close the flavours of every drink | We would list by hand the flavours that the property chain already infers (D10), and add that the drink has no other flavours. The chain does not give this second part. |
| B | Close the flavours of every ingredient, and make the flavours different | It works only when the question is asked about the ingredients |
| C | Leave the flavours open and answer dislikes in Datalog | No answer in OWL |

**Choice:** Option B.
1. Every ingredient gets a closure on its flavours, next to its flavour assertions: `gin`: `hasFlavour only {herbal}`. Ingredients without a flavour (`cream`, `egg_white`, `soda_water`) get `hasFlavour only owl:Nothing`.
2. The six flavours are pairwise different: `AllDifferent(sweet, sour, bitter, citrus, fruity, herbal)`.

**In DL:** `gin : ∀hasFlavour.{herbal}`, plus `sweet ≠ sour`, `sweet ≠ bitter`, ... for every pair of flavours.

**Example:** Tom's question, asked about the ingredients:

```text
Mocktail and (hasIngredient only (hasFlavour only (not {sweet, citrus})))
```

returns `na_gin_tonic`:
1. its only ingredients are `non_alcoholic_gin` and `tonic_water` (closure on the drink, D7);
2. they have only `herbal` and only `bitter` (closures on the ingredients);
3. `herbal` and `bitter` are different from `sweet` and `citrus` (`AllDifferent`).

**Why:**
1. Flavours stay written once, on the ingredients (D10). We close the facts we write by hand (recipes and ingredient flavours), not the facts the reasoner infers. A closure on a drink would repeat the inferred flavours and add a new claim, that there are no others.
2. The closures alone are not enough: without `AllDifferent`, `herbal` could be another name for `sweet`.
3. For the spirits we used disjoint classes to make the individuals different (D5). For the flavours we use `AllDifferent`, because all flavours are individuals of the same class `Flavour`, and one class per flavour only for this purpose would be too much.

**Limit:** the same question asked about the drink's own flavours still returns nothing:

```text
Mocktail and not (hasFlavour value sweet) and not (hasFlavour value citrus)
```

The property chain adds flavours to a drink but never says that these are its only flavours. With our axioms, questions about disliked flavours must therefore be asked about the ingredients (the tests below show two ways around this, both rejected).

**Update to D9:** an ingredient with `hasFlavour only owl:Nothing` now has no flavour. It is no longer unknown.

**Option A tested:** we added option A to an in-memory copy of the KB, not to the file. Results: T1, T2 and T3 in `evaluation/extra_owl_results.md` (script `evaluation/extra_owl_tests.py`).
1. T1: only `na_gin_tonic : hasFlavour only {herbal, bitter}`. The copy stays consistent, with no unsatisfiable named class of the KB. HermiT now classifies `na_gin_tonic` as `DrinkForTom`, and CQ10 (b) `Mocktail and (hasFlavour only (inverse hasFlavour value gin_tonic))` returns `na_gin_tonic`. No other answer changes.
2. T3: every drink gets `hasFlavour only {...}` with the flavours the property chain infers for it. The same two answers change, and nothing else.
3. T2: the T1 axiom without `AllDifferent`. `DrinkForTom` is empty again, so option A also needs the flavours to be different.
4. T6: no flavour closure on any drink (the recipe closures stay), but one general axiom per flavour f: `Drink and (hasIngredient only (not (hasFlavour value f)))` SubClass Of `not (hasFlavour value f)`. In DL: `Drink ⊓ ∀hasIngredient.¬∃hasFlavour.{f} ⊑ ¬∃hasFlavour.{f}`. It states the converse of the property chain, one flavour at a time. It works: HermiT classifies `na_gin_tonic` as `DrinkForTom`, and no other answer changes (CQ10 (b) stays empty, because the axioms do not say that every flavour is one of the six). But HermiT needs about 20 s for the KB with these 6 axioms (median of 3 runs: 20.21 s), against 0.91 s for the KB alone in the same run (both in the T6 section of `evaluation/extra_owl_results.md`).

We reject both. Option A must list the flavours that the property chain already infers (D10) and also state that the drink has no other flavours. So every drink needs its own closure, and the closure must change whenever its recipe or an ingredient flavour changes. T3 generates these closures in memory for the test, but we did not add a step that writes them into the KB. The general axioms of T6 need no update when a recipe changes (only a new flavour needs a new axiom), but in our test they made reasoning about 20 times slower (item 4: 20.21 s against 0.91 s).

## D14. Serving rules are written on customer types

**Question:** each customer has a profile (`sara` is a `NonDrinker` and a `Vegan`), but the drink class of each customer is written by hand from that profile (`DrinkForSara` Equivalent To `Mocktail and VeganDrink`). If Sara became a `Drinker`, `DrinkForSara` would not change. Can we state the rules once, for every customer?

**The problem:** "suitable for" is a relation between a drink and a person. An OWL class cannot take the customer as a parameter, which is why we have one class per customer.

**Choice:** a property `isServed` (domain `Person`, range `Drink`) and one rule for each customer type:
1. `NonDrinker` SubClass Of `isServed only Mocktail`
2. `Vegan` SubClass Of `isServed only VeganDrink`

**In DL:** `NonDrinker ⊑ ∀isServed.Mocktail` and `Vegan ⊑ ∀isServed.VeganDrink`

**Example:**
1. Adding `sara isServed negroni` makes the ontology **inconsistent**: Sara is a `NonDrinker`, so the negroni would have to be a `Mocktail`, but it contains gin, which is an `AlcoholicIngredient`.
2. Adding `sara isServed lemonade` keeps the ontology consistent.

**Why:**
1. The rules are written on the customer types, so they hold for every customer, also the ones we add later.
2. They answer competency question 6 with positive evidence: serving a wrong drink is a contradiction, not only a drink missing from a list.

**Limits:**
1. The rules check a serving, they do not produce a list. The lists of suitable drinks still come from the classes for each customer (`DrinkForSara`, ...).
2. If a drink had no closure axiom, the rule would infer instead of checking: `sara isServed X` would make `X` a `Mocktail` and a `VeganDrink`. With D7 every drink is closed, so this does not happen for our drinks.
3. Dislikes are not covered: the classes `DislikesSweet`, `DislikesCitrus`, ... group the customers by disliked flavour, but no rule connects them to `isServed`.

## D15. The Datalog facts are read directly from the same CSV files

**Question:** the Datalog version (`datalog/drinks.rls`) needs the same facts as the OWL KB. Where do they come from, and does Datalog need the closure axioms of D7?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | Import the five CSV files of `script/` directly in Nemo (`@import`) | List cells such as "sour;citrus" must be split inside Nemo |
| B | A Python script that writes a fact file from the CSV files | One more generated file to keep in sync |
| C | Read the facts from `KnowledgeBase-Drink.ttl` | The facts must be separated from the OWL axioms (closures, restrictions) in the same file |

**Choice:** Option A. The column `close` of `cocktails.csv` is read but not used.

**In Datalog:**

```text
@import recipesCsv :- csv{resource="script/recipes.csv", format=(string, string), ignore_headers=true}.
recipeRow(?Drink, ?Ingredient) :- recipesCsv(?Drink, ?Ingredient).
hasIngredient(?Drink, ?Ingr)   :- recipeRow(?Drink, ?Ingr).
```

The list cells are split by four short recursive rules (`toSplit` and `item`, Part 1 of the program).

**Example:** `gin_tonic`. In OWL (D7, D12) it has two property assertions plus the closure `hasIngredient only {gin, tonic_water}`. In Datalog it has only the two rows `gin_tonic,gin` and `gin_tonic,tonic_water` of `recipes.csv`. Without any closure, `glass_of_lemon_soda` is a mocktail in Datalog: the answer that was missing in OWL in S1. The imported facts were checked against an independent Python reading of the CSV files (86 class assertions, 83 recipe rows, 41 ingredient flavours): all equal.

**Why:**
1. The same data in both formalisms: the facts of the OWL KB were imported once from these files (D12), and Datalog reads them at every run. The recipes, the ingredient flavours and the customer preferences in the CSV files and in the `.ttl` were checked to be equal. So a difference in the answers comes from the logic, not from the data. Because the OWL KB no longer reads the CSV files (D12, Limits), a later change in one of them must be copied by hand to the other.
2. No generated file: a change in a CSV file reaches Datalog at the next run.
3. Under the **Closed World Assumption** the recipe rows already are the complete list of ingredients. The closure axiom that D7 needs in OWL has no job in Datalog.

**Limits:**
1. What exists only in the `.ttl` (class hierarchy, disjointness, the defined classes, see D12, Limit 1) is written by hand as rules, one rule per OWL axiom, with the axiom in a comment. These rules must be kept equal to the `.ttl` by hand.
2. The closed world is also a risk: a forgotten row is read as false, with no warning (S6).

## D16. "only" becomes a double negation plus an existence condition

**Question:** `Mocktail ≡ Drink ⊓ ∀hasIngredient.NonAlcoholicIngredient` uses `only` (∀). Datalog has no "for all". How do we write it?

**Options:**

| Option | Rule | Problem |
| :- | :- | :- |
| A | "Not alcoholic": `mocktail(D) :- drink(D), hasIngredient(D, _), not alcoholic(D).` (S2 in `discoveries.md`) | An ingredient of unknown alcohol status counts as non-alcoholic |
| B | "There is no ingredient that is not known to be non-alcoholic", and the drink has at least one ingredient | One helper predicate per definition |

**Choice:** Option B, for `Mocktail`, `VeganDrink` and CQ10 (b). `VeganDrink` becomes "there is no ingredient that is not known to be `PlantBased`", with the same existence condition (see the update below). A warning lists the ingredients of unknown alcohol status or origin.

**In Datalog:**

```text
hasIngredientNotNonAlcoholic(?D) :- hasIngredient(?D, ?I), ~isa(?I, "NonAlcoholicIngredient").
mocktail(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotNonAlcoholic(?D).

hasIngredientNotPlantBased(?D) :- hasIngredient(?D, ?I), ~isa(?I, "PlantBased").
veganDrink(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotPlantBased(?D).

alcoholStatusKnown(?I) :- isa(?I, "AlcoholicIngredient").
alcoholStatusKnown(?I) :- isa(?I, "NonAlcoholicIngredient").
warning(?I, "neither alcoholic nor non-alcoholic") :- isa(?I, "Ingredient"), ~alcoholStatusKnown(?I).
```

**Example:** test on a scratch copy of the CSV files: an ingredient `mystery_syrup` with only the type `PlantBased`, in a test drink `test_syrup_drink` with `lemon_juice`.

| | `test_syrup_drink` is a mocktail? |
| :- | :- |
| Option A | yes |
| Option B | no |
| OWL (HermiT, test drink with a closure axiom) | no |

On the real data both options give the same 9 mocktails, and `warning` is empty.

**Why:**
1. Option B keeps the OWL meaning: a drink is a `Mocktail` only when every ingredient is proven non-alcoholic, so an unknown ingredient blocks it.
2. Option A equals B only if every ingredient is known as alcoholic or non-alcoholic. When D16 was written the OWL KB had no such covering axiom, so A added an assumption (S4). D21 now adds the covering axiom to the OWL KB, but it only says that each ingredient is one or the other, not which one. So option A still turns "unknown" into "non-alcoholic", and B is still the right translation.
3. `hasIngredient(?D, ?I)` in the body is D11 inside the rule: without it, a drink with no recipe rows passes every "for all" (S2 in `discoveries.md`).
4. The warning makes the assumption visible: when it is empty, the negation gives the same answers as OWL on our data.

**Update, `VeganDrink`:** the first version used the weaker form of option A for `VeganDrink`: "no ingredient is known to be an animal product" (`hasAnimalIngredient`). Test: `mystery_liqueur` with only the type `Liqueur` (D6), in `test_liqueur_drink` with `lemon_juice`. With that rule Nemo said vegan (24 vegan drinks). HermiT said not a `VeganDrink` (nothing proves that the liqueur is not an animal product). The rule now mirrors `Mocktail` (the code above). In OWL, for an ingredient, "not `AnimalProduct`" is the same as "`PlantBased`": the two classes are disjoint (D6) and the covering axiom `Ingredient ⊑ PlantBased ⊔ AnimalProduct` (D21) says that every ingredient is in one of them. HermiT proves that every `VeganDrink` has only `PlantBased` ingredients (D21, Example). Same test with the new rule: `test_liqueur_drink` is not vegan (23 vegan drinks), as in HermiT. It is still an alcoholic drink, and the warning still lists `mystery_liqueur`. On the real data nothing changed: 23 vegan drinks, `error` and `warning` empty, 29 equal and 4 different.

## D17. Each defined class is a predicate of its own

**Question:** in the facts, a class assertion is `isa(X, Class)`, for example `isa(gin, "Gin")`. Do the defined classes use the same predicate, `isa(D, "Mocktail")`, or a predicate of their own, `mocktail(D)`?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | One predicate for every class: `isa(?D, "Mocktail") :- ...` | `Mocktail` uses negation on `isa`, so `isa` would depend on its own negation |
| B | `isa` for the asserted classes and the hierarchy; one predicate for each defined drink class and each `DrinkForX` class | More predicates |

**Choice:** Option B. The hierarchy (Part 2) and the six `DislikesX` classes (no negation) stay in `isa`. `AlcoholicDrink`, `Mocktail`, `VeganDrink`, `StrongDrink`, `ReplacementForGinTonic` and the `DrinkForX` classes are predicates of their own.

**In Datalog:**

```text
mocktail(?D) :- isa(?D, "Drink"), hasIngredient(?D, ?I), ~hasIngredientNotNonAlcoholic(?D).
```

**Example:** a two-line test program with option A:

```text
isa("a", "Drink").
isa(?D, "Mocktail") :- isa(?D, "Drink"), ~isa(?D, "AlcoholicDrink").
```

Nemo refuses it: `error: The rules of the program are not stratified.`

**Why:**
1. Negation as failure is only allowed when the program can be split into layers (strata), so that no predicate depends on its own negation. The test shows that Nemo checks this per predicate, not per class name.
2. With option B the layers are clear: facts and hierarchy (`isa`), then `mocktail` and `veganDrink`, then the customer classes, then `mistake` and `fits`.
3. `AlcoholicDrink` and `StrongDrink` use no negation, but they are separate too, so that all drink classes of Part 5 look the same.

**Limit:** the question "which classes is `gin_tonic` in?" needs several predicates, and `isa.csv` does not show the drink classes. In OWL `Mocktail` is a class like any other.

## D18. Disjointness and D11 become error rules

**Question:** in OWL, an individual in two disjoint classes (D1, D5, D6) or a drink without ingredients (D11) makes the KB **inconsistent**. Datalog has no classical negation, so a Datalog program can never be inconsistent. What do we do with these axioms?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | Leave them out | Mistakes in the data stay silent |
| B | One error rule per disjointness axiom | About 40 rules that are almost the same |
| C | The disjoint pairs as facts, and one rule that checks all of them | An OWL axiom is split into a fact and a general rule |

**Choice:** Option C, plus one rule for D11. The predicate `error` must stay empty.

**In Datalog:**

```text
disjoint("AlcoholicIngredient", "NonAlcoholicIngredient").  % AlcoholicIngredient owl:disjointWith NonAlcoholicIngredient
error(?X, ?Problem) :- disjoint(?C1, ?C2), isa(?X, ?C1), isa(?X, ?C2),
                       ?Problem = CONCAT("in two disjoint classes: ", ?C1, " and ", ?C2).

hasSomeIngredient(?D) :- hasIngredient(?D, ?I).
error(?D, "drink without ingredients (D11)") :- isa(?D, "Drink"), ~hasSomeIngredient(?D).
```

An `owl:AllDisjointClasses` axiom becomes one fact per pair (D1: 6 facts for the four top classes).

**Example:**
1. Real data: `error` is empty, like "consistent" in HermiT.
2. Scratch copy with `fake_gin` (types `Gin and NonAlcoholicIngredient`), `fake_rum` (`Rum and NonAlcoholicIngredient`) and a drink `test_contradiction` with both: two rows in `error`. Nemo still answers CQ7 with `test_contradiction`.
3. Scratch copy with no recipe rows for `glass_of_lemon_soda`: `error` has "glass_of_lemon_soda, drink without ingredients (D11)".

**Why:**
1. As D1, D8 and D11 do in OWL, the rules turn a silent mistake into a visible one.
2. One rule for all pairs: a new disjointness axiom is one new fact.
3. D11 is an existential axiom (`Drink ⊑ ∃hasIngredient.Ingredient`). A Datalog rule cannot invent an unknown ingredient, so D11 can only be checked.

**Limits:**
1. An error row stops nothing: the other answers are still computed, also from the wrong facts (example 2). Someone must read `errors.csv`.
2. In Datalog a disjointness axiom only checks. In OWL it also helps to infer, for example that `gin` and `vodka` are different individuals (D5). In Datalog the unique name assumption gives this for free.

## D19. The serving rules become a mistake relation and a check on test servings

**Question:** D14 writes `NonDrinker ⊑ ∀isServed.Mocktail` and `Vegan ⊑ ∀isServed.VeganDrink`. In Datalog a wrong serving cannot make the program inconsistent. How do we answer CQ6 ("is it a mistake to serve this drink to Sara?"), and where do the test servings go?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | A wrong serving is a row of `error` | `error` would mix "the data is wrong" with "this serving breaks a rule" |
| B | A relation `mistake(P, D, Reason)` for every customer and drink, and a check `servingViolation` on the actual servings | Two more predicates |

**Choice:** Option B. The 7 test servings are in their own file, `datalog/test_servings.csv`, not in `customers.csv`: they are test input, not KB data, and `customers.csv` is shared with the OWL KB (D15).

**In Datalog:**

```text
mistake(?P, ?D, "alcohol")        :- isa(?P, "NonDrinker"), isa(?D, "Drink"), ~mocktail(?D).
mistake(?P, ?D, "animal product") :- isa(?P, "Vegan"), isa(?D, "Drink"), ~veganDrink(?D).
isMistake(?P, ?D) :- mistake(?P, ?D, ?Reason).

servingViolation(?P, ?D, ?Reason) :- isServed(?P, ?D), mistake(?P, ?D, ?Reason).
servedWrong(?P, ?D) :- servingViolation(?P, ?D, ?Reason).
servingOk(?P, ?D)   :- isServed(?P, ?D), ~servedWrong(?P, ?D).
```

**Example:** `sara,negroni` gives `servingViolation(sara, negroni, "alcohol")`. The 7 test servings give 4 violations and 3 ok: the same verdicts as HermiT (4 inconsistent, 3 consistent). For Sara, `mistake` lists 20 drinks (19 for alcohol, 5 for an animal product) and 8 safe drinks, equal to OWL.

**Why:**
1. `mistake` answers CQ6 for every drink, served or not, with the reason.
2. All 7 servings are loaded together. In OWL each one had to be tested alone on a fresh copy, because one wrong serving makes the KB inconsistent, and an inconsistent KB entails everything.
3. The rules are written on the customer types, as in D14, so they hold for every customer, also the ones added later.
4. The rules go one way only. With `sara isServed negroni` loaded, `mocktail` still has 9 drinks. In OWL the axiom can also infer (D14, Limit 2).

**Limit:** the reason "alcohol" means "not a mocktail". A drink with an ingredient of unknown alcohol status (D16) is not a mocktail, so it would be a mistake for a `NonDrinker` with the reason "alcohol" (this follows from the rules; not tested). On the real data `warning` is empty.

## D20. Customer suggestions in two versions: the classes of each customer and one general rule

**Question:** D14 says that an OWL class cannot take the customer as a parameter, so the OWL KB has one `DrinkForX` class per customer. A Datalog rule can have the customer as a variable. Do we translate the OWL classes, or write one general rule?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | Translate each `DrinkForX` class one to one | Same limit as OWL: a new customer or a changed profile needs a new rule |
| B | Only one general rule `fits(P, D)` | No class by class comparison with HermiT |
| C | Both, plus a predicate that lists where they disagree | More rules |

**Choice:** Option C. `fitsByClass` collects the six translated classes, `fits` is the general rule, and `fitsDifference` compares them. CQ1, CQ2, CQ8 and CQ9 (by class) use the translated classes, as in OWL; `cq9_no_fit` uses the general rule.

**In Datalog:**

```text
drinkForTom(?D) :- mocktail(?D), ~hasFlavour(?D, "citrus"), ~hasFlavour(?D, "sweet").
fitsByClass("tom", ?D)   :- drinkForTom(?D).

fits(?P, ?D) :- tasteOk(?P, ?D), ~isMistake(?P, ?D), ~dislikedTaste(?P, ?D).
fitsDifference(?P, ?D, "only the general rule") :- fits(?P, ?D), ~fitsByClass(?P, ?D).
fitsDifference(?P, ?D, "only the DrinkForX class") :- fitsByClass(?P, ?D), ~fits(?P, ?D).
```

`fits` reads the profile in `customers.csv`: no mistake for the customer types (D19), no disliked flavour, and a liked flavour or a flavour of a liked ingredient (as in `DrinkForMarco`). A customer with no likes accepts any taste.

**Example:** on the real data both versions give the same 36 pairs, and `fitsDifference` is empty. Two tests on scratch copies of `customers.csv`:
1. Sara becomes `Drinker and Vegan`: `fits` gives Sara 23 drinks (all vegan drinks), `drinkForSara` still has the 8 mocktails, and `fitsDifference` lists 15 alcoholic vegan drinks.
2. A new customer `ana,NonDrinker and NonVegan,,herbal,sweet`: `fits(ana, na_gin_tonic)` at once, with no new rule. There is no class for ana, so `cq9_no_fit_by_class` lists `ana` and `eva`: a wrong "no drink fits".

**Why:**
1. The translated classes give an honest comparison with HermiT, class by class: 29 equal, 4 different, all 4 caused by the complete drink flavours under the closed world (S5).
2. The general rule shows what D14 says OWL cannot do.
3. `fitsDifference` turns "the two versions agree" into a checked result.

**Limits:**
1. The general rule is our reading of the profiles. Like `DrinkForNoor`, it puts no condition on `NonVegan` or `Drinker`, and "no likes means any taste" is our choice.
2. The two versions agree on our data only because the classes were written by hand from the same profiles.

## D21. Every ingredient is alcoholic or non-alcoholic, and plant-based or an animal product

**Question:** the KB says that `AlcoholicIngredient` and `NonAlcoholicIngredient` are disjoint, and also `PlantBased` and `AnimalProduct` (D6). It does not say that every ingredient is in one class of each pair. Do we add this, and how?

**Options:**

| Option | Idea | Problem |
| :- | :- | :- |
| A | No covering: each ingredient class is placed under one class of each pair by hand (D3, D6) | An ingredient of unknown type is in neither class. The KB uses no `or`, so it does not use all of ALC |
| B | A covering axiom on both pairs: `Ingredient ⊑ AlcoholicIngredient ⊔ NonAlcoholicIngredient` and `Ingredient ⊑ PlantBased ⊔ AnimalProduct` | It says that one of the two holds, not which one |
| C | Define `NonAlcoholicIngredient ≡ Ingredient ⊓ ¬AlcoholicIngredient` (and `AnimalProduct` in the same way) | With the disjointness it means the same as B, but it uses `not` instead of `or`, it turns a primitive class into a defined one (against D3), and the choice of which class to define is arbitrary |

**Choice:** Option B, two covering axioms on `Ingredient`. Together with the disjointness, each pair now splits `Ingredient` into two parts: every ingredient is in exactly one class of each pair.

**In DL:**
1. `Ingredient ⊑ AlcoholicIngredient ⊔ NonAlcoholicIngredient`
2. `Ingredient ⊑ PlantBased ⊔ AnimalProduct`

In the `.ttl`, both are `rdfs:subClassOf [ rdf:type owl:Class ; owl:unionOf ( ... ) ]` on `:Ingredient`.

**Example:** class-level results from HermiT (`evaluation/owl_results.md`, section 6). Each test class is added to a fresh copy of the KB, and to a copy where the two covering axioms are removed in memory:

| Test class | With covering | Without covering |
| :- | :- | :- |
| `Drink and not AlcoholicDrink and not Mocktail` | unsatisfiable | satisfiable |
| `VeganDrink and not (hasIngredient only PlantBased)` | unsatisfiable | satisfiable |

1. HermiT proves `Drink ⊓ ¬AlcoholicDrink ⊑ Mocktail`. A drink with no alcoholic ingredient has only ingredients that are not alcoholic (`hasIngredient` has range `Ingredient`), and by the covering axiom these are non-alcoholic. `Mocktail and AlcoholicDrink` is unsatisfiable with and without covering (HermiT, same session). So with the covering axiom, `Mocktail ≡ Drink ⊓ ¬AlcoholicDrink`.
2. In the same way, every `VeganDrink` has only `PlantBased` ingredients.
3. An unknown ingredient is still not classified. The test drink of S4 (`test_syrup_drink` with `lemon_juice` and `mystery_syrup`, typed only `PlantBased`, with a closure), added in memory: HermiT does not make it a `Mocktail` (types: `VeganDrink`), but it does prove that it is an instance of `AlcoholicDrink or Mocktail`.

**Why:**
1. The KB used no union, so "all of ALC" failed. It now has 2 unions, and all of ALC is used.
2. The covering axiom is a design pattern from the lectures. It is the partner of the disjointness that was already there: disjointness says "at most one class of the pair", covering says "at least one".
3. It states a rule we already followed in the data: every ingredient must be classified one way in each pair.
4. Datalog has no disjunction, so it cannot state a covering axiom. The warning rule of D16 is the closed world counterpart: it lists every ingredient that is in neither class of a pair. OWL can state the rule but never reports an ingredient that breaks it (under the open world, that ingredient is simply in one of the two, unknown which). Datalog cannot state the rule but can check it.

**Limits:**
1. It adds no new instance answers for our data, because every ingredient is already typed in both pairs. All CQ answers are the same as before, and `datalog/compare_owl.py` still gives 29 equal, 4 different.
2. It only matters for ingredients of unknown type and for class-level reasoning (the example above).

## D22. "Nobody likes and dislikes the same flavour" is checked in Datalog, not in OWL

**Question:** can a customer like and dislike the same flavour? If not, where do we state it?

**Options:**

| Option | Idea | Result |
| :- | :- | :- |
| A | No axiom in the OWL KB. A Datalog rule reports the profile as an error | **Chosen** |
| B | `likesFlavour` and `dislikesFlavour` are disjoint properties in the OWL KB | Tested on an in-memory copy of the KB (`evaluation/owl_results.md`, section 7) and rejected: one contradictory profile makes the whole KB inconsistent |
| C | Leave it to the data: we just never enter such a customer | Nothing checks it. A mistake in `customers.csv` or in Protégé stays hidden |

**Choice:** Option A. No axiom in the OWL KB. The check is done in Datalog only (Part 4, Check 4 of `datalog/drinks.rls`).

**In DL:** option B would be role disjointness, `Dis(likesFlavour, dislikesFlavour)`, which means `likesFlavour ⊓ dislikesFlavour ⊑ ⊥`: no pair (person, flavour) is in both properties. It would be allowed in OWL 2 DL, because both properties are simple (neither one is transitive, has a property chain or has sub-properties; the only chain of the KB is on `hasFlavour`, D10). In Datalog: `error(?P, "likes and dislikes the same flavour: ...") :- likesFlavour(?P, ?F), dislikesFlavour(?P, ?F).`

**Example:** `noor` likes `bitter` and `citrus` in the data. We add `noor dislikesFlavour citrus`:

| Where | Result |
| :- | :- |
| OWL test version (the KB plus the axiom, in memory) | HermiT: inconsistent |
| OWL KB (no axiom) | HermiT: consistent; `noor` simply becomes a `DislikesCitrus` |
| Datalog (scratch copy of `customers.csv`) | Nemo: one row in `error`: `noor,likes and dislikes the same flavour: citrus`. The answers for the other customers and all CQ answers stay the same. Noor's own answers use the wrong profile: the general rule `fits(noor, D)` drops from 8 drinks to 1 (`na_gin_tonic`), while the class version `fitsByClass(noor, D)` stays at 8, because `DrinkForNoor` does not check dislikes |

On the real data the Datalog `error` stays empty.

**Why:**
1. With option B, one wrong profile makes the whole KB inconsistent. HermiT then reports an inconsistent ontology and does not classify it, so no competency question gets a meaningful answer, not even the questions about the other customers. For servings this is what we want (D14, CQ6): each serving is tested on a copy of the KB, so an inconsistency points to exactly one wrong serving. A profile is part of the KB itself, so a wrong profile would stop all reasoning. Profiles could also be tested one by one on copies, but this is a design choice: we prefer one Datalog rule that checks every profile.
2. The KB already uses 6 constructs beyond ALC (`evaluation/owl_results.md`, section 3), so it does not need this one.
3. Datalog needs only one rule for the same check. A contradictory profile becomes a visible `error` row, like the disjoint classes (D18), and the answers for the other customers stay available. As in D18, the error row stops nothing: the wrong profile is still used for its own customer, so someone must read `errors.csv`.

**Limits:**
1. The OWL KB accepts a customer who likes and dislikes the same flavour. Only the Datalog check reports it.
2. Option B would only link `likesFlavour` and `dislikesFlavour`. Liking an ingredient and disliking its flavour would still be allowed, because `likesIngredient` is a different property and no axiom turns a liked ingredient into liked flavours. Tested with HermiT on the test version: `marco` likes `gin` (flavour `herbal`); with `marco dislikesFlavour herbal` added, it stayed consistent and `marco` became a `DislikesHerbal`. The Datalog rule has the same limit.
3. All CQ answers are the same with and without the axiom (section 7 of `owl_results.md`), and `datalog/compare_owl.py` still gives 29 equal, 4 different.
