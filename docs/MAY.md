# Who paid for the Gnar ban?

Open [the May desk](http://127.0.0.1:8765/#may). Compare the recorded bans with **Ban Gnar ourselves**, attack the starting line and change the prior-duo rule under the ring.

**Liquid did.** On May 16 in LCS Spring game two, Cloud9 banned Naafiri at 15. Team Liquid banned Gnar at 16. The [broadcast at 4:28](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=268s) shows Liquid's last ban still open and [4:43](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=283s) shows it filled. Cloud9 subsequently took Nocturne and Sion around Liquid’s Xin Zhao and Renekton. [5:59](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=359s) · [6:13](https://www.youtube.com/watch?v=hdwypUG8ZGc&t=373s)

The [role study](ROLE_CONCEALMENT.md) found no advantage in hiding Ambessa's lane in this game. It suggested another question. Could Cloud9 guarantee a familiar finish with a river plan while also denying a Liquid plan? A positive result below means only that the specified [map checks](WAVE.md) passed. No judgment about the actual draft or its coaches follows.

## Rewind two bans

At 14, Cloud9 has Ashe, Seraphine and Annie. Liquid has Karma, Caitlyn and Ryze. Patch 26.10 has 172 champions in the release model. Ten picks from the opener are locked and 14 names have gone this game. All 148×147 ordered pairs of distinct remaining names count. Individual tournament disables are unknown.

1. Cloud9 bans. Liquid sees it and bans.
2. Cloud9 privately fixes a fourth, fifth, lane assignment and plan. Require the same Thanatos and Blaber pairing on these champions in these roles in at least one earlier LCS game in the archive.
3. Liquid sees only the fourth. Consider **every** role-complete pair that can follow, including pairs stealing the fifth. The unchanged [role rules](WAVE.md) use at least one earlier player start, two team picks for Cloud9 and one for Liquid, with the exception for opening champions. The two consecutive picks form an unordered pair here. A board with no Liquid completion scores no coverage.
4. Fail on a stolen fifth, a failed Cloud9 plan or any surviving Liquid plan. Denying a plan means defeating that side’s modeled test. Both teams may pass the map checks in the same game. Requiring exclusive coverage is a staff preference.
5. Repeat with the same fourth but allow the fifth and plan to depend on the visible Liquid pair. The counts below are unchanged.

| Single change to the baseline | Ordered ban pairs with a solution | Cloud9 first bans covering every reply |
|---|---:|---:|
| No change | 294 / 21,756 | **1** |
| Remove Gnar’s engage | 21,756 / 21,756 | 148 |
| Credit Caitlyn with zone control | 0 / 21,756 | 0 |
| Require the pairing history from Liquid too | 21,756 / 21,756 | 148 |
| Accept untried Cloud9 pairings | 21,756 / 21,756 | 148 |
| Require only a Cloud9 plan | 21,756 / 21,756 | 148 |

All 294 baseline cells have Gnar in one of the two slots. With Naafiri first, the only modeled reply admitting a precommitted finish is Liquid’s actual Gnar ban. Do not count on a repeat.

## Two fixed lines

Ban Gnar first. Cloud9 can now cover 147 Liquid bans with two ordered river calls. The best single one covers 145. There are 20 minimum menus. Here is one with exact role records.

- **Pick Ambessa, hold K’Sante for last.** Blaber on Ambessa and Thanatos on K’Sante against FlyQuest on February 15 and Shopify on April 25.
- **If either is banned, pick Gwen, hold Malphite.** Thanatos on Gwen and Blaber on Malphite against Sentinels on April 12. This leaves the same three other lanes. One ban cannot hit both lines.

Neither last name is available to Liquid under these specific prior pools. A new role or a team correction can make waiting unsafe. With Naafiri and Vi banned instead, Liquid can answer either line with Gnar plus Skarner. Neither the public role archive nor the result of a search says the opponent has practiced the pair. Forcing previous pairs on Liquid reduces its 90 pre-ban possible pairs to 12.

## What to check on stage

The hinge is whether the opponent has a second initiating threat plus area control. [Gnar’s Rage Gene](https://www.leagueoflegends.com/en-us/champions/gnar/) changes his available abilities, and [his ultimate](https://ddragon.leagueoflegends.com/cdn/16.10.1/data/en_US/champion/Gnar.json) needs a wall for the stun. [Caitlyn’s trap](https://ddragon.leagueoflegends.com/cdn/16.10.1/data/en_US/champion/Caitlyn.json) can root an opponent who steps on it. A trap does not establish control of every approach. The symmetric pair check also removes Liquid replies that could be newly prepared.

Hold the river entrance, wave, vision and lineups constant. Test whether Cloud9 can force first contact while Mega is unavailable. Separately give Caitlyn time to trap the approach. If a walkable route still exists without spending a movement spell, record it. If access closes before Cloud9 arrives, withdraw the blanket Gnar recommendation. Neither test was played in this study.

## Reproduce

Run `python3 -m metis.may_bans`, `python3 -m tools.audit_hinge` and `python3 -m unittest discover -s tests -p test_may_bans.py`. The first implementation intersects the sets of bans that remove each failure. The other generates independent role and job assignments, packs Liquid pairs and checks all ordered bans. Tests also enumerate every surviving ending on the two-line menu. The six scenarios were chosen after seeing the case. All 21,756 cells are alternatives in a **single game**.
