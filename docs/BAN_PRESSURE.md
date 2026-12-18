# If Liquid bans two mids

**The strongest reply costs Liquid none of its eligible finishes.** On the [Sejuani–Ezreal board](DECISION_CLOCK.md), Viktor is already in. Neither Annie nor Taliyah appears in Liquid’s remaining role assignments. Both can still be banned. After Annie at 13 and Gragas at 14, replacing the Kennen ban at 15 with Taliyah forces Cloud9 off Pantheon. This works even if we let Cloud9 see both opposing bans before choosing its own.

[Play it](http://127.0.0.1:8765/#relay/pressure). **Try Taliyah**. **See the failure**. Liquid can pick K’Sante fourth and Maokai or Poppy last. Both calls then fail for every supported Cloud9 finish. Go back to **Attack the bans** and take K’Sante away. The other order, Taliyah before Annie, also stops the Pantheon target.

The model uses the [public role window](RELAY.md) for a counterfactual draft. It makes no forecast of actual bans or wins. The exercise begins with the recorded June 13 game-three series locks and first ten turns. The new rosters and role histories were known well after June. Fix Cloud9 Sejuani at 11 and Liquid Ezreal at 12. Compare two deadlines while keeping the champions and player assignments fixed. In **Before last**, Cloud9 has to decide on a river fight or side pressure after Liquid’s fourth. In **After last**, that call alone may wait for the fifth.

## How selected was the opening?

Of the 140 names available before 13, thirty occur in at least one role-complete finish. Nine are unique to Cloud9, thirteen to Liquid and eight shared. The other 110 can occupy a ban without changing the available finishes. Many of the 137 legal fourth bans would waste a turn.

| Experiment | Ordered cases | What changed |
| --- | ---: | --- |
| Any three distinct bans at 13–15 | 2,685,480 | Waiting increases the number of covered bans at 16 in 110,952 cases. |
| One ban before, 136 after | 792 | Each contains Annie, Gragas and one other name in some order. |
| Already committed to Annie, Gragas | 138 | 132 replies reproduce the jump. The exceptions are Ambessa, Jax, K’Sante, Maokai, Poppy and Taliyah. |

This is an exhaustive count under the assumptions. A uniformly sampled legal ban is a poor model of a professional team. Treat the 1-to-136 example as an illustration of the timing mechanism. A better staff question is whether delaying enables a **specific denial**.

## Can we keep Pantheon for the last ban?

We condition on Pantheon remaining available. For each of Liquid’s 139 eligible first bans, can Cloud9 choose a different ban at 14 so that **every** legal target-preserving Liquid reply at 15 still allows Pantheon at 16? This is an adversarial test. It does not weight an action by its historical frequency.

| Assumptions | Before last | After last |
| --- | ---: | ---: |
| Poppy jungle with a pin, K’Sante can peel | 4 | 137 |
| Also allow Poppy top | 2 | 3 |
| Instead allow K’Sante to initiate and peel | 4 | 4 |
| Both objections | 2 | 2 |

In the first row the four early openings are Gragas, K’Sante, Maokai and Poppy. A concrete later policy is to ban Gragas at 14, or K’Sante if Liquid already banned Gragas. It covers all target-preserving histories except the two orders of Annie and Taliyah. Neither order permits Pantheon at 16 under any intervening ban, even with hindsight. If Liquid bans Annie first, we can still plan the Pantheon denial against the other replies after Gragas. We cannot guarantee it from that point.

## Can we guarantee Poppy is out?

Now accept a ban by either team at either turn. Require a viable last ban even when the target has already been removed. There are 140 possible first bans. For any *one* deterministic Cloud9 turn-14 policy, there are 140 × 138 = 19,320 reachable Liquid histories, since two different names are already gone before 15.

On the first two models, banning Poppy by 16 is achievable against 137 first bans before the reveal and all 140 after it. With Poppy top permitted she is the only Liquid-supported champion with a complete denial rule at the later deadline.

1. At 14 take Poppy. If she is gone, take Gragas.
2. At 16 take the first available of Gragas and Maokai. **Reverse the order if Taliyah is banned.** If both are gone any remaining ban works, including Pantheon.
3. Choose a lineup and roles after Liquid’s fourth. Only the decision between the two prepared calls may wait until 20.

The browser searches over pairs of Liquid-supported priorities after fixing step one. It first tests a fixed order, then both orientations of a one-name test on the first three bans. The only reversal in this family that passes uses Taliyah. Earlier choices other than step one can yield different rules.

| Priority after step one | Histories covered in each of the first two models | Misses |
| --- | ---: | --- |
| Gragas then Maokai | 19,318 | Annie with Taliyah, either order |
| Maokai then Gragas | 19,316 | Annie with Kennen or Sylas, either order |
| Change priority on Taliyah | 19,320 | None |

Use Pantheon as the common third choice for this comparison. In all six failures both Gragas and Maokai remain available. One set of failures requires Gragas and the other requires Maokai. No extension or reordering of a fixed list can satisfy both.

## The question to settle before playing

After Liquid bans Annie, give up **all** target requirements and allow the later call. Which turn-14 bans preserve an answer against every turn 15?

| Assessment | Eligible Cloud9 bans |
| --- | --- |
| Base | Gragas, K’Sante, Maokai, Poppy |
| Add Poppy top only | Poppy |
| Add K’Sante initiation only, retaining his peel | Gragas, K’Sante |
| Both | None |

The middle rows already have no common action. Uncertainty about which objection applies is enough to lose the guarantee. If staff cannot settle which model to trust, reconsider the third pick. In the third and fourth rows waiting adds **zero** choices over all 2,685,480 sequences. Giving K’Sante initiation in a split and peel in a river fight is plausible, since the scenarios are separate. Neither the pin nor the disengage is physically assured. The [April film](THE_CROSSING.md) gives the bot lane a test to run.

## Reproduction

The [browser](../metis/public/relay-pressure.js) restores the pre-ban role pairs, groups assignments by the entire five and tests every possible final ban. The [independent checker](../tools/verify_pressure.py) builds its own complete role vectors, enumerates the available job assignments and checks the resulting masks against the Python draft solver. A failed river and a failed side call can be intersected only on the same five. Neither an empty opponent finish nor an empty remaining draft passes.

For a three-ban set with k distinct names in the 30 relevant champions, there are 6 × C(110, 3 − k) literal orders for that particular set. The browser solves 1 + 30 + 435 + 4,060 = 4,526 sets. It restores the identities of unused bans when selecting actions. Turn 14 is chosen before turn 15. The comparison against a coach who knows both bans is explicitly separate.

```sh
python3 -m tools.verify_pressure
python3 -m unittest discover -s tests -p test_pressure.py
# Optional, with a recent Node installation
python3 -m tools.verify_pressure --client --all
```

The last command checks 47,776 distinct sets in eleven variants against the browser implementation at both deadlines. The comparison of fixed and adaptive priorities replays all 19,320 histories directly in both languages. The clock and these tests share public spell labels. Agreement checks the algorithms and chronology. Staff still need to test the labels.
