# Can Liquid name both picks before seeing Cloud9’s pair?

**Yes, under a consequential assumption.** Keep the [June 13 game-three opening](WAVE.md) through turn 14. Give Liquid a hypothetical Annie ban. Let Twisted Fate clear mid and then move. If Jax can start the fight against the four, Liquid can write down both remaining picks immediately after Cloud9’s ban. Three orders suffice, regardless of that ban.

This is an exploratory counterexample on a case chosen after review. It is a reason for Cloud9 to test Jax’s reach and [revisit one older role](SALVAGE.md). It is neither a prediction of Liquid’s behavior nor evidence they prepared these combinations.

## Play the other side

| Cloud9’s last ban | Liquid at 17 | Keep for 20 | Earlier games together for Liquid |
|---|---|---|---:|
| Gragas | Wukong | Jax | 0 |
| Wukong | Sejuani | Jax | 1 |
| Any other available champion, including Jax | Wukong | Gragas | 0 |

The final column allows either order. These are the 45 earlier team games inside the frozen evidence window. Even the familiar pair is no evidence of this intent. In the [patch roster](ROSTERS.md), 137 champions can be banned at 16. Those bans produce 27 different effects on the two teams’ pools. The same 111 bans leave both pools untouched. Counts describe legality and coverage. They give no weights to particular bans. Tournament-specific disables could change availability.

Take **Gragas banned, Wukong fourth**. Cloud9 has 60 role-complete pairs. Forty cannot fill either set of map jobs. Twenty can. Under Jax engage all twenty fail against that one last pick. The three best under the original tags can credit only two resets against Neeko, Wukong and Jax. No other role-complete pair can steal Jax. Morgan has three earlier Jax top appearances and Thanatos has none in the window. A staff member who would let Cloud9 take Jax needs a new roster test.

Ambessa supplies a control. Credit her as engage while leaving Jax off. Against a fixed Ambessa last, 13 Cloud9 pairs could take her first. That kills the precommitment. Taking Ambessa with Xin Zhao also covers all seven remaining last picks, including Jax, with **Gragas** banned. Read the [individual pairs and jobs](WAVE.md) before accepting the rule.

## The actual test

After turn 15, choose any available Cloud9 ban. Liquid now fixes a fourth and a last pick. Enumerate every Cloud9 pair with a valid player assignment, even when it has no admissible tactic. Reject a proposed order if any such pair takes the reserved last pick or if any assignment passes a map test against that last pick. Require at least one role-complete response. A team with access to off-pool champions could defeat this proof.

[The engine](../metis/scripts.py) intersects the sets of defeating last picks across all surviving tactics and removes every stealable name. The comparison gives Liquid the last-pick decision after seeing the actual pair. A positive comparison can be weaker because the reply can depend on that pair. Here the two searches agree on **every** successful fourth pick over the five settings below. This is a finding for this opening, with this pool and these coarse map tests.

| Wave and spell rule | Bans with a fixed response | Distinct effects covered | Usable orders anywhere | Shortest menu | Menus that short |
|---|---:|---:|---:|---:|---:|
| Separate players for clear and move | 137 | 27 | 66 | 3 | 1,239 |
| TF clears then rotates | 136 | 26 | 14 | 2 | 7 |
| TF then rotates, Ambessa can start | 136 | 26 | 16 | 2 | 9 |
| TF then rotates, Jax can start | 137 | 27 | 21 | 3 | 14 |
| TF then rotates, both can start | 137 | 27 | 23 | 3 | 16 |

All rows cover the largest attainable set. The two 136 rows leave exactly the Gragas ban open. The split-jobs result relies on a distinction. If Cloud9 bans Pantheon and Liquid takes Wukong, 51 role-complete pairs remain but none meets the initial map jobs. Requiring a live tactical reply cuts the first row to 136. Both Jax rows still cover 137. The three joint timing edits in [wave.py](../metis/wave.py) repeat the corresponding tests with Yunara clearing. They leave these coverage counts unchanged. The original 13-setting experiment remains separate.

The engine finds the smallest set of orders reaching that union. A repeated coverage mask cannot help in a shortest menu. Enumerate distinct masks, expand all ties, then favor the fewest unseen unordered pairs, the smallest champion set and alphabetical order. The last tie-break carries no competitive meaning.

### Why three are necessary under the Jax rule

After a ban outside both pools the only fixed orders are Wukong into Gragas and Wukong into Jax. Banning the planned closer forces the other order. A Wukong ban defeats both and needs a third order. Liquid cannot pair Gragas and Jax with each other under this pool since both require top. A fourth champion is necessary. The table at the top supplies a matching upper bound.

**The evidence objection is decisive.** The two Wukong pairings were never seen together in those 45 games. Restricting the opponent to previously observed pairs, in either order, leaves only the Wukong ban covered in all five settings. That is 1/137. The strength of the adversarial test comes from allowing individually supported champions to play together for the first time.

## Verify offline

```sh
python3 -m metis.scripts --variant both_top_starts
python3 -m metis.scripts --variant jax_start --second Gragas --detail
python3 -m metis.scripts --variant ambessa_start --second Gragas --fourth Wukong --last Ambessa
python3 -m tools.audit_scripts --all-bans
python3 -m unittest discover -s tests -p 'test_script*.py'
```

[The independent enumerator](../tools/audit_scripts.py) reconstructs pools and assignments from local public records. It checks each concrete ban and reproduces the compressed table. It examines 1,469,384 legal leaves per rule when the Cloud9 pair is unordered. The unit tests compare all successful ordered pairs by effect to the production engine, replace later historical picks with nonsense, and require the same result. [Sources and data terms](../metis/open/NOTICE.md)
