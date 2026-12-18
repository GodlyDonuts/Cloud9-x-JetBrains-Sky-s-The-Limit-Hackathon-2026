"""Public, prior-only roster and resource evidence. No role labels from the live draft."""
from collections import Counter
from pathlib import Path
import json
from .catalog import ROLES

PLAYERS = json.loads((Path(__file__).parent / "open/players.json").read_text(encoding="utf-8"))


def enrich(scout, roster=None, source=PLAYERS):
    """Add reported player roles only to already admitted games.

    Default to the last observed lineup. Missing rows never imply an assignment.
    A different named player may be selected if represented in the same team/role.
    """
    roster = roster or {}
    if not isinstance(roster, dict) or set(roster)-set(ROLES):
        raise ValueError("Choose a valid roster role.")
    seen = {r:[] for r in ROLES}
    for game in scout["games"]:
        key=f"{game['series']}/{game['game']}"
        row=source.get(key)
        if not row or scout['team'] not in row:
            continue
        players=row[scout["team"]]
        if set(game["picks"]) != {record[1] for record in players.values()}:
            raise ValueError("Player data disagrees with the earlier draft.")
        game["players"]=players
        game["reference"]=row["ref"]
        for role, values in players.items():
            name=values[0]
            if name in seen[role]:
                seen[role].remove(name)
            seen[role].insert(0,name)
    lineup = {role:roster.get(role, names[0] if names else None) for role,names in seen.items()}
    if any(name not in seen[role] for role,name in roster.items()):
        raise ValueError("Selected player absent from the earlier team and role history.")
    if (names:=[x for x in lineup.values() if x]) and len(set(names)) != len(names):
        raise ValueError("A player cannot occupy two positions.")
    played={role:Counter() for role in ROLES}
    for g in scout["games"]:
        for role, vals in g.get("players",{}).items():
            if lineup[role]==vals[0]:
                played[role][vals[1]]+=1
    scout.update(lineup=lineup, choices=seen, played=played)
    return scout


def played_pool(scout, opened, minimum, threshold, edits):
    """Apply the team gate and require one or more player-role observations.

    Champions already in the draft skip the team gate. Explicit staff edits
    override both. A prior player appearance can reveal an uncatalogued flex.
    """
    names = {role: {c for c,n in scout["played"][role].items()
                    if n >= threshold and (scout["counts"][c] >= minimum or c in opened)}
             for role in ROLES}
    for role, role_edits in (edits or {}).items():
        for c,approved in role_edits.items():
            (names[role].add if approved else names[role].discard)(c)
    return {role:sorted(used) for role,used in names.items()}
