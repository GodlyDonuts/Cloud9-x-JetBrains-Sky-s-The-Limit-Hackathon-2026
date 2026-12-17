# When the side plan must disengage

For Cloud9 vs Team Liquid on June 13, game three, the four-card book guarantees three checks with the wider Team Liquid pool. Cloud9 can retain K’Sante and reserve its turn-14 ban for Xin Zhao, or replace K’Sante with Renekton and keep both bans available. Both guarantees fail if every side finish must also match the opponent’s engage tools with disengage tools. The full Cloud9 inventory still fails with both teams admitted after one earlier team start and the same player-role gate.

The side job gate already requires a solo laner, a wave holder and a rotator. Those jobs provide the three checks in the baseline. A job-complete side card with a legal opposing last pick therefore clears three checks even when both opponent-facing checks fail. The river job gate requires two starts, leaving area control, anchors and opposed checks to affect the score. Widening Team Liquid offers one example of where the points still matter. The full Sentinels inventory guarantees jobs alone, while the three-point floor breaks the guarantee.

## Nine frozen books

The audit uses the nine book entries in the bundled archive, including the September playoff replay. The original book column keeps the exact archived cards. The full inventory column allows every job-admitted card. All four columns let Cloud9 adapt each ban and choose its finish after the opponent’s fourth pick. A guarantee requires at least one legal opponent last pick and a pass against every legal opponent last pick for the chosen finish. Opponent ban choices also preserve at least one role-complete opponent pair.

| Requirement | Default book, of 9 | Default inventory, of 9 | Wider book, of 7 | Wider inventory, of 7 |
| --- | ---: | ---: | ---: | ---: |
| Jobs and a legal opposing last pick | 9 | 9 | 2 | 7 |
| Three checks | 9 | 9 | 2 | 6 |
| Three plus side disengage | 6 | 6 | 1 | 5 |
| Three plus no tagged opposing duelist on side | 5 | 6 | 0 | 3 |
| Three plus at least one opposed check in either tactic | 6 | 8 | 0 | 4 |
| Three plus both opposed checks in either tactic | 0 | 1 | 0 | 0 |

For river, the opposed checks are starts exceeding resets and reach exceeding anchors. For side, they are disengage matching engage and the absence of a tagged opposing duelist. The two wider abstentions are Team Liquid on June 13, game one (151), and LYON on September 19, game three (217). Both exceed the live ban-tree guard. Each setting freezes prior evidence at its original cutoff and uses the current game through turn 12. The reported counts are openings that met the modeled contract. [Locked exit protocol](EXIT_PROTOCOL.md) · [Original book audit](BOOK_AUDIT.md) · [Bundled evidence and provenance](../metis/open/NOTICE.md)

## June 13, game three

With default pools the original and repaired books each cover all 9,937 eligible terminal ban sets. With the wider Team Liquid pool, the original book has 844 unprotected failures among 26,539 eligible terminal ban sets. Xin Zhao is the one reserved ban covering all 844. Holding the two Cloud9 ban slots open to adaptive choices also secures the baseline, and the tested C14 reservation secures it after every legal S13. If Team Liquid has already banned Xin Zhao, C14 can adapt. The Renekton swap covers all 26,539 without reserving a slot. These terminal sets group equivalent ban effects and count each set once.

One modeled replay opens with Gnar, Naafiri, Wukong and Jax banned, followed by Team Liquid’s K’Sante fourth. The original book can secure only two checks, with Annie + Vi into Xin Zhao. If Cloud9 spends C14 on Xin Zhao instead of Naafiri, Annie + Vi can secure three. If Cloud9 keeps Naafiri and rehearses Pantheon + Renekton instead, that side finish secures three against Vi, Sejuani or Skarner last. All three checks come from Cloud9’s jobs and both opposed checks fail. With disengage mandatory, the repaired book has 2,784 unprotected failing sets in the wider pool and loses the adaptive guarantee as well. These are alternative draft actions generated from the frozen turn-12 position. [Related practice replay](REHEARSAL.md)

## A forcing policy after Annie

Team Liquid bans **Annie** at S13. At S15 it bans **Gnar** unless Cloud9 already banned Gnar at C14, in which case Team Liquid bans **Wukong**. If Wukong remains available, Team Liquid takes him fourth. Wukong removes the surviving river cards that depend on him. When Wukong is banned, the certificate supplies a supported fourth pick conditional on both Cloud9 bans. The standard pool uses Ambessa or Gragas, and the wider pools use Aatrox or Ambessa. For example, after Annie, Ambessa, Gnar and Gragas, Wukong fourth followed by Jax last defeats the surviving side assignments at the mandatory disengage check in the default pool. With both pools widened, Camille is a supported last pick on that branch and also defeats the newly admitted Pantheon + Vayne and Pantheon + Yorick side assignments.

| Pools | Cloud9 job cards | C14 classes | C14 × C16 policy leaves | S4 uses Wukong |
| --- | ---: | ---: | ---: | ---: |
| Default | 14 | 23 | 484 | 421 |
| Wider Team Liquid | 14 | 29 | 784 | 703 |
| Both wider | 20 | 34 | 1,089 | 993 |

The generated policy fixes S13, maps every C14 class to a legal S15, then maps every legal C16 class to S4 and each surviving role-and-job assignment to an S5 counter. It gives a supported S5 for the fourth pick even when Cloud9 has no surviving finish. An assignment with no legal opposing last pick is marked with a null counter. The default, wider and both-wider certificates use respectively 118, 112 and 107 neutral ban names. At each node the first unused neutral represents the whole class. Any distinct neutral can be substituted because none appears in a role-complete pair for either seat. The certificate generator directly enumerates role permutations and distinct side jobs. The regression reconstructs the role pools’ completions and tests every representative leaf against the draft prefix, earlier locks, all surviving Cloud9 assignments and every opposing role assignment for the prescribed last pick. An exact ban-mask run also exhausts the both-wider inventory of 20 job cards drawn from 173 Cloud9 pairs and 110 Team Liquid pairs.

This was a retrospective check on examples already examined by the team. The widening covers every earlier one-off with the same player-role gate. Additional manual approvals and revised kit tags are outside this pool comparison. Staff can rehearse the Renekton line with the same wave, vision, cooldowns and side across repeats. Start 45 seconds before dragon, then log Renekton’s crash and exit, Pantheon’s arrival and the opponent’s first contact with the four. If the four cannot disengage or the solo cannot get out, use the result to withhold the side finish under the exit requirement. The analysis supplies no observed matchup outcome.

## Reproduce

```sh
python3 -m metis.exit_test --output /tmp/metis-exit.json --witness /tmp/metis-exit-witness.json
python3 -m unittest discover -s tests -p test_exit.py -v
```

The first file records per-opening decisions, abstentions and the three June replays. The second contains the policy, neutral classes and all role-and-job assignments. Read each leaf’s `answers[*].last` array against the corresponding pair and mode’s `inventory[*].assignments` in order. Add `--witness-only` to skip the nine-book comparison when regenerating the policies.
