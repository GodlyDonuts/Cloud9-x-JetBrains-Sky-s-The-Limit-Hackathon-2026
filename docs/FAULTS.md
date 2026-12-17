# Fewest approvals that break a book

In the Sentinels opening, approving K’Sante Top for the opponent breaks the four-card Cloud9 book even when Cloud9 adapts both bans. Cloud9 can still defend with its wider set of modeled plans. K’Sante Top, Anivia Mid and Veigar Mid are the only three-approval set that breaks that defense. Every smaller set leaves it intact.

This is a post-hoc sensitivity study of the nine books found in 43 Cloud9 first-seat openings. The historical record supplies the opening through turn 12 and earlier player-role evidence. Added approvals are counterfactual. The four-ban tree, later picks and check results are model-derived. The analysis uses only draft actions that were known at turn 12.

## Results

Each entry is the fewest added opponent role approvals that defeats the stated policy. The [machine-readable audit](../metis/public/faults.json) records every minimum witness.

| Opening | Eligible approvals | Frozen book, free bans | Frozen book, targeted bans | All plans, targeted bans |
| --- | ---: | ---: | ---: | ---: |
| 77 · Sentinels | 24 | 1 | 1 | 3 |
| 99 · Dignitas | 21 | 0 | 1 | Survives all |
| 128 · FlyQuest | 19 | Survives all | Survives all | Survives all |
| 148 · LYON | 18 | 0 | 1 | Survives all |
| 151 · Team Liquid | 20 | 1 | 1 | Survives all |
| 152 · Team Liquid | 18 | 1 | 1 | Survives all |
| 153 · Team Liquid | 17 | 1 | Survives all | Survives all |
| 176 · Disguised | 21 | 1 | 1 | Survives all |
| 217 · LYON | 17 | Survives all | Survives all | Survives all |

- **Free bans** require the frozen book to handle every legal modeled ban sequence in which Cloud9 avoids banning its rehearsed pair champions. Two books already fail this test before any opponent approval changes. Five of the seven initially safe books lose this property with one approval.
- **Targeted bans** let Cloud9 choose each of its bans after the preceding opponent action. Six frozen books lose this guarantee with one approval. K’Sante Top is the sole minimum in four cases. Dignitas has three separate one-approval faults, Ambessa Top, Gwen Top and Aurora Mid. LYON opening 148 has two, Ambessa Top and Gwen Top.
- **All plans** uses every admitted Cloud9 plan and gives Cloud9 the same targeted bans. Eight of nine openings defend against every tested approval subset. FlyQuest 128 and LYON 217 keep their original books under free bans throughout the tested sets.

## A forcing line and a repair

**Sentinels 77.** With all three approvals, the opponent can remove both Ambessa and Renekton. If Cloud9 bans one first, the opponent can spend its next ban on a legal neutral champion. One losing branch is S13 Ambessa, C14 Akali, S15 Renekton, C16 Akshan, then S4 K’Sante. At that ban state every admitted Cloud9 card fails the contract against at least one possible opponent reply or fails to leave a legal last pick. The forcing argument quantifies over Cloud9’s ban choices. The branch is one legal illustration.

With K’Sante Top and only Anivia Mid added, Cloud9 can still defend after S13 Ambessa by banning Anivia or Taliyah at C14. With K’Sante Top and only Veigar Mid added, the corresponding C14 bans are Veigar or Taliyah. Both sets of additions leave an adaptive defense. With all three approvals present, every C14 choice can be defeated after Ambessa. A replay with passive Cloud9 bans can already lose under either two-approval scenario. The three-approval interaction changes the guarantee over the whole policy.

**Team Liquid 153.** Approving K’Sante Top breaks free bans. S13 Galio, C14 Ahri, S15 Gnar, C16 Akshan and S4 K’Sante is a legal example. The original book survives with targeted bans. After S13 Galio, C14 Ambessa preserves a response to every modeled S15. If S15 is Gnar, C16 Xin Zhao preserves the book’s answer. The targeted book survives every subset of the 17 eligible approvals in this opening.

## What was varied

The book audit freezes player pools at each cutoff. The default requires two prior team picks and at least one prior player observation on the assigned role. The wider gate requires one prior team pick and keeps the player-role requirement. Each eligible addition is one champion-role edge present only under the wider gate. Champions in the public prefix or locked earlier in the Fearless series are excluded. Cloud9’s role pool, the six public picks, the books, champion tags and job requirements are frozen. The audit reuses the three-of-five checks threshold and the mandatory jobs from the book audit.

A pair becomes available when at least one of its feasible role mappings has all its missing approvals. Two approvals can create a pair absent under either approval alone. A Cloud9 card must leave at least one legal opponent last pick and meet the contract against all legal last picks for that fourth pick. Adding a legal pair can create a new threat or give a card a legal last pick where it previously had none.

## How the minima are proved

Ban sets share terminal evaluations. The study uses a common material champion universe for the opening and pads neutral moves with distinct legal names. This keeps the ordered S13, C14, S15, C16 information structure while using bits for surviving pairs and safe terminal sets. The offline audit includes openings 151 and 217 even though their fully widened windows exceed the interactive solver’s size limits.

The search starts at zero approvals and exhausts each cardinality until it finds a failure. It shares work across approval subsets that activate the same opponent pairs. It can also certify an entire interval of subsets at once. Within an interval, the solver treats every possible bad pair as present. It credits a good pair only if the pair is known present or if the proof is conditioned on that pair being present. The lower bound checks every possibly legal opponent move and uses Cloud9 moves guaranteed legal within the interval. An interval that fails this conservative test is narrowed until it passes or individual approval sets are tested.

For opening 77, a second run without interval pruning checked 24 singletons, 276 doubles and 2,024 triples against the exact terminal evaluator. It found the same unique triple. For opening 153, the same check on all 131,072 subsets found no targeted fault. Those subsets activate 256 distinct pair families. The regression suite compares the live solver against the batch evaluator on pivotal subsets and verifies the losing replay paths. A separate local check compared 34 baseline and edited windows across all nine openings. One full audit run took 2.38 seconds.

## Reproduce

```sh
python3 -m metis.faults --output /tmp/metis-faults.json
cmp metis/public/faults.json /tmp/metis-faults.json
python3 -m unittest discover -s tests -p test_faults.py -v
```

The nine cases were selected because the preceding audit found books. They provide sensitivity results for these particular openings. Different opponents, patches, player comfort, champion tags and strategic jobs can change the results. Success here is a guarantee inside the specified draft and scoring model. The analysis measures modeled options. Opponent preferences and game outcomes were outside this protocol.

The model summary in `metis/public/faults.json` adapts LoL-Draft v2026.08 by DeusExMachina1993 and Leaguepedia contributors under CC BY-SA 4.0, with ChainCC’s League of Legends esports match dataset, accessed 2026-12-17, under CC BY 4.0. The adaptations freeze opponent and Cloud9 role sets at each cutoff, form approval subsets and summarize model verdicts. [Data credits](../metis/open/NOTICE.md) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
