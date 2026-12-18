# What does one more pick buy?

**A conditional trade.** If Cloud9 can wait until Liquid locks its final champion to name a map plan, the staff may be able to spend its last ban on Josedeodo’s Pantheon. If they need to commit one pick earlier, ban Morgan’s K’Sante. If they doubt the assumptions below, keep the earlier commitment or reopen the draft.

**Try to break the opening.** The [test across all earlier bans](BAN_PRESSURE.md) exposes a pair of counters that defeats the Pantheon plan even with hindsight. It also finds a short alternative for taking Poppy off the board.

## Use the order Liquid has played

In [the public 2026 window](RELAY.md), Team Liquid selected second on 49 recorded maps. This counts the second draft seat, irrespective of physical map side. At turn 20 its pick went to top 26 times, support 10, mid 8, bot 3 and jungle 2. In nine drafts where the final two champions went to top and jungle, jungle came first eight times, including two games against Cloud9 on June 13. The other ordering happened against T1 on June 28. In game one Liquid's final ban was Poppy. In game two she was its final pick.

The earlier [Poppy exercise](LAST_CALL.md) leaves bot and jungle to the last two turns. That role pair occurs **zero** times here. Keep it as a stress test. For this exercise we keep Liquid's actual Ezreal third. Now it has already shown Neeko, Viktor and Ezreal. Top and jungle are the remaining roles in the stated pools.

These are retrospective counts. They do not say who declared a role during draft or whether the 2027 roster will repeat an order. Cloud9, for comparison, selected second on 45 maps and left top for last 15 times. No result or frequency weights the solver.

## Set the board

Use the recorded first ten actions and 20 series locks of Cloud9 vs Team Liquid on June 13, game three. Apply the [December roster projection](RELAY.md). Keep the [two tests](RELAY.md#exactly-what-the-program-guarantees) with two 2026 starts per player and role, permitting one additional jungle pick for Josedeodo’s single Poppy start. Give Jax and Ambessa initiation and both Xin Zhao and Poppy initiation and disengage. Credit K’Sante with disengage only. Allow a mid laner to clear and rotate in sequence. These choices are all challengeable.

| Turn | Choice used in the exercise | What happened in June |
| --- | --- | --- |
| 11 | Cloud9 picks Sejuani | Twisted Fate |
| 12 | Liquid picks Ezreal | Ezreal |
| 13 | Liquid bans Annie | Gnar |
| 14 | Cloud9 bans Gragas | Renekton |
| 15 | Liquid bans Kennen | Jayce |
| 16 | Cloud9 chooses | Jax |

The selected sequence is exploratory. It exposes a constraint, with no forecast of Liquid banning these champions. It is false that Cloud9 must wait from turn 12. For example, after Liquid bans Annie, Gragas and K’Sante are each legal first ban responses that can ensure a river call. Liquid changing its second ban from Kennen to Taliyah forces K’Sante at 16 under both clocks.

## Enumerate the bans

With the five choices at 11–15 fixed, the June champion pool leaves 137 legal Cloud9 bans. Cloud9 observes Liquid’s fourth, then locks two champions and their player assignments. Every opponent fourth must have a nonempty legal last-pick set after the response. Empty evidence cannot win a branch. Two deadlines differ in only one permission.

| Call deadline | Winning choices at 16 | What is guaranteed |
| --- | ---: | --- |
| Before Liquid’s last | 1 | K’Sante. For each fourth, one fixed instruction survives every last. |
| After Liquid’s last | 136 | Every ban except Taliyah. Each fourth has a fixed five and a prepared instruction per call. At least one call works for every observed last. |

This is freedom to redirect one existing ban. Many legal bans would be wasted. In the role sample Josedeodo has 13 Pantheon starts, 12 Xin Zhao, nine Naafiri and two Maokai. That is a reason to ask staff about Pantheon. It cannot establish that denying him is more valuable than removing K’Sante.

## The shortest answer after banning Pantheon

**Draft Jax and Taliyah. If Liquid takes Jax first, switch Jax to Ambessa.**

**If Liquid holds K’Sante, play side. Otherwise bring five.**

Liquid has 19 fourths. Before the Cloud9 pair, Liquid could take eight junglers with 11 top laners, in either order. There are 176 potential orders. When jungle comes first, Cloud9 itself locks Jax, removing him from each remaining top list. That leaves 168 supported orders under this policy. It covers 49 river-only orders, six side-only and 113 with both calls available. Read the last group as discretion. The short instruction sacrifices some flexibility for ease of recall.

| Liquid fourth | Why the call may depend on 20 |
| --- | --- |
| Maokai, Poppy or Xin Zhao | No fixed instruction on any five works. K’Sante last forces side. Gnar or Kled last forces river. |
| One of the other five junglers | The five can commit to river. The short rule may still call side into K’Sante. |
| Top | The short rule can be spoken at 17. No further information is needed. |

**Why two fives?** Against Poppy fourth the only complete late answers are Jax with Taliyah and Ambessa with Taliyah. If Cloud9 had only one of these five-player rehearsals, Liquid could take that top at 17. Two suffice. Other minimum menus exist. The application first minimizes the lineup count, then favors support for more fourths across those lineups and more orders with both calls available. A Jax-first presentation preference breaks leftover ties. No priority is a judgment that Jax wins his lane.

**Why K’Sante?** Test constant calls. Then test each possible champion’s presence at 17, at 20 or in either slot. Try both yes/no call assignments. Let the team pick the best legal lineup independently at every fourth. Exactly one test survives. With Poppy fourth, the two surviving lineups each need side against K’Sante and river against both Gnar and Kled. No question about one of those other names can separate the cases. Reversing Poppy and K’Sante still forces side. A test restricted to either numbered slot is insufficient. The uniqueness claim is limited to this family of questions.

**What if the coaches want to prepare before choosing any of the 136 bans?** The first available top among Jax, Ambessa and Gnar, always with Taliyah, implements the same question over 25,317 legal orders when the ban is included in the count. Three fives are necessary. Banning Ambessa and facing Poppy requires Jax. Banning Jax and facing Poppy requires Ambessa. Banning Jax and facing Ambessa removes both. A third assignment must be available. This count does not describe a sample of professional games.

## Try to defeat the claim

| Edit to the same board | Commit before last | Wait for last |
| --- | ---: | ---: |
| Poppy jungle only, wall start allowed | 1 | 136 |
| K’Sante can initiate as well as reset | 1 | 1 |
| K’Sante initiates instead of resetting | 137 | 137 |
| Morgan can also play Poppy top | 0 | 1 |
| Both K’Sante jobs and both Poppy roles | 0 | 0 |
| Taliyah spends Shove before the exit | 1 | 1 |
| Remove Taliyah's control of the fight area | 1 | 1 |
| Two different players must clear and rotate | 1 | 1 |

The per-spell assumptions can dominate every numerical claim. K’Sante is the objection to test first. [Riot’s June spell record](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/KSante.json) gives Q a pull after two stacks, W knockback and a stun outside All Out, and R displacement. The [champion page](https://www.leagueoflegends.com/en-us/champions/ksante/) describes taking a target across terrain. In separate scrims, can he reach the four while Jax pushes, and can he instead remove an entry when Jax comes to the river? He need not both engage and peel on one cooldown. Each demand comes from a different plan. The base classification can therefore be too friendly to Cloud9. If he can answer both, pay the K’Sante ban even with time to wait.

With both K’Sante jobs credited, K’Sante at 17 into any of Maokai, Poppy or Xin Zhao defeats both instructions across every possible finish after a Pantheon ban. If you believe he only initiates, the original rule can be wrong in the opposite direction. K’Sante fourth followed by Qiyana is river-only on Jax with Taliyah.

With Poppy available to Morgan as well, banning her is the only late repair. His evidence is three 2024 starts, none in the 2026 sample. Add both objections together and even replacing the earlier Gragas ban cannot rescue Annie plus Kennen. Liquid has lethal orders K’Sante → Maokai, Maokai → Poppy, K’Sante → Poppy and Gragas → Xin Zhao. In these directions no Cloud9 finish can deny the second member or survive the pair. Hitting all three edges of the first triangle needs two bans. The disjoint fourth edge needs a third. The direction matters since Cloud9 can deny a champion between picks.

Other reasonable objections include whether the solo matchup can actually crash a wave, whether the backline can cross with both exits ready, and whether K’Sante’s positioning permits simultaneous threats. Test on the intended patch. Decline to contest if either bot player cannot retreat. None of these scores estimates a fight outcome, an opponent belief or a win probability.

## Rebuild

```sh
python3 -m tools.roster_window /tmp/metis-public
python3 -m tools.last_seats /tmp/metis-public
python3 -m tools.verify_clock
METIS_RELEASE_SNAPSHOTS=/tmp/metis-public python3 -m unittest discover -s tests -p test_clock.py
python3 -m metis.relay_study --check --jobs 4
```

The [independent audit](../tools/verify_clock.py) enumerates complete role vectors, credits spells from the shared tag vocabulary, applies legal picks in order and checks both clocks. The [browser program](../metis/public/relay-clock.js) searches for short instructions from the available assignments and solves exact lineup coverage. The [second-seat projection](../tools/last_seats.py) matches the public team file against both teams’ final champions and the entire set of second-seat games. No private telemetry is used.
