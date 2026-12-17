# Can one champion switch from necessary ban to necessary pick?

Retrospective diagnostic, 17 December 2026. This file fixes an exploratory enumeration before running it across all supported fourth picks and rule variants. We already found a candidate with the June 13 LCS game three board. Under sequential wave clearance, Jayce → Xin Zhao and Annie → Gragas leave very different jobs against Wukong. We inspected all 28 incoming optimal response sets and the three successful pairs against Wukong in each of those two arms. No historical prediction or statistical claim is being tested.

## The question at turn 14

For each distinct incoming ban effect, find every outgoing ban providing at least one legal answer to every modeled fourth, each answer fixed before any last pick. Exclude empty fourth-pick menus. Among these bans, first minimize the number of distinct unseen player-role pairs required across this arm, then the number of assigned duty plans. Keep all ties, including the full literal multiplicity of Other. The objectives are local to a revealed incoming ban. Global practice minimization before the ban is a different problem.

For a fixed opposing fourth X, classify an incoming ban as **ban Y** only when exactly one literal optimal response exists and that response bans Y. X must be supported after the bans. Classify a different incoming ban as **need Y** only if the same X is supported after *every* optimal response and every model-passing second-phase pair, even outside the minimum book, uses Y. An empty option never forces a champion. Requiring the whole set of passing plans prevents an arbitrary optimizer tie from creating a reversal.

Search all distinct X, Y, and incoming effect pairs at the same position. Keep one record per X, Y with **all** qualifying arms, without counting them as independent observations. Report numbers of distinct effects and of concrete incoming names. Include obstructions and the two arms even if a staff rule breaks the reversal.

## Adverse checks

Repeat across all variants in the earlier [wave study](WAVE.md). Compare with the objective of covering all fourth picks without any preference among bans, and with minimizing the number of duty plans first, then new role pairs. Retain failed and reduced menus. For the motivating example, separately run the direct closing-pair enumeration from [The fourth partner](PARTNERS.md). Compare every legal last against its assigned tools. A champion can be required in a working answer without making the answer playable in a scrim.
