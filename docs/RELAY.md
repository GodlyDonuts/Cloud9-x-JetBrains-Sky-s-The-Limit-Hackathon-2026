# Two players changed sides

**A December staff exercise.** Take the first ten turns of the June 13 Cloud9–Liquid game three, including the twenty picks already lost to Fearless. Keep the 26.11 roster of released champions. Which third pick, if any, can leave Cloud9 two different plans after Liquid has committed four picks? What changes when the old opponents in bot lane are now the players you have to coach?

This is a deliberately mixed-date counterfactual. It uses observations **after** the game, including the rest of 2026 in the source tables. It says nothing about what a June coach could have known, whether these teams will meet, the rules or map in 2027, or the odds of winning. The [historical test](CHALLENGE.md) is separate.

## Whose hands are on the controls?

Role order is top, jungle, mid, bot and support. We used the club listings on December 18 UTC, [Cloud9](https://cloud9.gg/teams/league-of-legends/) and [Team Liquid](https://teamliquid.com/games/league/lcs). The [Cloud9 transfer report](https://www.invenglobal.com/articles/29341/yeon-joins-cloud9-with-corejj-and-frog-for-2027-lcs-season) and [Liquid registrations](https://erift.gg/news/fbi-ackerman-team-liquid-lcs-2027-gcd) give context for the changes. Staff should confirm starters before use.

| New seat | Player | Credited 2026 clubs | Public role starts |
| --- | --- | --- | ---: |
| C9 top | Frog | Kiwoom DRX and Challengers | 112 |
| C9 jungle | Blaber | Cloud9 | 107 |
| C9 mid | Loki | HANJIN BRION, Cloud9 | 58 |
| C9 bot | Yeon | Team Liquid | 108 |
| C9 support | CoreJJ | Team Liquid | 108 |
| TL top | Morgan | Team Liquid | 108 |
| TL jungle | Josedeodo | Team Liquid | 108 |
| TL mid | Quid | Team Liquid | 108 |
| TL bot | FBI | Dignitas | 43 |
| TL support | Ackerman | LØS | 125 |

Source and attribution are in the [data notice](../metis/open/NOTICE.md). We joined the ChainCC 2026 player and team tables by game ID, required both complete sides, checked champions against selections and required date, patch, competition, side and result to agree. For a start to count we require handle, historical club, competition and role together. One exact handle match, Loki on Bulldog Esports in NLC on January 29, failed those tests. This is a manual crosswalk of public identities and can miss an alias, role swap or missing event.

The window has 985 attributed player starts on 480 distinct maps from January 13 through October 31. Each map can supply evidence about players on either side. Only champion and identity in role enter a pool. A player qualifies on two starts by default. The stricter competition filter removes LCK Challengers and CBLOL Promotion from both teams. That removes 93 of Frog’s 112 observations. A threshold tests the evidence available to staff. It cannot measure mastery or a player's willingness to pick a champion.

The opening Lulu and Yunara can stay. CoreJJ and Yeon have three recorded starts together on that pairing, all with Liquid. The recorded third pick, Twisted Fate, has no mid starts for Loki here. Two starts by Frog in LCK Challengers make it a **top** option. Loki's six Ryze starts cannot help because Liquid spent Ryze in game one. His three Taliyah games were losses, against Nongshim RedForce on April 19, Dplus Kia on June 6 and LYON on October 3. Only the last was with Cloud9. Show the counterevidence before allocating scrim time.

## Rebuild the evidence

```sh
python3 -m tools.roster_window /tmp/metis-public
METIS_RELEASE_SNAPSHOTS=/tmp/metis-public python3 -m unittest discover -s tests -p test_clubs.py
```

Keep public downloads outside the project. The rebuild checks the projected bytes before writing. The packaged application reads the local projection and makes no network calls. No restricted data enters this calculation.
