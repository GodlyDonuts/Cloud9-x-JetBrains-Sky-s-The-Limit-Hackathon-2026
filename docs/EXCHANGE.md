# Test the river exchange

Open the Second bans counterexample, check the Annie + Vi finish after K’Sante, and inspect the Xin Zhao last pick. Open the river exchange test. Start with **Cloud9 goes first** and then try **Cloud9 can wait**. Select any matrix cell to see who does each job and which checks pass. The timing controls select an attaining worst-case assignment for their order. The hidden-call disclosure gives the exact mixed value and each side’s weights in table order.

## Scope of the model

The draft replay holds the opening, prior-game locks, role pools, admitted finishes, contract and target fixed. It also holds the displayed four bans, S4, Cloud9 finish and S5 fixed for the exchange itself. The model counts five river checks. The first three count available starts, a zone tool and available anchors. The two contested checks compare starts with opposing resets and reach with opposing anchors. Each comparison requires a strict numerical edge.

Full kit credit counts every availability tag. Defense-only limits each defender with both contested tags to one job in this exchange. Cloud9-first and Cloud9-waits limit both sides this way. Under Cloud9-first, defenders see Cloud9’s assignment before choosing. Under Cloud9-waits, Cloud9 sees the defender assignment before choosing. The matrix enumerates distinct counts, since two assignments with identical counts score identically. It adopts one representative champion split for each count. Hidden simultaneous commitments use an exact zero-sum certificate over the same matrix. Its expected value is in checks per exchange.

Every credit or timing rule gets a fresh draft proof. Coverage uses the exact original menu along with every allowed four-ban sequence, S4 and S5. The coverage denominator counts admissible terminal ban sets where Cloud9 avoids banning its own rehearsed pairs. Opponent choices inside those sets are adversarial. A terminal set loses coverage if some S4 leaves no finish that can meet target against every legal S5. A menu may still force the target by choosing its bans actively. An insurance candidate can be banned on Cloud9’s first ban turn, C14, if S13 did not already remove it. A candidate must cover every otherwise losing terminal set, without removing a rehearsed champion.

## Reproducible counterexample

From the repository root, run the regression and inspect the example with Python 3.10+.

```sh
python3 -m unittest discover -s tests -p 'test_duties.py' -v
python3 -c 'from metis.duties import inspect; from pprint import pprint; pprint(inspect(dict(demo="attack", wide=True, index=0)))'
```

The default trace uses bans Gnar, Naafiri, Wukong and Jax, then K’Sante at S4, Annie + Vi, and Xin Zhao at S5. Annie provides the single-tag start and Xin Zhao the single-tag reset. The one-job assumption splits Vi between reach and start, and K’Sante between anchor and reset. With those row and column orders, the two rows score `[2, 3]` and `[3, 2]`. First commitment holds Cloud9 to two checks. Waiting raises that exchange to three. Hidden assignments give each side a half mix and an expected 5/2 checks. That mix still produces below-target results.

The Cloud9-first rule exposes 844 of 26,539 terminal ban sets. The menu can still force coverage using active bans, with Xin Zhao available as C14 insurance. Cloud9-waits exposes zero sets in this case. Its worst S5 score for Annie + Vi at the same S4 is three, with Pantheon as the solver’s representative. These are computed sensitivities for this trace and these pools. The archive provides draft context. Spell interactions, execution order and scrim outcomes are hypotheses.

## Practice and review

Recreate the position with equal cooldowns, targets and spacing across reps. Vary whether the reset or anchor commitment is visible before Cloud9’s first irreversible action. Use the defender’s point of view to verify what was committed and Cloud9’s point of view to verify the cue was readable. A successful rep shows the cue in time and the correct attacking job completed. An obscured or late cue falsifies waiting in that setup. A visible cue with a missed execution identifies a response drill. An observed two-job contribution calls for revisiting the cap and reviewing the replay. Keep early ban insurance available while the read remains unproven.

The exchange models defender displacement after contact. Vi’s Cease and Desist reaches its selected target and can knock enemies aside en route. A rep may show Vi starting the play and supplying reach with the same cast. Annie’s Tibbers deals area damage and can deliver a primed Pyromania stun. Base K’Sante Path Maker can knock back and stun, while its All Out form removes those effects. K’Sante’s All Out can also displace a target through a wall. Xin Zhao’s Crescent Guard excludes the challenged target from its knockback. The test uses catalog tags and explicit restrictions to ask a coach what they need to see on a replay. The Riot spell text provides a reference for setting up the rep. [Vi](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Vi.json) · [Annie](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/Annie.json) · [K’Sante](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/KSante.json) · [Xin Zhao](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion/XinZhao.json)

Open the practice log, enter an outcome for each rep and undo accidental entries. The text export carries the model rule and scoped results, the practice procedure and the coach-entered observations. Entries live in the current browser session and start empty.
