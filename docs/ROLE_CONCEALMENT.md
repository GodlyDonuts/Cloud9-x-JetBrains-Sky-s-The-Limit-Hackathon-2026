# Can Cloud9 use the same trick?

The [Liquid Gragas study](COUNTER.md) gave the opponent one player assumption. Reverse the seats. Can Cloud9 show a fourth champion at turn 17 that becomes dangerous only if the opponent has to lock both of its next picks before learning the role?

**No positive case under these checks.** Across 35 Cloud9 second-selection openings in 23 series, just eight games have a complete five on both benches. Four let Cloud9 choose a fourth in multiple supported roles. All four are Ambessa. Two of those have any complete opposing pair.

| Game | Opposing pairs after Ambessa | Pairs with a map plan | Same plan covers both roles |
|---|---:|---:|---:|
| Apr 18 · Disguised G2 | 0 | — | Unknown |
| May 16 · Liquid G2 | 63 | 36 | 0 |
| May 23 · FlyQuest G3 | 0 | — | Unknown |
| Jun 7 · LYON G3 | 102 | 69 | 69 |

The last column counts pairs for which at least one single fixed plan works across both roles and every eligible remaining fifth. The plan may differ between pairs. **Zero is not enough to infer deception.** In May there is also no Liquid answer to either role when it is announced. In June every one of the 69 pairs with a map plan already has a common answer.

## Why the May failure mattered

Liquid had Karma, Caitlyn and Ryze. Cloud9 had Ashe, Seraphine and Annie. Before the series, Thanatos had started Ambessa top once in the local record. Blaber had started her jungle three times. With the recorded bans, either role can be stated up front. Into all 63 role-complete pairs there are even fifth champions that remain available and leave a Cloud9 plan while denying all Liquid plans.

| If Ambessa goes to | Same fifth available against all 63 | Earlier top and jungle pairing |
|---|---|---|
| Thanatos · top | Malphite or Nidalee | Malphite with Ambessa on March 1 |
| Blaber · jungle | Gwen, K’Sante or Rek’Sai | K’Sante with Ambessa on February 15 and April 25 |

The fifth is fixed here. In general the route check for this table can depend on the visible opposing pair. All five examples above use river. Ambessa is hypothetical. [The draft at 4:43](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=283s) shows both bans. [At 5:59](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=359s) Cloud9 has Nocturne, with Xin Zhao and Renekton on Liquid. [At 6:13](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=373s) Cloud9 has Sion. The [draft record](https://maisesports.com.br/en/teams/liquid/stats?aba=draft&serie=league-of-legends-lcs-spring-2026) also puts Liquid first despite Cloud9 being on blue.

## Negative controls

- **Change both bans.** Rewind every case to 14. Deleting names cannot create a new supported role. Only May and June qualify before those bans. Among the 10,731 possible unordered ban pairs leaving Ambessa up in May and 9,316 in June, 19,901 admit fixed answers to each separate role. Every such case already has a common answer. The remaining 146 cases all occur in May with Gnar removed. These are alternative drafts of the same two games.
- **Widen one role.** Add one absent role at a time for a champion satisfying the team threshold or already open in the three. Require an earlier league start in that role or our catalog listing. Skip additions unable to help either side form the required menus. None of the 387 Cloud9 and 64 opponent changes produces a fixed-plan advantage from hiding a role.
- **Change assumptions.** Let a single champion clear and rotate in sequence, require two prior team picks from both clubs or require one from both. None changes the negative result. The single-role tests and ban changes are separate. No inference about unsupported picks, unfamiliar earlier openings, other strategies, roster quality or other leagues follows.

## Exact check

Use [the wave rules](WAVE.md) with a two-pick team minimum on Cloud9, one on the opponent and one prior start by each projected player in role. Use whole earlier series and the previous lineup. Use the public actions through turn 16, excluding the last four. For each multi-role fourth, freeze the opponent’s role-complete pairs and the legal Cloud9 fifths by role. Clear unavailable fifths after the opponent pair. If any pair empties a role or no pair exists, withhold a concealment certificate.

1. With roles announced, require a fixed opposing pair and a single assigned plan for each role that survives every legal fifth in that role.
2. With the role hidden, ask whether one pair and plan survives across all those endings. A concealment effect requires the first check to pass and the second to fail.
3. To exclude secret play calls as a source of advantage, also allow the opponent to choose a plan after the fifth. A strong effect requires a single legal fifth in some role for each visible pair that defeats **all** plans on that pair. The report retains witnesses and separate checks for denying possible fifths.

Reproduce offline with `python3 -m metis.role_concealment --bans --explore`. Add `--full` for the pair, role and assignment witnesses. Distinct bans touching neither menu are grouped by identical effect and counted by their multiplicity. `python3 -m unittest discover -s tests -p test_role_concealment.py` includes synthetic positive, negative, exhaustion and adaptive-response cases.

The shared Gnar exclusion in May led to a separate [test of the two preceding bans](MAY.md).
