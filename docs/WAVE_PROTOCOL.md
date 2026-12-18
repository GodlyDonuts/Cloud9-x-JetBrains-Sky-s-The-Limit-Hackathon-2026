# What can one wave change?

This is a retrospective engineering study selected after inspection. We already saw the June 13 G3 result from the original playbook engine in exploratory runs. The new solver must check every legal role assignment, keep all ways to assign jobs, and certify any uniqueness claims independently. No prediction, game outcome, prevalence or significance claim is intended.

## Window and target

Freeze a Cloud9 first-selection game after the first 14 actions. Opposing ban 15, Cloud9 ban 16, opposing fourth pick 17, Cloud9 pair 18–19 and opposing last pick 20 remain. Use the same role gates as the wider opponent stress test. One prior start in role for each assumed player, at least two earlier team picks for Cloud9 and one for the opponent on unseen champions. Keep series locks, exclude later games from scouting, freeze holdout rosters on September 1. Ban names absent from every feasible pair are interchangeable. Do not count names from later game versions as individually legal on the historical patch.

A job-complete answer must also handle an explicit enemy condition. The sum of points is insufficient.

- River needs two tagged engage tools, a zoning tool and either more starts than enemy resets or more reach than the opposing anchors.
- Side needs a top or mid solo threat, a wave holder and a rotator among the other four. Those four must supply at least one tagged reset per tagged opposing start. Do not assume the solo laner rejoins. This is a conservative test of counts. Cooldown, range, execution and whether a specific engage can be peeled remain unverified.
- For each fourth pick, choose a plan before the last pick. Keep only plans with a legal enemy last pick remaining and passing every such last pick. Also keep rejected plans and a legal witness where one exists. A ban that empties all enemy legal lineups cannot certify a win. An answer may vary with the opposing fourth pick. Never allow the solver to see a later choice in order to select an earlier one.

Compare the default simultaneous wave and rotation jobs with three changes in isolation. First relax Cloud9’s team gate to one prior pick, keeping simultaneous duties. Then restore its default gate and allow the same player to finish the wave before rotating. Separately let Yunara provide wave clear, keeping simultaneous duties. In the June case also remove Xin Zhao’s reset credit, remove Gragas’s start credit, count Viktor as an additional start, require two earlier games by each player in role, restore the two-pick opposing threshold and veto an opposing side threat. Report contrary evidence.

## Checks

1. Enumerate both ban stages in each branch. Report every opposing ban that leaves no Cloud9 ban covering all modeled fourth picks. In the inspected Annie case report every covering final ban. Check Wukong as a response and each remaining Cloud9 assignment, including sample counts for both closers.
2. Check all of these decisions against the turn-12 bitset solver restricted to the recorded first two bans. Explain discrepancies rather than changing the reference. Independently validate complete terminal coverage and decisive counterexamples including ban and pick ordering, role collisions and flex assignments.
3. Run on all 43 Cloud9 first-seat openings. Keep all exclusions. Summarize how often the guarantee changes under the three interventions and count windows where the two timing variants agree. Do not tune the rules against these counts. No held-out performance claim.
4. Build a matched scrim experiment. Keep draft, vision, side, cooldowns, opponent initiation and wave fixed. Vary whether the carry holds the wave or the rotator clears it first. Require measured arrival, first enemy contact, wave completion and an escape assessment. No invented measurements or inferred probability of success.
