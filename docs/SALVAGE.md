# A jungle pick from the archive

**Check Gragas with Blaber before committing practice time.** This is a staff exception to the local pool. It is worth testing if both Jax and Ambessa can start against the four and the team still wants a side plan after the hypothetical Annie ban. Those assumptions close [the original line](SCRIPTS.md). Do not infer that Cloud9 trained this pick or could execute it in 2026.

## Why this role

The 43 earlier Cloud9 games in the local window include **zero** starts by Blaber on Gragas. The earlier LCS records used by this test contain **zero** jungle Gragas starts across the league. A subsequent, separate check of older public sources confirms Blaber played Gragas in two LCS Spring 2023 games with opposite outcomes. See [EG vs Cloud9](https://gol.gg/game/stats/47129/page-game/), [the broadcast](https://www.youtube.com/watch?v=jEd9P8myNjQ), [CLG vs Cloud9](https://gol.gg/game/stats/47609/page-game/) and [his Spring match list](https://gol.gg/players/player-matchlist/1634/season-ALL/split-ALL/tournament-LCS%20Spring%202023/). We checked those games **after finding the option**. They never alter historical counts. Old professional experience makes the role a question for the player. It establishes nothing about pathing, current form or patch 26.11.

## The exception and its failure

Under the two top-lane credits, allow that one role. **Ban Jax.** It is the only covering choice among the 137 patch-available bans after Annie. All 18 modeled Liquid fourths have a reply. On Wukong fourth, the only passing finish is Ambessa top and Gragas jungle. Taking Ambessa denies Liquid that start. Taking Gragas denies the other. Cloud9 has Lulu and Gragas to help the four exit against Neeko and Wukong. Liquid can still finish Camille, Jayce, K’Sante, Shen, Sylas or Yorick.

- Withdraw only Cloud9’s Gragas reset credit. All six answers fail the exit test. Wukong is the only fourth pick now without a response after the Jax ban. No Cloud9 ban covers everything.
- Withdraw the start credit from both teams’ Gragas instead. Even without the staff exception, Jax is now a covering ban. Cloud9 can take Ambessa with Xin Zhao. Gragas is a legal Liquid last pick but adds no start under this assumption.
- Leave Ambessa off and keep Jax on as engage. Grant jungle Gragas with reset credit. Three pairs hold against Wukong. The one-pair result requires both top-lane engage assumptions.

This is a count of tagged jobs. Range, cooldowns, displacement direction, prior damage, lane economy and the viability of the jungle clear can invalidate it. Check the jungle route and availability of the ultimate first. If approved, fix the enemy last pick and compare the two wave assignments. Abandon the plan if Gragas must spend the exit tool on the way in.

## Search before selecting the example

The [solver](../metis/salvage.py) fixes the opposing pools. It tries each new Cloud9 player-role permission and every two-permission set among 81 free champions previously picked or banned in the LCS evidence. It keeps an effect bit for each concrete Cloud9 ban and Liquid fourth. A fixed finish covers that bit only if it can withstand every remaining last pick and some last pick remains. A lineup can require at most two new role grants because the original three picks already have fixed pool eligibility. Union the qualifying combinations and compare with the full required set. The test suite also rebuilds full draft matrices for selected interventions.

Under both engage credits, with TF clearing then rotating, the row populations overlap. A successful set supplies at least one covering final ban. The final row deliberately includes off-role assignments and serves only as a stress test.

| Eligible additions | Single grants | Successful singles | Two grants | Successful doubles |
|---|---:|---:|---:|---:|
| Start by this Cloud9 player in role | 12 | 0 | 66 | 0 |
| Start in role somewhere in the local league | 76 | 4 | 2,850 | 294 |
| Listed champion positions | 80 | 5 | 3,160 | 385 |
| Every position for every candidate | 382 | 13 | 72,771 | 4,875 |

Even granting all 12 observed-player additions together fails. Every successful double contains a successful single. Of the five catalog singles, jungle Diana, jungle Qiyana and top Kennen each allow 136 covering bans. Mid Lissandra allows 135. **Each of those four results falls to zero if either the champion’s start credit or its zoning credit is withdrawn.** The selected Gragas example is a narrow, historically checkable way to preserve the side plan. It does not maximize the number of covering bans. The archive search is exploratory with no correction for selection. A strategy that passes this search has no measured victory advantage.

## Reproduce locally

```sh
python3 -m metis.salvage --rule both_top_starts
python3 -m metis.salvage --allow Jungle Gragas --ban Jax
python3 -m metis.salvage --allow Jungle Gragas --ban Jax --probe Wukong --withdraw Gragas reset
python3 -m metis.salvage --ban Jax --withdraw Gragas start --enemy-withdraw Gragas start
python3 -m unittest discover -s tests -p 'test_salvage.py'
```

The live comparison runs both timings for the same roster, solo player, opponents, tags and final picks. The coaching notebook can accept only a matched comparison. [Public sources](../metis/open/NOTICE.md) and [role filters](WAVE.md) apply.
