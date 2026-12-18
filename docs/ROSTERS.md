# A ban has a release date

The June 13 board is on 26.11. [Riot’s public champion list for that patch](https://ddragon.leagueoflegends.com/cdn/16.11.1/data/en_US/champion.json) contains 172 names. [Locke arrived on June 24](https://www.leagueoflegends.com/en-us/news/game-updates/league-of-legends-patch-26-13-notes/). A replay cannot ban him, draft him or add him to a role pool before his release. Earlier fourth- and fifth-pick availability denominators exclude unreleased champions. These rules cover the LCS archive used in the app. The fresh room uses the latest archived patch.

An initial enumeration borrowed the last roster for all dates. This incorrectly added one member to the Other group. At turn 14 the correction takes 139 initial names to **138**, and 138 second choices to **137**. All 34 unavailable names come from the 20 earlier picks and the first 14 actions. Holding turns 17–19 fixed instead leaves **134** candidates for turn 16, including the original. The [independent verifier](../tools/verify_switch.py) replays the resulting 18,906 ordered ban pairs. The 379 unordered effects, unique reversal, six tied four-plan menus and their only possible new role pairing survive. The [wave protocol](WAVE_PROTOCOL.md) already stipulated patch legality. We corrected the implementation.

## Audit the rosters

We compared every archived patch to the English Data Dragon manifest, then froze a hash of the unique display names joined by a newline in ascending Unicode order, without a trailing newline. The tests check those hashes offline. Every draft action is checked against its own manifest. The 16.15.1 file also has 60 records prefixed `Jade_` whose display names already occur in the ordinary list. The verifier requires an ordinary record for each alias.

| LoL patches | Names | SHA-256 of names |
| --- | ---: | --- |
| 26.02, .03, .04, .07, .08, .09, .10, .11 | 172 | `ec8a81d773f4ac17d79050ec6057cc35e06717b58f19a94ea8b949e1e6bb1282` |
| 26.14, .15, .16, .17 | 173 | `9d824b841ec66988f8a7459ac592b03c5ce8abfc76b79f28e1ebcfb2b4a2a94f` |

Optional online source comparison from the repository root on macOS or Linux.

```sh
rosters=$(mktemp -d)
for i in 2 3 4 7 8 9 10 11 14 15 16 17
do
  curl -fsSL "https://ddragon.leagueoflegends.com/cdn/16.$i.1/data/en_US/champion.json" -o "$rosters/16.$i.1.json"
done
python3 -m tools.verify_rosters "$rosters"
```

Release eligibility and the action sequence are observable here. A tournament can temporarily disable a champion or restrict a new release. The public manifests cannot resolve those additional decisions. Verify the match-day ruling before using the counts in preparation. No frequency or likelihood weights are attached to the names.
