# Turn-12 playbook retrospective

The default solver offered a playbook in **9 of 43** first-seat Cloud9 replays. It completed the comparison in 13 and abstained in 30. Four openings needed both tactics and the ability to wait for the opponent’s fourth pick to guarantee the target. The exact book survived a wider opponent pool in **2 of 7** tested cases. These are model results from a post-hoc replay audit.

## Population and rules

We used every Cloud9 first-selection draft in the bundled sources, including games with no cutoff scouting history. The two sources contain 227 drafts. Cloud9 played in 78, with first selection in 43. The 35 second-seat games fall outside this playbook’s turn order. The audited games include 37 archive drafts and six later playoff drafts.

For each game, the solver received only the public draft through turn 12 and prior games’ shared Fearless locks. Current-game scouting came from the last reported lineup at the production cutoff. Archive evidence excludes the entire test series, uses its first UTC date and applies the history function’s six-hour buffer. The six later playoff replays all use the production archive limit for scouting and can carry earlier playoff game picks as public locks. They use the same hand-authored tactic checks and span later patches. The later grouping is chronological, and neither grouping was reserved as a prospective validation sample.

The default gates require two earlier team picks and one earlier start by the cutoff player in a given role. Champions already in the draft are exempt from the team count gate. All approved role assignments are eligible. The jobs contract requires two entry tools for river or separate side player, wave holder and rotator for side. The floor is three of five explicit checks. A guarantee means Cloud9 retains a legal reply at that floor after every supported opponent branch, provided Cloud9 uses the corresponding ban policy. A branch remains in scope only while at least one admitted opposing pair remains. Score checks measure tagged jobs and matchups. There is no outcome, execution or opponent-frequency estimate.

## How much did timing help?

| Model question | All dates | Archive | Later playoffs |
| --- | ---: | ---: | ---: |
| Offered a book across every eligible replay | 9/43 | 8/37 | 1/6 |
| Could solve the modeled window | 13/43 | 11/37 | 2/6 |
| Only river, with the full supply of eligible river cards | 4/13 | 4/11 | 0/2 |
| Only side, with the full supply of eligible side cards | 3/13 | 3/11 | 0/2 |
| Fix one exact card at turn 12 | 0/13 | 0/11 | 0/2 |
| Fix one card after all four bans, before seeing turn 17 | 5/13 | 5/11 | 0/2 |
| Choose after seeing turn 17 | 9/13 | 8/11 | 1/2 |
| Choosing after turn 17 beats both single tactics | 4/13 | 3/11 | 1/2 |
| Choosing after turn 17 beats choosing before it | 4/13 | 3/11 | 1/2 |

Each control may optimize Cloud9’s bans independently. The single-tactic controls still choose a card after turn 17. The exact turn-12 commitment control can choose its card from all usable options before bans and then optimize its bans for that choice. The control that chooses before turn 17 can use the full four-ban history when choosing its card. All five controls face the same modeled opponent.

We proved the minimum size for each of the nine selected books. Five take three cards, three take four and one takes five. Five windows could meet the same floor without waiting for turn 17. One of those, Disguised on August 8, received a mixed three-card book through tie-breaking even though the full side-only supply passed. A mixed book by itself gives no evidence of a timing advantage.

At least one team had no role-supported finish from the opening in all 30 abstentions. Cloud9 lacked a finish in 17 cases, the opponent in 25 and both in 12. The other four cases were solved and failed to guarantee the floor even with all eligible cards. In FlyQuest game one on August 16, the model’s denial uses bans on Aurora and Orianna followed by the opponent claiming Rumble. The observed opponent Wukong–Azir finish fit the baseline role pools in that same game. An admissible historical finish and a failed guarantee can occur together.

## Did the model cover what happened next?

| Check after revealing the remaining actions | Result |
| --- | ---: |
| All four played bans stayed in the role-supported tree | 12/13 solved |
| Both played Cloud9 bans passed the book’s safety test | 7/9 books |
| Observed turn 17 had a role-supported turn 20 completion | 13/43 |
| The actual opponent turn 17 and turn 20 pair fit the default gate together | 8/43 |
| That opponent pair fit when requiring just one prior team pick | 12/43 |
| The actual Cloud9 pair fit the role gate | 7/43 |
| A rehearsed card could answer the observed turn 17 at the three-check floor | 9/9 books |
| The actual Cloud9 pair appeared in the book | 0/9 books |

Pair support allows any injective assignment of all five played champions to approved roles for the cutoff lineup. It only checks model admission of the observed picks. The last two rows measure different events. A book answer can use alternative Cloud9 picks and must cover the model’s remaining opponent answers. The 9/9 counterfactual count applies only to the nine offered books. The 0/9 counts exact pairs and does not address whether the team followed similar jobs with other champions.

Most pair misses follow champion exclusions. The Cloud9 pair missed 36 times, with 33 exclusions and three conflicts among individually allowed champions. The opponent pair missed 35 times, with 34 exclusions and one role conflict. Counts and prior observed roles for each excluded champion appear in the JSON. In Disguised game two on August 8, Taliyah and Vayne could each enter the default pool, but the final five could not fill all five roles together. In FlyQuest game four on May 23, the legal fourth ban, Gnar, removed the model’s last opponent completion. The actual opposing finish was Taliyah–Quinn and Quinn had zero supporting team picks at the cutoff.

The observed bans are legal game actions. Bans on champions unused by any modeled pair fall into an equivalent class in the solver. For an admitted terminal state, that equivalence preserves the result of the proof. Material flags in the JSON identify which exact historical bans could affect the modeled pairs.

## Wider opponents

The wider run changes only the opponent team threshold from two prior picks to one and keeps the one-start player-role requirement. It retains the exact original rehearsed cards and reoptimizes bans. The solver could evaluate 10 of 13 baseline windows, including seven of the nine with original books. Two of the seven original books still passed. With the entire Cloud9 card supply available, the wider solver passed six of the ten windows. The other three exceeded the live proof’s size guard. The low pair coverage after widening means this is one sensitivity test, with many historical replies still outside the model.

- **Sentinels, April 12, game one.** The base result needs both tactics and the later decision. Yorick at turn 20 was excluded with one prior Top start. The wider gate admits the played pair and eliminates the guarantee even with all Cloud9 cards.
- **FlyQuest, May 23, game one.** The exact four-card book passes even after widening. It covers all 45,958 equivalent terminal ban states in which Cloud9 avoids banning its rehearsed pairs. These states are unweighted.
- **Team Liquid, June 13, game three.** The four-card demo book still has a widened winning ban policy. If Cloud9 only protects its own cards, 844 of 26,539 equivalent terminal sets expose a reply below the floor. Xin Zhao is the only single ban that covers all those losses. The real Cloud9 picks, Sejuani and Ambessa, fit the role gate and are absent from the selected book.
- **LYON, September 19, game three.** The single later playoff success needs five cards and both tactics. The wider search exceeds the guard. The played Cloud9 finish was Orianna–Rakan, whose full five could not be assigned to the cutoff role pools.

Only sensitivity to the stated pool, tags and rule is established. Results depend on archival coverage, roster turnover, hand-authored jobs and the assumption that earlier stage appearances provide useful bounds. Games in a series share locks and evidence. Counts are descriptive and dependent. These replays provide no estimate of win probability, scrim execution, future adoption or the causal effect of delaying a pick.

## Reproduce locally

Run with Python 3.10 or newer from the repository root. The full audit took about seven seconds on the development machine. It uses pinned files, needs no credentials and makes no network requests.

```sh
python3 -m metis.book_audit --output /tmp/metis-book-audit.json
cmp /tmp/metis-book-audit.json metis/public/book-audit.json
python3 -m unittest discover -s tests -p 'test_book_audit.py' -v
```

The generated file is a separate adaptation under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). MĒTIS filters Cloud9 first-seat games, builds cutoff role pools, projects the observed suffix and generates per-case solver comparisons. The archive is adapted from DeusExMachina1993’s LoL-Draft v2026.08, itself adapted from Leaguepedia contributors under CC BY-SA 3.0. Player roles and later drafts are adapted from **ChainCC. League of Legends esports match dataset.** Accessed 2026-12-17 under CC BY 4.0. No GRID material is used. [Bundled source notices](../metis/open/NOTICE.md) · [LoL-Draft v2026.08](https://github.com/DeusExMachina1993/LoL-Draft/tree/v2026.08) · [Leaguepedia](https://lol.fandom.com/) · [ChainCC](https://chaincc.lol/free/data).
