# Hard Fearless carryover

With one approval slot, prepare Vulcan’s Braum or Thresh if Cloud9 can draft first in a possible Game 4. With Team Liquid first, the same Game 3 opening needs four approvals across all modeled finishes. Holding the side-lane finish narrows that requirement to three, conditional on Cloud9 getting both closing picks.

## Cloud9 versus Team Liquid, June 13, 2026

This is a preparation replay from Game 3, patch 26.11, case 153. The earlier games and the first 16 actions of Game 3 are observed draft facts. Player appearances come from the bundled public records admitted before the June 13 UTC cutoff. The scout freezes whole series and applies a six-hour buffer. Default pools require two team starts and one start for the selected player in the role, with the team threshold waived for champions already picked in the opening. The lineup defaults to the last observed player in each role. The finishes, Game 4 attacks and approvals below are model-derived scenarios. Game 4 is conditional on the series reaching it. [Bundled evidence and provenance](../metis/open/NOTICE.md)

Every compatible Game 3 finish leaves Cloud9 the same three declared support options for the next game, Alistar, Karma and Nami. Picks removed Rakan and Seraphine in Game 1, Bard and Nautilus in Game 2, and Lulu and Neeko in Game 3. Karma was banned in the displayed Game 3 prefix and returns when the bans reset.

| Game 3 scope | Compatible finishes | Minimum losses that break Cloud9’s pool, before additional approvals | Further approvals with Cloud9 first in Game 4 | Further approvals with Team Liquid first in Game 4 |
| --- | ---: | ---: | ---: | ---: |
| All role-complete finishes | 1,151 | 3 | 1 | 4 |
| River, Malphite + Wukong | 15 | 3 | 1 | 4 |
| Side, K’Sante + Pantheon | 15 | 3 | 1 | 3 |

With either route, Cloud9 still needs two support approvals and one bot approval against Team Liquid’s first pick. The side finish preserves 5–7 Cloud9 jungle options across its compatible branches. River preserves 4–6. The extra jungle approval is necessary in the all-finishes and river scopes. Each route excludes branches where the pair is taken away, so the savings apply only after obtaining that finish. The enumeration gives equal weight to pair combinations and supplies no pick probabilities.

### Replay the failure

Take the compatible Game 3 ending **Ambessa → Annie → Malphite → Naafiri**. Cloud9 owns the middle two picks. With Team Liquid first in Game 4, the example six bans in draft order are **Alistar → Jayce → Nami → Akali → Poppy → Yorick**. Team Liquid first-picks **Karma**. Cloud9 has no declared support option. Team Liquid still has an assignment with Gnar top, Pantheon jungle, Ahri mid, Aphelios bot and Karma support. With Cloud9 first, a second witness instead gives Team Liquid all three support bans. The six bans in order are **Jayce → Alistar → Akali → Karma → Poppy → Nami**.

The witness gives Cloud9 example bans outside its remaining pool and checks that Team Liquid can field its own five after those bans. It proves that a legal sequence can expose the shortage. Cloud9 can change its bans, and the witness ends before Cloud9’s first selection. The displayed Team Liquid five establishes eligibility under the shown actions. Subsequent picks are still contested.

### Choose the rehearsal

- **One slot, Cloud9 first.** Try Vulcan on Braum or Thresh in the intended lane matchup. Either approval takes the all-finishes loss threshold from three to four. Each has one earlier Vulcan start in the admitted records. Braum comes from LYON Game 2 on January 31 and Thresh from Sentinels Game 3 on February 22.
- **Three slots, Team Liquid first.** If the side pair is secured, try both supports and one of Zven’s Aphelios, Lucian, Mel or Smolder. The first returned set adds Aphelios, Braum and Thresh. With these three additions, four of the 15 compatible river finishes can still be broken by four arbitrary losses, with Jungle limiting. All 15 compatible side finishes require five losses.
- **Four slots, Team Liquid first.** For cover across all finishes, add one Blaber jungle option as well. The report gives 12 minimum sets. One is Zven’s Aphelios, Blaber’s Maokai and both Vulcan supports. Each has one prior start in the displayed data. The first listed set is a reproducible starting point for review, with ties ordered deterministically. The records establish a prior appearance and leave current matchup readiness open.

Use one draft repetition per proposed addition. Run the example ban sequence or its corresponding approval witness, then ask the player and coach to identify a legal five and commit to the candidate’s lane assignment and required team job in the intended matchup. Withhold the approval if the matchup or job fails review, then rerun the check using the accepted options. Vetoing Braum makes the all-finishes Team Liquid-first repair unavailable within the four-approval search cap. If first selection remains uncertain and the budget falls below the applicable minimum, treat the opening as exposed under that order and prepare a different draft. The model measures how many pool entries must change. Scrim time and quality beyond the proposed repetitions depend on the staff’s test.

## What the calculation covers

`metis.carry.continuity` accepts the Lab’s draft context at turn 17 or after a completed game, before the fifth game. At turn 17 it enumerates disjoint two-champion closing pairs that let each team staff all five roles from their declared pools. Teams remain distinct and order inside each pair is ignored in the count. A completed input fixes the finish and is checked for legal champion actions. Each of the ten picks becomes unavailable to both teams next game, along with earlier picks. Ordinary bans expire. **All finishes** includes every compatible pair combination. For a Cloud9-first prefix, the two route scopes hold Cloud9’s chosen closing pair fixed.

For each finish, form a graph connecting the tested team’s five roles to their eligible remaining champions. For every nonempty group of roles, let `s` be the number of roles and `n` the number of distinct eligible champions. Hall’s theorem says a five-player assignment exists exactly when every group has `n ≥ s`. The smallest `max(0, n − s + 1)` across the 31 groups is the number of arbitrary champion losses that can break the team. Zero means the pool already has a deficit. The result reports the minimum and maximum across finishes, the distribution of those margins and one limiting group. A fixed certificate means the named group retains the same set of champions across all considered finishes.

For example, two roles can each show a live option and still fail. In a synthetic pool, Top and Jungle each admit the same two champions. Taking away one leaves one distinct champion for two roles, even if all three other roles each have a separate champion of their own. The joint shortage is visible in the group of two roles. It disappears from a display that only counts options for each role independently.

The next-game removal budget is three opposing opening bans when the tested team drafts first, or three opposing opening bans and one opposing first pick when it drafts second. A guarantee against `k` arbitrary losses requires `n ≥ s + k` for every group in every included finish. This is conservative about the opponent’s ability to remove choices. It is optimistic about how much surviving a single-team assignment tells us. It assumes the tested team preserves its own options in its bans and has no extra disables. It gives no joint completion, matchup, role execution, win, later-ban, or full-series guarantee. [Joint allocation across several future games](SERIES.md)

The repair search adds player–champion–role entries with an earlier same-player start in that role. A known lock, existing approval, or manual veto excludes a candidate. A repair applies to the next game with the current branch set held fixed. Search branches on additions that can supply a missing distinct champion to a violated group, checks every role group, and stops at a cap of four additions or 20,000 visited sets. The report shows up to 12 minimum solutions. Reaching the visit cap leaves the minimum unresolved. An exhaustive search without a repair covers the candidate list and addition cap.

A possible legal attack and a repair under arbitrary losses give different kinds of evidence. The attack search checks an example sequence at a limiting finish. Failure to print one leaves legal exploitability open. For a lower bound on the approval count under playable actions, the study takes a witness finish for each short single role and tries every candidate subset one approval short of the unrestricted requirement. Each verified subset has a playable denial sequence or an existing role deficit. Smaller subsets also fail their covering witness. Each approval belongs to one role, so independently verified role requirements add. The legal lower bound and the sufficient repair size agree in the table above. Where they differ, the repair size is a conservative sufficient count. Roles without enough candidates, or with more than 60 subsets to verify, can lack a legal certificate.

The patch-only version of case 153 yields no compatible role-complete pair of finishes. The default result depends on admitting prior patches with the stated cutoff. A prior champion start and an eligible assignment never establish that a player can perform the planned job today.

## Reproduce offline

Run from the repository root with Python 3.10 or later.

```sh
python3 -m unittest discover -s tests -p test_carry.py -v
```

```sh
python3 - <<'PY'
from metis.carry import continuity

for scope in ("all", "river", "side"):
    for attacker_first in (False, True):
        report = continuity({"id": 153, "scope": scope, "attackerFirst": attacker_first})
        repair = report["repair"]
        print(scope, report["attack"]["first"], report["branches"],
              report["counts"], report["legalLower"], repair["minimum"])
        print([(p["player"], p["champion"], p["role"]) for p in repair["options"][0]])
PY
```

In the browser, load the June 13 Team Liquid Game 3 replay and open **Test G4**. Compare the two first-selection orders, then switch from **All finishes** to **B · Side**. Open the marked Support row to inspect a lower-bound witness. **Play the sequence** loads the two-game scenario and **Download review** exports the assumptions and the selected approval set.
