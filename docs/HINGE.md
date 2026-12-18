# Which ban buys a familiar finish?

In the June 13 LCS lower final, Team Liquid banned Jayce and Cloud9 banned Jax. The draft log records both. Rewind to the 14th action and ask which Cloud9 ban lets APA and Blaber use a closing pair they already played together in those roles. The search treats both later bans as choices. [Observed draft and model rules](WAVE.md)

| Team Liquid ban | Cloud9 ban | Supported fourths | Gaps with any pair | Gaps with prior pairs |
| --- | --- | ---: | ---: | ---: |
| Jayce | Xin Zhao | 17 | 0 | 0 |
| Jayce | Jax | 17 | 0 | 3 |
| Annie | Gragas | 18 | 0 | 13 |

The table uses the sequential wave rule. After Jayce, **Xin Zhao is the only one of 137 legal bans** that covers every supported fourth with a prior pair. APA mid Annie with Blaber jungle Vi covers 16. APA mid Annie with Blaber jungle Wukong also covers 16. Together they cover all 17, including fourth picks of their respective alternative junglers. The evidence includes Cloud9 vs FlyQuest game one on May 10 for Vi and vs Dignitas game one on May 2 for Wukong. Earlier draft order can differ from the proposed finish. If you allow an unseen pair, one Annie mid plus Malphite jungle plan is sufficient under the same model. [Player records and attribution](../metis/open/NOTICE.md)

The recorded Jax ban leaves Gragas, K’Sante and Xin Zhao fourth needing at least one previously unseen pair across those branches. For example, if Liquid shows Xin Zhao fourth, Gragas last beats the modeled exit of Thanatos top K’Sante with Blaber jungle Ambessa. The tool shows a counterexample to a specific plan. The alternative minimum book after Jax allocates two plans with one unseen pair between them.

If Liquid bans Annie, only Gragas preserves coverage with the sequential rule and the book needs an unseen pair. Try Wukong fourth. Each passing pair protects Xin Zhao for Cloud9, with Twisted Fate clearing then rotating. Count Jax as an engage and the repair fails. If you require two prior starts per player in role, the one recorded Thanatos top Twisted Fate start no longer qualifies. The same Jayce and Xin Zhao bans now leave nine supported fourths and no passing plan in any of them. [Timing assumptions and adverse checks](WAVE.md) · [Prior partners](PARTNERS.md)

## What the calculation proves

A card fixes two champion picks, the full five-role assignment and one set of modeled map duties. It covers a fourth only if at least one legal last pick remains and the same card meets the rule against every such last. An unseen pair means the two named starter players have no prior game together on these two champions in these roles in the frozen records. Individual starts, an appearance by a substitute and the same picks with reversed roles supply different evidence. The two champions can have been picked at any turns in the prior game.

The solver builds a fourth-pick bit mask for every card from the Wave search. For any uncovered fourth a complete book must contain one of the cards covering it. The solver tries those choices, removes the covered fourths and remembers which unseen role pairs have already been paid for. It minimizes two objectives independently. One starts with the fewest cards and breaks ties by fewer unseen pairs. The other starts with the fewest distinct unseen pairs and breaks ties by fewer cards. The prior-only book uses only cards with co-start evidence. A book size counts duty cards. Changing duties with the same unseen pair adds no second pair but can add a second card.

All 138 release-eligible champion names after the prefix, and 137 after one ban, are represented for the featured draft. Other groups names that cannot enter any role-complete finish here. [Riot patch manifests](ROSTERS.md) supply literal names. Earlier games supply representative names, with same-patch evidence preferred. The second ban cannot reuse the first name, including two bans from Other. Group counts represent legal draft choices and carry no inferred probabilities. Fourths and lasts use the scouting thresholds and model assumptions in Wave. If no supported fourth survives, we return no book. [Window and legality](WAVE.md)

The finding was selected retrospectively. The co-starts and recorded draft are observations. The proposed bans, duty plans and all coverage figures are model results. The synthetic optimization tests are implementation checks. Prior games do not show unseen scrim practice, the ability to execute this map plan or evidence about a win rate.

## API and verification

Call `metis.hinge.api` with a dict. `id` defaults to the featured replay and `variant` defaults to `sequential`. Supply `first`, then optionally `second` and `fourth`. Ban inputs accept literal names and `Other`. A request never selects the recorded later actions automatically.

- `legal.first` and `legal.second` are arrays of literal names. `incoming` and `final` are arrays of grouped ban rows. Their `count` is the number of names represented and `example` is one available literal name. `incoming.covered` and `incoming.playedCovered` count literal outgoing bans retaining complete coverage under each rule.
- `final` rows expose `fourths` as a count, `gaps` and `playedGaps` as name arrays and `minPlans`, `minNew`, `newPlanCount` and `playedPlanCount` as counts or null. `newPlanCount` is the smallest card count at the optimum `minNew`.
- `row` adds concrete ban names and three books. `book` puts unseen pairs first, `minimumBook` puts cards first and `playedBook` requires co-starts. A book includes counts `plans` and `newPairs` and an array of `cards`. The card has fixed `mapping` and duties, closing-pair `roles`, an array of `earlier` games and `covers` entries giving a fourth and an array of surviving legal lasts.
- `row.replies` lists all supported fourths. `passing` and `played` count assigned duty cards. `playedObstructions` gives compact blocked or countered examples when there is no prior-pair answer. `row.witnessFourth` leads with an unrestricted gap, then a prior-only gap, then the first supported fourth. Request a fourth to get the full `line`, including legal opponent last picks and failure reasons. Prior exact co-starts are attached under each assignment’s `earlier`. The inherited answer-level `past` contains name-only appearances.
- `visibleRoles` shows both sides’ public picks with prior player-role start counts and eligibility under the active gate. It shows a role with previous starts even if the current variant excludes it.

```sh
python3 -m unittest discover -s tests -p test_hinge.py -v
python3 -c 'from metis.hinge import api; print(api({"first": "Jayce", "second": "Xin Zhao"})["row"]["playedBook"])'
```

The tests replay each last pick on the two prior cards, compare the optimizer with exhaustive subsets on small instances, substitute a player in earlier records, poison all six later actions and compare coverage to Wave under every variant.
