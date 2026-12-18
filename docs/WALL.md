# Our wall, their pin

**Scrim question** — Will the wall that cuts off a chase also give Poppy a way to stun Yeon or CoreJJ? Visit [the wall test](http://127.0.0.1:8765/#relay/wall) directly or take Poppy fourth and K’Sante last against the Pantheon ban in the [clock exercise](DECISION_CLOCK.md). On **The Rift**, choose **Test the wall**.

This is a synthetic position on flat ground. It takes the champions and players from the draft. No position, distance or attack was inferred from [the April game](THE_CROSSING.md). That game did not include Taliyah.

## A rehearsal with two controls

1. Start with a level wall. **Spot Poppy** puts her at the center. Both paths clear, with 53.0 units spare on Yeon. Restore uncertainty of 70 units. One legal starting point at approximately (1171.74, 464.04) reaches the band after 371.54 units of push. CoreJJ still has 45.2 to spare against his worst push.
2. Under **Read the geometry**, try **exact aim**. At −4.9° Yeon has 25.08 units. Missing by 2° can leave only 10.29. The main button instead aims −9°. Now both keep at least 40.37 even with the 2° error.
3. Try **±250**. The wall alone cannot solve this position anywhere in the opening. Move the duo 50 units up and −12.5° can just clear the 25-unit target at exact aim. To include the same 2° error in either direction, the first feasible 25-unit step is 75. Aim −11°. Worst clearance including aim error is 33.93.
4. Change the contact band, point the brass arm or use the arrow keys. Choose a player under the plate to see their own worst attack. **Plan practice** preserves the settings for a relevant block. The journal is local to the tab and includes a separate client test.

These inputs are round numbers chosen to teach a failure. The practical cue is to ask for both paths before casting. The degree values are reproducible marks on this plate, with no implied positioning accuracy on stage.

## What is known

- Riot's [16.11.1 Heroic Charge](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Poppy.json) gives the wall stun condition and 475 nominal cast range. The [Poppy reference](https://wiki.leagueoflegends.com/en-us/Poppy) describes up to 400 units of carry. We use a 475-unit center distance, a simplification of edge targeting.
- [Weaver’s Wall](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Taliyah.json) reaches 2,500 units at rank one. A [Poppy specialist](https://www.mobafire.com/league-of-legends/build/26-21-the-poppy-support-encyclopedia-eleven-years-of-knowledge-613177) and an [earlier Taliyah guide](https://www.mobafire.com/league-of-legends/build/taliyah-primer-ultimate-guide-to-taliyah-mid-550410) support the interaction across teams. No patch-matched hostile-wall test has been recorded here.
- The community [unit size reference](https://wiki.leagueoflegends.com/en-us/Size) lists a 150-unit radius for a wall chunk and flags player-created terrain collision for testing. The control uses that as the starting half-width of a continuous band. Width, padding and the 25-unit clearance goal are assumptions.
- A forming wall can move players. Cooldowns, recent damage, interrupts, dashes, vision, navigation, real hitboxes and weight of a lost fight all matter. See Riot's [12.9](https://www.leagueoflegends.com/en-us/news/game-updates/patch-12-9-notes/) and [12.15](https://www.leagueoflegends.com/en-us/news/game-updates/patch-12-15-notes/) changes. A starting point within terrain may be impossible. The test assumes an established wall and considers potential aim directions conservatively. It cannot certify an escape or alter the draft score.

## Continuous guarantee in the exercise

Use positive y up, Loki at the origin, Poppy near (1200, 400), Yeon at (800, 300) and CoreJJ at (900, 350). A backstep adds the same y displacement to each bot player. The opening is ±14°. The full first-rank wall continues off the drawing.

For a target T and a unit direction u, Poppy must be at T − su in her uncertainty disk for some 0 < s ≤ 475. The feasible arc of directions is bounded by disk tangents or, if those lie beyond range, intersections with the range circle. The solver also handles unreachable targets, an interior target and open tangency at zero separation.

Take the wall's unit normal n toward the retreat side. Minimize signed distance over the initial point and the whole 400-unit segment. The maximum drop is 400 times the nonnegative support of the feasible directions along −n. Subtract the band half-width. Zero is contact. Negative numbers measure the violation along the hypothetical full path, even though a real collision can stop the carry earlier. A separate witness stops at the first contact. We check each player against a separate adversarial Poppy location because a universal margin must hold for either target. A single cast does not hit both.

Every tested path point projects strictly between the wall ends throughout the gate. The derivative of signed distance with respect to angle is the negative forward projection. Thus increasing the angle decreases clearance for every path, hence also the worst one. [The geometry solver](../metis/public/relay-pin.js) bisects the unique boundary for strict separation and for +25. Distances within 10⁻⁹ unit of either threshold are treated as equal at that threshold.

[The control search](../metis/public/relay-cross.js) uses the nearest passing tenth of a degree for exact aim. For the main cue it rounds the center of the +25 interval to a whole degree and checks both the gate and the worst endpoint over ±2°. It tries 25-unit steps in increasing order. Enlarging Poppy’s disk only adds threats, so a second binary search returns the largest whole radius that still passes for the chosen angle.

## Audit

```sh
node tools/verify_pin.mjs --all
python3 -m tools.coach_pdf /tmp/wall.pdf --scenario wall --slots 2
```

The first command uses 640 dense checks of 8,192 rays, with a maximum sampling discrepancy of 0.295264 units. It checks 320 rigid transforms and reflections, 16,320 gate angles, 44 nonzero corrections and exact contact cases. The second pass uses an independent projection on all 251 radii × 11 backsteps × 51 widths, at one deterministic starting angle per combination. It checks the proposed command, the absence of a smaller valid backstep and both ends of the allowed error. Of 140,811 cases, 47,011 needed a buffered adjustment. This is a software test grid, with no claimed frequency in play.

The first full run exposed opposing roundoff at exactly 25. In the regression Yeon is at (800, 400), Poppy’s radius is 220 and the band is 155. At 0° Yeon's maximum vertical drop is exactly 220. The initial projections differed by 1.4 × 10⁻¹³. Explicit equality rules now cover this boundary and the related case with band 180 where contact occurs at exactly 400.

## In-client falsification

Recruit Taliyah, a teammate and opposing Poppy in a custom game away from natural terrain. Log the patch and initial formation. Measure an uninterrupted charge without Wall, repeat after the wall has formed, then offset the angle without moving the target. Check the HUD stun and second damage hit. Discard trials where wall formation displaces a participant. Repeat on the other target. Retain misses, test discrepancies in a different patch separately and avoid using the predicted pin as a fact until these controls work.
