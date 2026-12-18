"""Post hoc role overlap, unconnected to any forecasts or draft inputs.

The October final and other highlights were known when the window was chosen.
See docs/LIQUID_SCOPE.md. The window does not test match performance.
"""

from collections import Counter
from datetime import date
from functools import lru_cache
import json
from pathlib import Path

from .maokai import BANS, position

FILE = Path(__file__).with_name("open") / "liquid-window.json"


def screen(study):
    """Find common role-pair counters to both fixed river finishes, no steals."""
    audit = study.audit
    first, second = (study.fixed(p) for p in ("Malphite", "Galio"))
    if study.veto != "none" or first is None or second is None:
        raise ValueError("The role review uses the two original Qiyana plans.")
    plans = (first, second)
    claims = set()
    for fourth, lasts in study.worlds.items():
        if any(fourth in study.routes[i].pair for i in plans):
            continue
        for last in lasts:
            if all(last in study.losses[fourth, i] for i in plans):
                claims.update(study.assignments[fourth, last])
    roles = []
    for grant in study.grants:
        role, name = grant
        if role != "Jungle":
            continue
        steals = [study.routes[i].pair for i in plans if name in study.routes[i].pair]
        roles.append(
            dict(
                **audit.evidence(grant),
                takes=len(steals),
                partners=sorted(t for t, j in claims if j == name),
            )
        )
    return dict(
        ban=study.ban,
        pairs=len(study.ends),
        findings=sorted(claims),
        roles=roles,
        extra=len(study.grants),
        fourths=len(study.cover),
    )


def pool():
    positions = [position(b, "none") for b in BANS]
    a = positions[0].audit
    lineup = a.scout["lineup"]
    earlier = a.scout["games"]
    pair_uses = Counter(
        (g["players"]["Top"][1], g["players"]["Jungle"][1])
        for g in earlier
        if g["players"]["Top"][0] == lineup["Top"]
        and g["players"]["Jungle"][0] == lineup["Jungle"]
    )
    menus = [screen(s) for s in positions]
    findings = sorted({p for menu in menus for p in menu["findings"]})
    return dict(
        before=a.state["before"],
        earlier=len(earlier),
        lineup=lineup,
        menus=menus,
        eligible=len(set().union(*(s.ends for s in positions))),
        pairs=[
            dict(
                top=t,
                jungle=j,
                earlier=pair_uses[t, j],
                ban=next(m["ban"] for m in menus if (t, j) in m["findings"]),
            )
            for t, j in findings
        ],
    )


def observe(pre, records):
    """Join outcomes after the role screen is complete. Preserve every miss."""
    cutoff = date.fromisoformat(pre["before"])
    lineup = pre["lineup"]
    threats = {(c["top"], c["jungle"]) for c in pre["pairs"]}
    candidates = {r["champion"] for m in pre["menus"] for r in m["roles"]}
    out = []
    seen = set()
    for record in records:
        at = date.fromisoformat(record["at"][:10])
        if (
            not cutoff < at <= date(2026, 10, 4)
            or record["league"] not in ("LCS", "MSI")
            or record["ref"] in seen
        ):
            raise ValueError("Outside the review scope or repeated game")
        seen.add(record["ref"])
        actual = record["lineup"]
        if set(actual) != set(lineup):
            raise ValueError("Missing players")
        changed = sorted(r for r in lineup if lineup[r] != actual[r][0])
        top, jg = actual["Top"][1], actual["Jungle"][1]
        exact = (
            (top, jg) in threats and "Top" not in changed and "Jungle" not in changed
        )
        out.append(
            dict(
                **record,
                top=top,
                jungle=jg,
                changed=changed,
                match=exact,
                role=jg in candidates and "Jungle" not in changed,
                days=(at - cutoff).days,
            )
        )

    def totals(games):
        return dict(
            games=len(games),
            changed=sum(bool(g["changed"]) for g in games),
            matches=sum(g["match"] for g in games),
            byJungle={
                k: sum(g["role"] and g["jungle"] == k for g in games)
                for k in sorted(candidates)
            },
            roles=sum(g["role"] for g in games),
        )

    aggregates = {
        league: totals([g for g in out if g["league"] == league])
        for league in ("LCS", "MSI")
    }
    return dict(
        **pre,
        games=out,
        total=totals(out),
        leagues=aggregates,
        review="Exploratory comparison. The October final was already known.",
    )


@lru_cache(maxsize=1)
def report():
    pre = pool()
    return observe(pre, json.loads(FILE.read_text(encoding="utf-8")))


def api(config):
    if config:
        raise ValueError("The retrospective uses one fixed scope.")
    return report()


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
