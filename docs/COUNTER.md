# Give Liquid one exception

**Before scheduling the Gragas repair, ask whether Josedeodo can still jungle it.** If so, the same champion that rescued the draft for Cloud9 can close it for Liquid. This is an exploratory role test of the June 13 game-three prefix, not an observed draft or a prediction.

Open [the Gragas decision](http://127.0.0.1:8765/#wave/flex). Take either pair. Compare **Top**, **Hidden** and **Jungle**. Choose **Challenge a spell** and remove engage. Try switching plans with Ambessa and Wukong and inspect the last-pick table. **Top Kennen** tests a separate exception. Download the current test from **Scout brief**. Back returns to the original role repair.

## Apply the same standard to both players

The [first repair](SALVAGE.md) admits a role with no recent local starts for Blaber. Older matches supplied a reason to ask him. Run the same screen on Liquid. Keep each permission fixed through the entire draft tree, including all 137 legal Cloud9 bans after Annie.

- **Gragas jungle.** Josedeodo played it with FlyQuest on June 25, 2021, in a loss to TSM. [Match](https://gol.gg/game/stats/32260/page-game/) · [Broadcast](https://www.youtube.com/watch?v=XqeWqU6S-Rk) · [Post-match record](https://www.reddit.com/r/leagueoflegends/comments/o82dz9). There are no starts for him in the local sample, while Morgan had two starts top against Disguised and LYON in May. This adds a role to a champion already in the draft.
- **Kennen top.** Morgan has no Kennen starts among [101 recorded LCK games in 2025](MORGAN_DATA.md) or the local 2026 window. He did play it for BRION in LCK Summer 2024 against [NS](https://gol.gg/game/stats/60056/page-game/), [T1](https://gol.gg/game/stats/61770/page-game/) and [Dplus KIA](https://gol.gg/game/stats/62069/page-game/). [Player list](https://gol.gg/players/player-matchlist/2545/season-ALL/split-ALL/tournament-LCK%20Summer%202024/). All three were losses. This adds an available champion.

We checked these older records after finding the threats. They supply provenance for role hypotheses only. Neither claim tells us what the team practiced, would lock or could execute in June 2026. The tests add **one** role per side, not both Liquid permissions together.

## What one unrevealed role buys

Assume Annie and Jax are banned on turns 15 and 16. Allow Blaber jungle Gragas and count Jax and Ambessa as ways to force a fight. Give Liquid the **same Gragas permission**. At turn 17, Liquid takes Gragas. Which role is it? The first two rows impose advance knowledge. Only the last row lets Liquid choose its role after seeing Cloud9's pair.

| Information at turns 18–19 | Legal Liquid closing names before denials | Cloud9 pairs that can commit one plan |
|---|---:|---|
| Morgan top | 10 | River with Wukong plus Malphite, Galio or Ambessa |
| Josedeodo jungle | 7 | Side pressure with Ambessa and Xin Zhao |
| Either role | 17 | None |

There are 69 Cloud9 pairs that fill the roles, 25 with an admitted map plan and 26 distinct pair and tool combinations. No legal pair can exhaust a role’s remaining last picks. Liquid needs only two names to defeat all 69 pairs. **Pick K’Sante if Cloud9 takes Wukong with Malphite, Galio or Ambessa. Pick Naafiri otherwise.** In the first branch Gragas goes jungle. In the second he goes top. Skarner can replace Naafiri. Those are the only two minimum menus. Josedeodo had four local Naafiri starts and one on Skarner. Morgan had one K’Sante start.

- Against Malphite and Wukong, Gragas and K’Sante give Liquid two resets and two frontliners. Both counts match Cloud9's two starts and two dive threats. The river check requires at least one strict advantage.
- Against Ambessa and Xin Zhao, Gragas, Neeko and Naafiri supply three starts against two peel tools, Lulu and Xin Zhao.
- Ambessa with Wukong can play two different map plans. K’Sante stops both. The common response matters because Liquid can see the champions but cannot read a private play call.

Switching to Yunara’s clear preserves the result. With Ambessa's engage credit off, the known-role counts change to two and three. The hidden-role count stays zero. For each of the 137 legal Cloud9 bans there exists a Liquid fourth and a last pick for every visible pair that defeats all the pair's plans. The two-name minimum above is specific to the Jax ban.

## The assumption that breaks it

Remove a **Liquid** Gragas job without changing Cloud9’s cards. Removing his start credit restores three side answers to the hidden flex. Removing either his reset or his frontline credit instead restores the river plans. In each case Jax becomes a covering ban again. Under the start veto and both top credits, Ambessa and Wukong admit an additional conditional call. The same five players and roles can wait for the last pick. Group for river against 14 replies. Against K’Sante, play side instead. No single job assignment holds across all 15.

As a separate test grant Morgan Kennen instead of giving Josedeodo Gragas. Liquid can take Wukong fourth and fix Kennen last without seeing the Cloud9 pair. All 69 role-complete pairs leave him available. All 23 map plans fail under the two top-lane credits. Withdraw Kennen’s start credit and Ambessa with Gragas returns. Actual Flash, flank access, ultimate timings and vision require review.

## Search breadth and falsification

After the Jax ban, test every missing Liquid role among the following pools. Each comparison keeps Blaber’s grant. The fixed two-line menu uses Ambessa and Gragas into Wukong, Malphite and Wukong otherwise. An all-plan failure means at least one fourth defeats every fixed Cloud9 plan. The tier counts overlap.

| Single-role tests | Tried | Defeat that menu | Defeat every fixed response |
|---|---:|---:|---:|
| Extra role supported by an earlier Liquid starter game | 0 | 0 | 0 |
| Role seen anywhere in the earlier LCS sample | 61 | 7 | 6 |
| Listed role, champion seen in an earlier local draft | 66 | 5 | 5 |
| Listed role, any available patch champion | 122 | 8 | 8 |

All six league-role failures reuse a fourth pick already admitted before the grant. A new fourth, Malphite jungle, steals the fixed menu’s Malphite but leaves alternatives. This is a sensitivity screen. There is no statistical confidence claim.

The [visible-pair solver](../metis/response_test.py) intersects counters over all plans sharing a pair before it selects a last pick. The separate [role audit](../metis/opposing_grant.py) replays concrete draft choices and can expand all 137 ban trees. Tests compare both solvers with direct role permutations and the original wave solver.

```sh
python3 -m metis.opposing_grant --allow Jungle Gragas --fourth Gragas
python3 -m metis.opposing_grant --allow Top Kennen --sweep-bans
python3 -m metis.opposing_grant --allow Jungle Gragas --fourth Gragas --enemy-withdraw Gragas start
python3 -m unittest discover -s tests -p 'test_opposing_grant.py'
python3 -m unittest discover -s tests -p 'test_response_test.py'
```

## Reverse the seats

[Can Cloud9 use the same trick?](ROLE_CONCEALMENT.md) The other 35 LCS drafts produce no qualifying advantage from hiding a role. The two informative Ambessa cases fail for opposite reasons.
