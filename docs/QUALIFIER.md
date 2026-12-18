# The Maokai ban was already available

**Coach’s call.** In this June draft, test a Maokai ban before allocating time to Qiyana. If Blaber can play the Qiyana river plan and the qualifier pool is the one Liquid can field, ban Maokai and rehearse Malphite with Qiyana. If staff also expect Liquid jungle Gragas or Poppy, the guarantee disappears. Test Liquid’s Gragas fourth before committing the practice block.

## The April game

On April 28, Josedeodo played Maokai jungle in the third game of the North American EWC qualifier against FlyQuest. Liquid lost. The other Liquid roles were Morgan on Gnar, Quid on Jayce, Yeon on Senna and CoreJJ on Nautilus. That is a role observation available before the June series. The outcome does not enter the pools or the plan evaluation. The draft exercise is retrospective. [Full roles](https://gol.gg/game/stats/78545/page-fullstats/) · [Scoreboard](https://gol.gg/game/stats/78545/page-game/)

The exercise keeps the June 13 game-three prefix through turn 14, all 20 Fearless locks, Liquid’s hypothetical Annie ban, and the [two map calls](WAVE.md) with the Twisted Fate mid wave and both top initiation credits. Liquid had picked Neeko, Viktor and Ezreal. Cloud9 had Lulu, Yunara and Twisted Fate. The actual teams finished with other picks. [June game](https://gol.gg/game/stats/79297/page-fullstats/)

The underlying LCS gate sees 43 Cloud9 games and 45 Liquid games, with the series excluded. The additional window ends June 12 at 18:00 UTC under the same six-hour buffer. It contributes 20 Cloud9 maps (14 Americas Cup, six EWC qualifier) and 12 Liquid maps (all EWC qualifier). Two maps included both teams. All five players on each included team side match the historical June team and positions. The threshold is still two team picks for Cloud9, one for Liquid, and one matching player-role start per team. This admits observed flexes and can promote a previously recorded LCS role if another player or role supplies the missing team pick. Blaber has zero Qiyana jungle starts in these 2026 inputs. The Qiyana switch is a staff permission. [Public data and attribution](../metis/open/NOTICE.md)

## What survives

All 137 legal Cloud9 bans are tested in each row. After any visible fourth pick with a legal ending, Cloud9 must have one fixed pair and plan that leaves Liquid a legal last and survives every such last. The table counts bans that cover every visible fourth. Gragas and Poppy in the last two rows are separate hypothetical Liquid jungle permissions.

| History and assumption | Without Blaber Qiyana | With Blaber Qiyana |
| --- | ---: | ---: |
| LCS only | 0 | 136 |
| LCS and Cloud9’s earlier non-LCS games | 0 | 136 |
| LCS and Liquid’s earlier non-LCS games | 0 | 1 · Maokai |
| LCS and both teams’ earlier non-LCS games | 0 | 1 · Maokai |
| Both teams’ earlier history plus Liquid Gragas jungle | 0 | 0 |
| Both teams’ earlier history plus Liquid Poppy jungle | 0 | 0 |

Cloud9’s additional history widens its pool but leaves its available completions unchanged. The remaining slots cannot use the added bot or support champions, and the new top and jungle choices are already denied. Liquid adds Maokai jungle, Jayce and Sylas mid, and Senna bot. Only Maokai changes which full lineups are available. Before the Cloud9 ban, Liquid’s branch set grows from 19 to 20 distinct fourth picks and from 180 to 198 ordered endings.

Drop each of the 30 distinct earlier maps in turn, removing both teams for each shared map. Only removing April 28 game three changes the set of fourth picks and holding plans. With Qiyana, that omission restores the 136 bans. Without her, the omission still changes the draft tree, and the number of complete answers stays at zero. Add each of Liquid’s 12 maps alone to the LCS gate while retaining all of Cloud9’s added history. Only April 28 game three changes the response. The largest subset without that game yields exactly the LCS-only legal Liquid endings and role assignments. A smaller subset can only remove available roles, so combinations of the other 11 maps cannot create an additional ending.

With full earlier evidence and Qiyana, a Maokai ban leaves 19 possible fourths and 180 ordered endings. Either **Malphite top and Qiyana jungle** or **Twisted Fate top, Qiyana jungle and Galio mid** is a single river plan for all 19 fourths. Wukong is the only fourth for which every surviving plan uses Qiyana. Ambessa is another Qiyana partner at that fourth. These plans should be judged using the same fixed map tests. The model has no timing, terrain or execution observation from the proposed drafts.

| Cloud9 ban | Liquid fourth | Response after Cloud9 commits |
| --- | --- | --- |
| Gragas | Maokai | Liquid can keep both Jax and K’Sante open, then choose between them after seeing the pair. This covers every legal pair and private map call. Jax overloads the Ambessa–Xin Zhao exit. K’Sante stops the Malphite–Qiyana river plan. |
| K’Sante | Gragas | Maokai last alone stops every legal pair. The same last defeats the tested map calls after any ban besides Maokai and Gragas. |
| Maokai, with Jungle Gragas allowed | Gragas | Jax and K’Sante are one smallest counter menu. Gragas fourth can be jungle with either of these top picks. |
| Maokai, with Jungle Poppy allowed | Gragas | Naafiri and Poppy are one smallest counter menu. Gragas is top with either jungle last. |

The extra permissions examine whether the unique answer is worth relying on. They add roles independently and leave the other decisions fixed. For the success case, test whether Malphite and Qiyana can threaten the same backline before Liquid resets the fight, with the top and jungle players calling their entrances. Then replay Liquid Gragas fourth with Poppy available. If staff grant the Poppy role, the ban no longer certifies a rehearsal plan. The [later comparison](MAOKAI.md) has a different sample and does not validate the modeled win conditions.

## Reproduce offline

```sh
python3 -m metis.qualifier
python3 -m metis.qualifier both-qiyana
python3 -m metis.qualifier both-qiyana --ban Maokai --fourth Wukong
python3 -m metis.qualifier both-qiyana --ban Gragas --fourth Maokai
python3 -m metis.qualifier poppy-qiyana --ban Maokai --fourth Gragas
python3 -m unittest discover -s tests -p test_qualifier.py -v
```

The first command reports the pool additions, all scenario totals and the omissions. A scenario name lists the failing fourths for every ban. Add a ban and fourth for full roles, each modeled plan, legal last picks and minimum counter menus. The tests independently apply the literal ban and pick order and compare the plan counts with the packed search.
