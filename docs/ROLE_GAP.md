# Role evidence for current picks

After a pick, check whether the declared Cloud9 and opponent benches can each seat their current picks in different roles. A pick can be legal under Hard Fearless and still require a staff approval for the selected player pool.

If the panel shows more than one role for a champion, each listed role occurs in at least one assignment that seats every current pick on that bench. For an unsupported lineup, the panel can show a smallest group competing for too few eligible roles. Three champions confined to Top and Jungle need at least one additional role approval. A group of one with no eligible roles identifies an individual gap.

Each proposed repair adds a specific champion to a specific role in the declared pool. The panel counts all distinct minimum-size approval sets and displays up to five in role order, then draft order. Approvals are hypothetical, including an approval for a role previously removed from the pool. A selected player's prior starts count observations on that champion in the proposed role. Prior team starts count picks of that champion across roles. Zero starts indicate the absence of matching observations within the selected evidence window. The calculation leaves pool edits to the coach.

The diagnostic covers the current picks through turn 20. It says whether those picks can be seated. The separate Fearless reserve check covers future games, and the draft search covers completions and opponent replies. Draft legality, roster choices and the cutoff are established before this calculation.

## Try it

In [Series room](http://127.0.0.1:8765/#series), open **2 lineups** for Cloud9. **Next** moves Twisted Fate from Thanatos top to APA mid while Yunara and Lulu keep their roles. The count covers distinct role assignments for the visible picks. It makes no promise about future completions. Select any pick to [inspect earlier draft opportunities](OPPORTUNITY.md).

Return to the same board. Give Liquid **Aatrox** on turn 17. Open **1 gap**. The prior Liquid window shows one Aatrox jungle start by Josedeodo and zero for Morgan top. Both miss the two-pick team threshold. **Test** temporarily approves the named role in the working draft. Check the start count. It stays unchanged. **Undo test** is available while this is still the latest edit, including after reopening the drawer. A later draft update keeps the pool edit. Use **Edit pools** to revise it or **Restore replay** to clear all changes. Saved series include approved exceptions.

## Run and verify

Run the focused suite from the repository root with Python 3.10 or later.

```sh
python3 -m unittest discover -s tests -p test_role_gap.py -v
```

To reproduce one conflict, use this example in Python.

```python
from metis.lab import context
from metis.role_gap import diagnose

result = diagnose(context({"edits": {"F": {"Support": {"Lulu": False}}}}))
cloud9 = result["F"]
assert cloud9["witness"] == ["Lulu"]
assert cloud9["slots"] == []
assert cloud9["cost"] == 1
```

The example uses the bundled historical draft prefix with a hypothetical pool edit. The documented verification includes a separate matching implementation that tries candidate sets of missing edges. It checks the exact repair count, globally feasible flex roles and the minimum witness across 108 synthetic role graphs.

The diagnostic enumerates at most 120 distinct placements per bench. Each placement shows its missing edges, and equal edge sets count as one repair regardless of the number of placements they permit. For an unsupported bench, the first smallest group whose combined eligible roles are fewer than its picks is a Hall witness. Groups of the same size are visited in draft order.

On an arm64 development machine with Python 3.11.0, the median over seven batches of 2,000 calls was 0.202 ms per call at turn 19 and 0.216 ms at turn 20 on the bundled June 13 replay. With a cutoff that admits zero observations, the same prefixes took 0.304 ms and 0.322 ms. Timings cover the Python diagnostic for both benches with the context already built.
