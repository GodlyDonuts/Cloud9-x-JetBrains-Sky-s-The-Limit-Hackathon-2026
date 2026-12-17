# The fourth partner

Open [The fourth partner](http://127.0.0.1:8765/#last). Choose a portrait to inspect a missing partner. Use **See the evidence** to compare starts, read the two similar openings and check all four games in the prior series. Make a call and lock it. The recorded result comes from a separate request. **Ban Shen** tests the swap without changing turns 17–19. Try Gragas or any other legal swap. **Reset** clears the call.

At turn 16, [Draft partners](http://127.0.0.1:8765/#partners) takes the actual bans, lets both teams change their final picks and leads with the witnessed two-partner denial if available. Every mark in the strip selects a legal pair. The dots indicate co-starts in at least one assignment. The blue marks indicate that some assignment works. Use **Pass with prior pair** to require both in the same assignment. **Require same seat** changes which Liquid partners qualify. It changes neither prior Cloud9 starts nor tactical credits.

You can also enter from a ban switch using **Examine fourth picks**, after testing a fourth pick in [Match study](WAVE.md) or at actions 16–17 in [Series room](SERIES.md). Those paths retain their own choices. Try the [pair preparation search](HINGE.md) for a different question. Can an earlier ban keep an entire book of previously played answers?

## A question about the last pick

Freeze Team Liquid’s LCS evidence before [June 13, game three](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=302s). Read only actions 1–19. Liquid just showed Naafiri and Cloud9 locked Sejuani and Ambessa. Who goes top with Naafiri?

There are four previous Josedeodo jungle Naafiri starts with Morgan. The top champions were Sion, Renekton and Ornn twice. Cloud9 took Sion in game one. Liquid took Ornn in game two. Cloud9 banned Renekton in game three. All three are gone **before** Liquid takes Naafiri. All four earlier Naafiri picks came in the first pick phase. Nothing here tells us which new partner Liquid has practiced.

Filter to the last reported starters before the series. Require one earlier start in role and one team pick for Liquid, two team picks for a new Cloud9 champion. Retain complete assignments in the presence of role swaps. Six tops remain. Tightening the team minimum to two leaves only Gragas and Shen. In the 17 earlier games Liquid drafted second, Shen was available for their very last pick 13 times. Two shared locks and two earlier actions removed him in the other games. Both of Morgan’s starts on Shen came at that very last turn, with Lee Sin and Nocturne. This is a descriptive opportunity count across *all* unresolved roles, including games where top was already filled.

Liquid had also just banned Shen three games in succession against FlyQuest. Verify [game two](https://www.youtube.com/watch?v=hErVp3fXIEc&t=3301s), [game three](https://www.youtube.com/watch?v=hErVp3fXIEc&t=5475s) and [game four](https://www.youtube.com/watch?v=hErVp3fXIEc&t=7544s). Only the last of those games shared the Twisted Fate and Lulu opening. FlyQuest opened with Kog’Maw in place of Yunara. Liquid had already taken Naafiri before its own Shen ban. Different third picks, champions still available and opponents prevent a causal interpretation.

[Reveal the answer](https://www.youtube.com/watch?v=SO-B2H9Pko4&t=337s). The public record has Shen. The hypothesis came from inspecting this series. A separate response for the last pick lets a new user make a blind call. It does not turn the discovery into a historical prediction.

**Would you replace the Jax ban?** Hold actions 17–19 fixed. Swapping Shen in releases Jax, who has three earlier Morgan starts including two last picks. The slate still has six names. There are 135 replacements including the original given this constraint. Rewind to action 16 and allow all later choices to change and there are 138 legal choices including the original. The difference matters.

## Can we pick both of their tops?

The [protocol](PARTNER_PROTOCOL.md) was recorded after finding the Wukong example and before counting the broader population. Run `python3 -m metis.partners`. The base gate admits 15 of 43 openings, 11 of 23 series. The other 28 drafts have no simultaneous completion in these pools. A branch is a fourth pick in one such opening.

| Evidence | Branches | Two open partners | C9 can take both | Played together in these roles | Also holds one tactic |
| --- | ---: | ---: | ---: | ---: | ---: |
| Base | 309 | 56 | 1 | 1 | 0 |
| Base, partner evidence from second selection only | 309 | 34 | 0 | 0 | 0 |
| Base, actual fourth picks only | 15 | 3 | 0 | 0 | 0 |
| Two team picks each | 182 | 52 | 0 | 0 | 0 |
| One team pick each | 309 | 56 | 2 | 1 | 0 |

The one witnessed branch is a **hypothetical Wukong** fourth pick in this same draft. All three earlier Wukong games were from first selection. The partners were [Ambessa](https://gol.gg/game/stats/74168/page-game/), [Renekton](https://gol.gg/game/stats/74852/page-game/) and [K’Sante](https://gol.gg/game/stats/79159/page-game/). Renekton is banned. Thanatos can take K’Sante and Blaber can jungle Ambessa. They did so on [February 15](https://gol.gg/game/stats/74238/page-game/) and [April 25](https://gol.gg/game/stats/77017/page-game/). This is the only one of 67 pairs to take both. Five alternatives for Liquid remain. All five break this particular side assignment. Lulu alone must stop at least Neeko and Wukong while K’Sante is away.

Change the last two bans to Annie and Gragas in [the timing study](WAVE.md). One of 60 pairs still takes both. All six remaining answers break the assignment. Three passing pairs with Xin Zhao have no joint starts in the assigned roles. Each leaves at least one familiar Liquid partner. Let Ambessa start a fight and only one pair passes. Credit Jax and none pass. A player can be familiar in a role while the closing pair is new.

`tests/test_partners.py` reconstructs legal roles via permutations. `tests/test_last_pick.py` poisons turn 20, checks all 135 controlled bans, and reconstructs availability from the earlier game records at both gates across 43 cases. See [public sources](../metis/open/NOTICE.md) and [eligibility](OPPORTUNITY.md). Pair overlap says nothing about unseen practice or intent.
