# Fearless reserve

How many remaining games can both teams staff from the declared player pools under Hard Fearless? A champion available to several roles or teams is a shared resource. The reserve check builds an example allocation and identifies shortages that a per-player count can miss.

## Run

From the repository root, use Python 3.10 or later. The reserve calculation is offline and uses the standard library.

```sh
python3 -m unittest discover -s tests -p test_series.py -v
```

```python
from metis.catalog import ROLES
from metis.series import reserve

# Synthetic two-game example.
ours = {role: [f"Our {role} 1", f"Our {role} 2"] for role in ROLES}
theirs = {role: [f"Their {role} 1", f"Their {role} 2"] for role in ROLES}
ours["Support"] = ["Shield", "Hook"]
theirs["Support"] = ["Shield", "Heal", "Ward"]
result = reserve(ours, theirs, locked=["Ward"], games=2)

assert result["matched"] == 19
assert result["earliest_failure"] == 2
assert result["shortfall"]["champions"] == ["Heal", "Hook", "Shield"]
assert result["repairs"]["unlock"] == ["Ward"]
```

Four support slots share three available champions. If Ward is a confirmed Fearless lock, unlocking it is a comparison for a different series state. A realistic next step is to check a single additional playable support under the current locks or prepare a shorter horizon.

## Input and result

Use the keys `Top`, `Jungle`, `Mid`, `Bot` and `Support` for each team, with an iterable of champion names per key. An empty list declares no available player options for a role. Champion identity is an exact string and duplicate names within a pool or the locks are collapsed. The locked set represents champions unavailable to both teams throughout the requested window. `games` is an integer from 1 to 5. Result game numbers are relative to that window. With two completed games, future game 1 refers to Game 3 of the series.

The JSON-safe result has these fields.

| Field | Meaning |
| --- | --- |
| `games`, `required`, `matched`, `feasible` | Requested games, total role slots, exact maximum filled slots and whether all slots can be filled. |
| `earliest_failure` | First future game whose prefix lacks a complete joint allocation, or null. |
| `assignments` | One complete feasible allocation, with `game`, `ours` and `theirs` for each game. Team objects map role names to champions. Empty when the full window is infeasible. |
| `shortfall` | Null if feasible. Otherwise, `slots` lists objects with `game`, `side` and `role`, `champions` lists their available neighbors, and `deficit` gives their exact shortage. |
| `critical` | For a feasible baseline, every champion whose additional loss makes the full window infeasible. Each item has `champion`, `first_failure`, `shortfall` and `repairs`. |
| `repairs` | Exact changes that individually restore an allocation. `unlock` lists locked champion names whose restoration would suffice. `add_to_pool` lists objects with `side`, `role` and a known available `champion` whose approval for that role would suffice. `new_champion_roles` lists `side` and `role` objects for accepting an available champion absent from the declared pools. `reduce_to_games` gives the longest feasible shorter window, including zero if the first future game is impossible, or null when the baseline fills every slot. |

When a critical champion is removed, its individual repair list assumes it stays absent. A loss applies throughout the remaining games. This can represent an omitted player option, a format-wide restriction or a champion used before the modeled window. An ordinary pick/ban phase ban applies to its game. The solver currently has no per-game restrictions. The declared same-role pools also assume unchanged rosters and format. There are no hypothetical pick/ban sequences, priorities, matchups, compound interventions or estimates of what the opponent will play. Feasibility means a joint allocation exists under those explicit assumptions. The coach still supplies playable options and judges whether each lineup can carry out the intended map plan.

## Why the claims are exact

Each team, role and future game defines a slot. Connect that slot to each champion in the role pool after applying the locks. Each champion can fill at most one slot across both teams and all games. A bipartite matching therefore has exactly the desired constraints. The solver visits slots in game order, growing a maximum matching by searching for paths that end in an unused champion. The first prefix with an unmatched slot is the first impossible future game.

When a maximum matching leaves slots empty, start from every empty slot and travel from slots to eligible champions and from those champions to their current slots. If this reaches an unused champion, a path could improve the matching, which would contradict maximal cardinality. Each reached champion thus covers a distinct reached slot and every reached slot has all of its eligible champions in the reached set. The difference between the slot count and neighbor count is the number of empty slots. This is a Hall witness the UI can explain by counting the listed slots and distinct names.

For a feasible baseline, deleting an unused champion leaves a full witness. For each allocated champion, delete it and look for an alternate path from its displaced slot. Failure proves that the champion belongs to every complete allocation. Without one matched champion, the original allocation can be realized for the first `games - 1` games by moving the empty role slot to the final game. That works because the same role pool applies to every game. The first impossible prefix after one critical loss is therefore the final requested game.

When one slot remains empty, adding one approved champion to a role can restore the matching if a reached slot can use the champion and the champion is either unused or can be freed by reassignment. The solver finds such champions by walking the original matching backwards from unused champions. An available champion absent from all declared pools can repair the deficit by joining any reached role pool. Unlocking can likewise repair it if a reached role already declared that champion. With two or more empty slots, one change to one champion cannot close the full deficit, even if that champion is eligible in several games or roles.

## Local verification

The tests verify complete assignments, shared role shortages, deterministic output, loss certificates and single-change repairs. An independent exhaustive enumerator checks every pair of three-champion role subsets under two lock states. On the development machine, medians over 20 five-game runs were 0.97 ms with the bundled catalog role assumptions, 3.27 ms with every bundled champion allowed in every role, and 14.59 ms with a deliberately tight shared pool that emitted 50 loss certificates. These timings measure the local Python calculation.
