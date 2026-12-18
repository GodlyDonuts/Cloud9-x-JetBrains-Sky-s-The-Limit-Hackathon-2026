# A practice book before either ban

[Open the practice book](http://127.0.0.1:8765/#prep) · [Compare the bans](http://127.0.0.1:8765/#switch)

Rewind the June 13 game to turn 14. Cloud9 knows the three visible picks per side and the Fearless locks. The book must be ready before Team Liquid chooses its final ban. After that ban, Cloud9 can choose a different reply ban for each branch. After Liquid shows its fourth pick, Cloud9 can choose from the same book. A card fixes the closing pair, all five roles and the map duties before Liquid’s last pick. [Match study and the information cutoff](WAVE.md)

Under the sequential wave rule, the smallest book has **three duty cards and two previously unseen role pairs**. If one unseen pair is all the practice block can accommodate, the smallest book takes **four duty cards**. The only viable unseen role pair across all 138 literal opposing bans is **Thanatos top Gwen and Blaber jungle Xin Zhao**, with Twisted Fate clearing the wave before rotating. There are six tied books at each optimum. The evaluated menu can switch between them. No single card or role pair occurs in every feasible book when the number of unseen pairs is unrestricted. [Per-ban closing evidence](HINGE.md)

| Card in the selected one-new-pair book | Standing evidence |
| --- | --- |
| Thanatos top K’Sante and Blaber jungle Ambessa. K’Sante goes side. | Two prior joint starts in the assigned roles, against FlyQuest and Shopify Rebellion |
| APA mid Annie and Blaber jungle Vi. Play for river. | One prior joint start, against FlyQuest |
| APA mid Annie and Blaber jungle Wukong. Play for river. | One prior joint start, against Dignitas |
| Thanatos top Gwen and Blaber jungle Xin Zhao. Gwen goes side. | No prior joint start in the assigned roles. Each has prior starts separately. |

The selected shortest book keeps the K’Sante–Ambessa and Gwen–Xin Zhao side cards and replaces both Annie river cards with APA mid Annie and Blaber jungle Malphite. That river card has no prior joint start in these roles. The roles and evidence refer to the frozen public records. [Player record attribution](../metis/open/NOTICE.md)

## When to give up Xin Zhao

- After Jayce, Cloud9 can ban Xin Zhao and use the two prior river pairs. The displayed four-card book also allows Gragas, which keeps the side option live.
- After Annie, Vi or Wukong, Cloud9 must leave both Gwen and Xin Zhao open to keep coverage with just that one new pair. The displayed book can only ban Gragas in those branches.
- If Liquid bans Gwen or Xin Zhao itself, the displayed four-card book can cover every supported fourth with the prior river pairs. After Ambessa, the displayed book can only ban Xin Zhao. A different policy may use other replies.

Delete Gwen–Xin Zhao from the chosen four-card book and Annie, Vi and Wukong become forcing bans. No single replacement restores coverage. One minimum repair adds the Ambessa–Xin Zhao side card and the Galio–Wukong river card, both unseen in the assigned roles. Deleting either Annie river card instead exposes Ambessa, Gwen and Xin Zhao as forcing bans. One repair adds the Annie–Malphite river card and raises the overall book to two unseen pairs. Deleting K’Sante–Ambessa exposes Annie, Vi and Wukong. A previously played Ambessa top plus Malphite jungle side card can replace it.

## How sensitive is the roster rule?

| Variant | Inclusion-minimal feasible books | Fewest cards, unseen pairs | Fewest unseen pairs, cards |
| --- | ---: | --- | --- |
| Sequential | 427 | 3 cards, 2 unseen | 1 unseen, 4 cards |
| Yunara clears | 478 | 3 cards, 2 unseen | 1 unseen, 4 cards |
| Gragas loses engage credit | 427 | 3 cards, 2 unseen | 1 unseen, 4 cards |
| Opponent needs two prior team picks | 214 | 3 cards, 2 unseen | 1 unseen, 4 cards |
| Ambessa gains engage credit | 59 | 3 cards, 3 unseen | 2 unseen, 4 cards |

The stricter opposing team gate admits K’Sante top and Xin Zhao jungle as a second viable one-new-pair option. Crediting Ambessa with engage instead forces one specific Ambessa top and Xin Zhao jungle card in every feasible book. Crediting Jax with engage restores a forcing Liquid ban even with the full card inventory. The two-prior-player-start rule also has a forcing ban. The app lists an obstruction for every infeasible variant. [Wave assumptions](WAVE.md)

## Reproduce and inspect

For each legal pair of bans, build one clause per supported fourth. The clause contains every assigned card that survives all legal lasts for that fourth. A valid book must contain at least one card from every clause for some outgoing ban after each incoming ban. The solver enumerates minimal hitting sets for each outgoing ban, takes the inclusion-minimal union of choices per incoming ban, then combines those incoming requirements by pairwise set union. Supersets can be dropped during combination because they can never allow a smaller extension. The final antichain captures all feasible books by containment. Scanning it establishes both optima and allows exact forced-card and forced-pair checks. Pinning adds the required cards to every compatible book before removing supersets. Exclusion filters away the books containing the excluded cards. We replay every individual ban against the selected policy in the tests.

There are 28 equivalent incoming ban effects under the sequential variant. Other represents 111 catalog names that occur in neither side’s role-complete finishes in this window. The model supplies distinct literal examples for two Other bans. When choosing a different literal name from Other, the second ban still excludes the first selected name. A single fixed Cloud9 ban for all branches would fail draft legality when Liquid bans that name first. Each policy keeps all legal reply effects that work with its fixed practice book.

```sh
python3 -m unittest discover -s tests -p test_whole_book.py -v
python3 -c 'from metis.whole_book import api; d=api({"variant":"sequential"}); print(d["book"]["ties"], d["oneNew"][0]["roles"])'
```

`metis.whole_book.api` accepts `variant`, `pin` and `exclude`. Pin and exclude accept one integer or an array. Card ID zero is valid. `menu` evaluates an exact selection independently of pins, respects exclusions and returns `tested.policy`, plus `tested.obstructions` for exposed bans and deletion and repair details when feasible.

- `book` minimizes unseen role pairs, then cards. `minimumBook` minimizes cards, then unseen role pairs. Each includes the exact tied menus as `ties`, a selected menu as `ids`, a policy and deletion results. `cards` maps its IDs to duties and co-start evidence.
- Each policy row describes one incoming effect with its literal multiplicity. `secondChoices` is the array of outgoing effects that work with the book. `playedSecondChoices` requires prior pairs for the entire branch. `secondCount` counts literal choices. The selected outgoing ban has `secondExample` and fourths grouped by assigned card. `firstExample` and `secondExample` are jointly legal.
- Each deletion gives the forcing incoming effects and their total literal count. `repairs` lists the single-card additions that restore coverage without the removed card. `replacement` is a shortest set of additions, preferring fewer total unseen pairs on ties. Null means nothing can repair the deletion under the active constraints.
- `oneNew` lists viable single novel role signatures represented among the inclusion-minimal books. `cards` is the smallest witness for that signature. Incoming ban advice is computed with every available prior card and every card for that signature. It may allow replies the fixed witness cannot use.
- `impossible` lists incoming bans that beat the entire available inventory, with an example outgoing ban and its gaps. `proof` gives the numbers of inclusion-minimal books globally and per incoming effect. `forced` reports membership across all feasible menus under the active pins and exclusions.

The sample was found after inspection. Historical picks and role co-starts are observed. The search and proposed allocations are conditional on the draft eligibility and kit rules. A co-start shows who played the roles together. It does not establish scrim familiarity, successful execution of the map duties or a win advantage.
