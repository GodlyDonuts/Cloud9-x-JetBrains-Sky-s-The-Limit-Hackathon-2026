# MĒTIS — The fifth pair

**One overlooked game changes what Cloud9 needs to practice. Play the opponent, break the draft, and take the repair into a scrim.**

## The problem

A coach can prepare four top and jungle pairs this week. Is that enough for game three? What single piece of scouting would change the answer?

We took the first ten turns of Cloud9’s June 13 lower final against Team Liquid, kept all twenty Fearless lockouts, and brought the announced 2027 rosters to that board. Cloud9 changes turn 11 to Annie. The coaches have to commit to a practice list before Liquid acts. They can choose a pair after Liquid’s fourth pick, while its final pick is still hidden.

## What we found

With a two-start role filter and documented exceptions, six sets of four cover the modeled river plan. Each relies on Blaber getting Skarner. Liquid’s jungler had a single Skarner start in our 2026 sample. His bot lane that day was Yeon and CoreJJ, the two people Cloud9 can now ask about it.

Allow that one start and every set of four fails. Liquid can take Skarner. Banning him for Cloud9 removes the same answer. If four is a hard limit, Blaber’s one Lillia start creates a way out only if she can initiate independently. Both one-game exceptions are available to challenge.

## What a coach can do

Start with **Take Gnar**, follow the evidence and try to rescue the original four. In **Swap pair**, the 40 additions from the film use two new champions each. The current build finds five more by reusing Kennen. Try banning him instead of K’Sante while Annie can only follow. All 45 additions fail on that line, even though 13 pairs outside the list could cover it in isolation. Reorder the draft and inspect which specific pick or ban removes each row.

The search selected Jayce and Wukong without using game results. Two teams had already played the exact five into Viktor. Both led at fifteen minutes. The team with the richer Yunara lost. Its Annie and Wukong were a combined 1,137 gold behind their opposing roles. Two different games cannot establish why one was lost. They suggest a test a coach can run.

On the Rift, alternate Annie first and Wukong first. Keep waves, resources and vision fixed within each pair of trials. Require a visible defensive response and safe entry for Yunara in both orders. Repeat with the starters behind. The coach can remove Annie’s independent initiation, record outcomes and export the trial sheet. No actual scrim outcomes are included.

## Method

We join public drafts, champion roles and player starts. We screen candidate sets with constructive counterexamples, then test the survivors against ordered opponent picks. The initial board has 126 eligible assignments and 10,009,125 possible sets of four. A dynamic program builds five-pair alternatives, prioritizing the assignments staff already prepared. A separate Python implementation checks the browser search. Tactical coverage is conditional on the stated ability assignments. It gives no probability of winning.

The comparison of prior games uses 9,501 validated maps from the 2026 public sample, with the co-start counts restricted to 5,528 maps before June 13 UTC. The roster rehearsal uses information available later. This is a retrospective preparation exercise. [Method and limitations](FIFTH.md) · [Data and art credits](../metis/open/NOTICE.md)

## Independent checks

[Watch the 2:57 demonstration](https://www.youtube.com/watch?v=V49lAx-C-4w) or follow the [interactive route](DEMO.md). The [JetBrains case study](WORKFLOW.md) records the independent Kotlin replay, the PyCharm profiler comparison and the regression for a depleted opponent pool. The revised checker made 11,340 matchup evaluations in place of 455,648 across the same 502,320 histories.

In a [separate retrospective](CHALLENGE.md), the model had up to two guesses at turn 17 to name the last pick. It hit 253 times in 745 LCK Challengers and NACL drafts. The best of four registered baselines hit 183. All 492 misses count, including 20 drafts with no call.

## Testing

Open the single-file **METIS.html** in a current desktop browser, or extract the source and run `python3 run.py`. Both run locally without a login or a key. The source edition adds the series room, earlier scouting studies and independent checks.
