"""Expose a compact policy, an adversarial line and the cost of widening a pool.

The book is packed using the coach's original pools. Widen only the opponent's
gate, keep those exact rehearsals, and try to force a dedicated ban. No played
turn after 12 contributes to the objective, tie breaks, examples or policy.
"""

import json
from itertools import combinations
from collections import Counter
from functools import lru_cache
from threading import RLock

from .catalog import ROLES
from .draft import validate
from .lab import context
from .playbook import Books, Window, subbits


def record(x, seat, role, c):
    scout = x.s["scouts"][seat]
    player = scout["lineup"][role]
    rows = [
        dict(at=g["at"], vs=g["vs"], game=g["game"], ref=g["reference"])
        for g in scout["games"]
        if g.get("players", {}).get(role, [])[:2] == [player, c]
    ]
    return dict(role=role, champion=c, player=player, starts=len(rows), games=rows)


def card(x, i):
    p = x.plans[i]
    item = {k: p[k] for k in ("pair", "mode", "mapping", "solo", "holder", "mover")}
    seen = [
        dict(at=g["at"], vs=g["vs"], game=g["game"])
        for g in x.s["scouts"]["F"]["games"]
        if all(c in g["picks"] for c in p["pair"])
    ]
    support = {r: x.s["scouts"]["F"]["played"][r][c] for r, c in p["mapping"].items()}
    return dict(item, id=i, seen=seen, starts=support)


def block(x, bans):
    """Validate real bans, including distinct choices in the neutral class."""
    if not isinstance(bans, list) or len(bans) > 4:
        raise ValueError("Use at most four alternating bans.")
    validate(x.s["games"][:-1] + [x.prefix + bans])
    mask = sum(x.codes.get(c, 0) for c in bans)
    if not x.active(mask):
        raise ValueError("Keep one opposing role pair available.")
    return mask


def any_neutral(x, bans):
    return next(c for c in x.neutral if c not in bans)


def show_code(x, code, bans):
    return x.names[code] if code else any_neutral(x, bans)


def legal_line(x, menu, bans, fourth):
    """Return the least favorable legal S5 for each rehearsed continuation."""
    if len(bans) != 4:
        raise ValueError("Use exactly four alternating bans.")
    blocked = block(x, bans)
    bit = 1 << x.index[blocked]
    if not x.needs.get(fourth, 0) & bit:
        raise ValueError("Choose a supported fourth pick.")
    answers = []
    for i in menu:
        p = x.plans[i]
        denied = next((c for c in bans + [fourth] if c in p["pair"]), None)
        response = dict(id=i, denied=denied, score=None, meets=False)
        answers.append(response)
        if denied:
            continue
        counters = []
        for last in x.responses[fourth]:
            if last in p["pair"] or last in bans:
                continue
            checks = x.checks(p, fourth, last)
            score = sum(checks)
            counters.append(
                dict(
                    last=last, score=score, tests=checks, enemy=x.enemy[tuple(sorted((fourth, last)))][0]
                )
            )
        if not counters:
            continue
        counters.sort(key=lambda c: (c["score"], -x.s["scouts"]["S"]["counts"][c["last"]], c["last"]))
        worst = counters[0]
        score = worst["score"]
        witness = x.prefix + bans + [fourth, *p["pair"], worst["last"]]
        validate(x.s["games"][:-1] + [witness])
        response.update(score=score, meets=score >= x.target, last=worst["last"], counters=counters)
    best = max(
        (a for a in answers if a["score"] is not None),
        key=lambda a: (a["score"], *x.preference(a["id"])[1:]),
        default=None,
    )
    return dict(
        bans=bans,
        fourth=fourth,
        answers=answers,
        best=best["id"] if best else None,
        score=best["score"] if best else None,
    )


def pick_rows(x, menu, bans):
    blocked = block(x, bans)
    bit = 1 << x.index[blocked]
    rows = []
    for name in x.calls:
        if not x.needs[name] & bit:
            continue
        options = x.response(menu, blocked, name)
        winners = sorted({x.plans[i]["mode"] for i in options})
        rows.append(
            dict(
                name=name,
                answers=len(options),
                modes=winners,
                ids=options,
                starts=x.s["scouts"]["S"]["counts"][name],
            )
        )
    return sorted(rows, key=lambda r: (r["answers"], -r["starts"], r["name"]))


def cost(x, menu, won=None):
    if won is None:
        won = x.success(menu)
    failures, repairs = x.pressures(menu, won)
    return dict(
        force=x.win(won),
        losses=failures.bit_count(),
        eligible=x.passive(menu).bit_count(),
        fixes=repairs,
    )


def ban_rows(x, menu, bans):
    """The next real move. Safe at C14 means *every* S15 has a safe C16."""
    if len(bans) >= 4:
        raise ValueError("All four slots are full.")
    blocked = block(x, bans)
    won = x.success(menu)
    mine = x.pool(menu)
    result = []

    def safe(m):
        z = blocked | m
        if not bans:
            return x.can_force(won, z) is not None
        if len(bans) == 1:
            return all(x.finals[z | d] & won for d in x.next[z])
        if len(bans) == 2:
            return bool(x.finals[z] & won)
        return bool((1 << x.index[z]) & won)

    for m in x.next[blocked]:
        name = show_code(x, m, bans)
        impact = [i for i in menu if not blocked & x.plan_codes[i] and m & x.plan_codes[i]]
        result.append(
            dict(
                name=name,
                safe=safe(m),
                kept=not m & mine,
                removes=impact,
                other=not m,
                prior=x.s["scouts"]["S" if len(bans) % 2 else "F"]["counts"][name],
            )
        )
    if len(bans) % 2:
        # Keep a legal answer first. Then prefer to avoid our own cards and
        # remove champions the opponent used in earlier games.
        result.sort(key=lambda r: (not r["safe"], not r["kept"], r["other"], -r["prior"], r["name"]))
    else:
        result.sort(key=lambda r: (r["safe"], -len(r["removes"]), r["other"], -r["prior"], r["name"]))
    return result


def attack(x, menu, failures, reserved=()):
    """Find a counterexample while C9 protects its own rehearsed picks.

    Prefer fewer targeted bans. Break ties by earlier use of the champions
    removed from each team. The record of the actual later bans is withheld.
    """
    if not failures:
        return None
    ours = x.pool(menu)
    fs = x.s["scouts"]["F"]["counts"]
    ss = x.s["scouts"]["S"]["counts"]
    coverage = x.contributions(menu)
    protect = sum(x.codes[c] for c in set(reserved))
    threats = sum(x.codes[c] for c in x.calls)

    def key(mask):
        hit = mask & ours
        return (
            hit.bit_count(),
            (mask & protect).bit_count(),
            -sum(fs[x.names[c]] for c in subbits(hit)),
            -(mask & threats & ~ours).bit_count(),
            -sum(ss[x.names[c]] for c in subbits(mask & ~ours)),
            mask,
        )

    # Iterate the byte representation. Repeated long-integer subtraction
    # to extract thousands of high bits would be quadratic.
    blocked = min((b for b, f in zip(x.bans, bitflags(failures, x.width)) if f), key=key)
    bit = 1 << x.index[blocked]
    exposed = [c for i, c in enumerate(x.calls) if not coverage[i] & bit]
    fourth = min(exposed, key=lambda c: (-int(bool(ours & x.codes[c])), -ss[c], c))
    aimed = sorted((x.names[c] for c in subbits(blocked & ours)), key=lambda c: (-fs[c], c))
    rest = sorted((x.names[c] for c in subbits(blocked & ~ours)), key=lambda c: (-ss[c], c))
    spare = iter(sorted(x.neutral, key=lambda name: (-ss[name] - fs[name], name)))
    while len(aimed) + len(rest) < 4:
        rest.append(next(spare))
    while len(aimed) < 2:
        aimed.append(rest.pop())
    return legal_line(x, menu, [aimed[0], rest[0], aimed[1], rest[1]], fourth)


def bitflags(mask, width):
    for byte in mask.to_bytes((width + 7) // 8, "little"):
        for shift in range(8):
            yield byte >> shift & 1


def swaps(x, menu):
    """One champion at one position on one card. Keep the macro assignment."""
    rows = []
    for pos, i in enumerate(menu):
        p = x.plans[i]
        for j in x.used:
            if j in menu:
                continue
            q = x.plans[j]
            if p["mode"] != q["mode"]:
                continue
            diffs = [r for r in ROLES if p["mapping"][r] != q["mapping"][r]]
            if len(diffs) != 1:
                continue
            updated = menu[:pos] + (j,) + menu[pos + 1 :]
            won = x.success(updated)
            if x.passive(updated) & ~won:
                continue
            role = diffs[0]
            old, new = p["mapping"][role], q["mapping"][role]
            rows.append(
                dict(
                    slot=pos,
                    old=old,
                    new=new,
                    id=j,
                    role=role,
                    starts=x.s["scouts"]["F"]["played"][role][new],
                    prior=len(card(x, j)["seen"]),
                )
            )
    return sorted(rows, key=lambda row: (-row["starts"], -row["prior"], row["new"], row["slot"]))


def profile(x, menu):
    won = x.success(menu)
    failures, _ = x.pressures(menu, won)
    fixes = swaps(x, menu) if failures else []
    proof = attack(x, menu, failures, [f["new"] for f in fixes])
    return dict(**cost(x, menu, won), attack=proof, swaps=fixes)


def entrants(old, x, proof):
    """Player-role records needed by the exhibited worst replies."""
    if not proof:
        return []

    def edges(last):
        mappings = x.enemy[tuple(sorted((proof["fourth"], last)))]
        return min(
            (
                tuple((r, c) for r, c in sorted(m.items()) if c not in old.s["pools"]["S"][r])
                for m in mappings
            ),
            key=lambda e: (len(e), e),
        )

    # A steal can cut every remaining card before Cloud9 locks a pair. The
    # opposing pick still needs a legal completion, even though there is no
    # per-card S5. Give a minimum sufficient set of earlier role assignments.
    counters = [o["last"] for o in proof["answers"] if o.get("counters")]
    if counters:
        additions = set().union(*(edges(c) for c in counters))
    else:
        additions = min(
            (edges(c) for c in x.responses[proof["fourth"]] if c not in proof["bans"]),
            key=lambda e: (len(e), e),
        )
    return [record(x, "S", role, c) for role, c in sorted(additions)]


def problem(config, contract, target):
    x = Window(context(config))
    x.prepare(target, contract)
    return x


def chart(x):
    return dict(
        ourPairs=x.counts[0],
        theirPairs=x.counts[1],
        replies=len(x.calls),
        classes=len(x.active_first),
        material=len(x.names),
        terminals=x.alive.bit_count(),
        available=len(x.active_first) + len(x.neutral) - 1,
        plans=len(x.plans),
        admitted=len(x.admitted),
        usable=len(x.used),
        enemyMinimum=x.s["opponentMinimum"],
    )


def scope_data(x, solver, menu):
    complete = solver.complete()
    diversity = Counter(sum(x.plans[i]["mode"] == "river" for i in m) for m in solver.menus)
    weak = sorted(set().union(*(x.preference(i)[0] for i in menu)))
    return dict(
        summary=solver.summary,
        comparisons=solver.comparisons,
        common=solver.common(),
        minimum=solver.minimum,
        lower=solver.lower if menu else None,
        count=len(solver.menus) if complete else None,
        complete=complete,
        passive=sum(not x.pressures(m)[0] for m in solver.menus) if complete else None,
        rivers=dict(diversity) if complete else None,
        weak=[record(x, "F", r, c) for r, c in weak],
        details=chart(x),
    )


# Bound both retained proofs and concurrent live work on a local judge laptop.
# Normal sessions need just the current opening and one edited alternative.
_LOCK = RLock()


def review_key(payload):
    """A selected sensitivity test may add historical one-offs and nothing else."""
    if "approvals" not in payload:
        return ()
    rows = payload["approvals"]
    msg = "Select distinct opponent roles from the one-off pool."
    if payload.get("wide") is not True or not isinstance(rows, list) or not 1 <= len(rows) <= 50:
        raise ValueError(msg)
    result = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"role", "champion"}:
            raise ValueError(msg)
        role, champion = row["role"], row["champion"]
        if not isinstance(role, str) or role not in ROLES or not isinstance(champion, str):
            raise ValueError(msg)
        if (role, champion) in result:
            raise ValueError(msg)
        result.add((role, champion))
    return tuple(sorted(result))


def add_approvals(config, x, review):
    """Rebuild the wider window after validating all selected role edges.

    The base menu has already been solved. Taking the set difference after all
    manual edits prevents a challenge from resurrecting a coach's veto.
    """
    candidate = context({**config, "opponentMinimum": 1})
    taken = set(x.prefix) | set(x.s["locked"])
    edits = config.setdefault("edits", {}).setdefault("S", {})
    for role, champion in review:
        if (
            champion in taken
            or champion in x.s["pools"]["S"][role]
            or champion not in candidate["pools"]["S"][role]
        ):
            raise ValueError("Use an available role outside the original pool.")
        edits.setdefault(role, {})[champion] = True
    return config


@lru_cache(maxsize=2)
def _build(key, contract, target, review=()):
    config = json.loads(key)
    x = problem(config, contract, target)
    engine = Books(x)
    menu = engine.solve()
    base = scope_data(x, engine, menu)
    wide = None
    alternate = None
    if menu:
        base.update(profile(x, menu))
        if x.s["opponentMinimum"] > 1:
            try:
                revised = (
                    add_approvals(config, x, review) if review else {**config, "opponentMinimum": 1}
                )
                wide = problem(revised, contract, target)
            except ValueError as ex:
                if review:
                    raise
                alternate = dict(reason=str(ex))
            if wide:
                # The player's roster, all assignments and jobs remain fixed.
                if wide.plans != x.plans:
                    raise ValueError("The two runs do not share Cloud9 role assumptions.")
                change = profile(wide, menu)
                winners = (
                    sum(wide.win(wide.success(m)) for m in engine.menus) if engine.complete() else None
                )
                free = sum(not wide.pressures(m)[0] for m in engine.menus) if engine.complete() else None
                alternate = dict(
                    **change,
                    details=chart(wide),
                    surviving=winners,
                    passive=free,
                    comparisons=wide.comparison(),
                    entrants=entrants(x, wide, change["attack"]),
                )
    return x, menu, base, wide, alternate


def opening_key(config):
    if not isinstance(config, dict):
        raise ValueError("Use a draft configuration.")
    # context() validates earlier locks and every user option. The cache key
    # includes the exact settings, not a client-supplied draft identifier.
    return json.dumps(config, sort_keys=True, separators=(",", ":"), allow_nan=False)


def sample(x, menu):
    """Find a legal rehearsal where every surviving answer has the same tactic."""
    owned = x.pool(menu)
    threat = sorted(
        (c for c in x.codes if owned & x.codes[c]), key=lambda c: (-x.s["scouts"]["F"]["counts"][c], c)
    )
    safe = x.success(menu)
    for first in threat:
        a = x.codes[first]
        if a not in x.next[0] or x.can_force(safe, a) is None:
            continue
        rows = ban_rows(x, menu, [first])
        second = next(r["name"] for r in rows if r["safe"])
        b = a | x.codes.get(second, 0)
        for third in threat:
            c = x.codes[third]
            if c not in x.next[b]:
                continue
            bans = [first, second, third]
            rows = ban_rows(x, menu, bans)
            fourth = next(r["name"] for r in rows if r["safe"])
            bans.append(fourth)
            picks = pick_rows(x, menu, bans)
            if any(row["modes"] == ["river"] for row in picks) and any(
                row["modes"] == ["side"] for row in picks
            ):
                return bans, next(row["name"] for row in picks if row["modes"] == ["side"])
    return [], None


def repair_line(x, menu, proof, ban=None):
    """Apply C14 insurance and keep the opposing moves whenever supported.

    Delaying protection to C16 can leave no admissible enemy pair. A swap,
    meanwhile, may put one of the old C9 bans on its new card. Replace those
    cuts with distinct neutral bans. When insurance removes the old opponent
    pick itself, rehearse a supported fourth pick with the fewest answers.
    """
    first, ours, third, final = proof["bans"]
    fourth = proof["fourth"]
    owned = {c for i in menu for c in x.plans[i]["pair"]}
    bans = [first]
    neutral = iter(c for c in x.neutral if c not in proof["bans"])

    def allowed(c):
        return c not in bans and x.active(sum(x.codes.get(n, 0) for n in (*bans, c)))

    if ban and first != ban:
        if ban in owned or not allowed(ban):
            raise ValueError("The protected ban is not available at turn 14.")
        bans.append(ban)
    else:
        bans.append(ours if ours not in owned else next(neutral))
    bans.append(third if allowed(third) else next(neutral))
    # Keep as much of the original line as possible. A neutral C16 always
    # leaves the same opposing pool that was available just before it.
    for candidate in (final, ours):
        if candidate in owned or not allowed(candidate):
            continue
        if not any(c not in (*bans, candidate) for c in x.responses[fourth]):
            continue
        bans.append(candidate)
        break
    if len(bans) < 4:
        bans.append(next(neutral))
    rows = pick_rows(x, menu, bans)
    return bans, fourth if any(r["name"] == fourth for r in rows) else rows[0]["name"]


def practice_bans(x, menu, mask, required_ban=None):
    """Order material bans and pick distinct neutral padding for a staff replay."""
    own = x.pool(menu)
    aim = [x.names[c] for c in subbits(mask & own)]
    others = [x.names[c] for c in subbits(mask & ~own)]
    pads = iter(sorted(x.neutral, key=lambda name: (-x.s["scouts"]["S"]["counts"][name], name)))
    while len(aim) + len(others) < 4:
        others.append(next(pads))
    if required_ban in others:
        others.remove(required_ban)
        others.insert(0, required_ban)
    while len(aim) < 2:
        aim.append(others.pop())
    return [aim[0], others[0], aim[1], others[1]]


def rehearsal_lines(x, menu, selected, universe, won, staff, required_ban):
    """Attach a verified 20-turn drill and exact removal cost to each finish.

    Preserve a staff-selected fourth pick when this plan answers it. Otherwise
    prefer a line only this rehearsal answers, then a covered ban state. Choose
    a frequently played enemy champion and use the most material bans available.
    """
    counts = x.s["scouts"]["S"]["counts"]
    order = sorted(range(len(x.calls)), key=lambda j: (-counts[x.calls[j]], x.calls[j]))
    tests = []
    for card_id in selected:
        rest = [i for i in selected if i != card_id]
        other = x.contributions(rest)
        without = won
        for bits in other:
            without &= bits
        credit = (won & ~without).bit_count()
        mine = x.coverage[card_id]
        exclusive = [universe & m & ~o for m, o in zip(mine, other)]
        total = sum(bits.bit_count() for bits in exclusive)
        source = None
        if staff and any(a["id"] == card_id and a["meets"] for a in staff["answers"]):
            source = (staff["bans"], staff["fourth"])
        supplied = bool(source)
        if not source:
            for coverage in (exclusive, mine):
                for space in (won, universe):
                    choice = next((j for j in order if coverage[j] & space), None)
                    if choice is not None:
                        index = (coverage[choice] & space).bit_length() - 1
                        source = (practice_bans(x, menu, x.bans[index], required_ban), x.calls[choice])
                        break
                if source:
                    break
        entry = dict(id=card_id, statesLost=credit, exclusive=total, staff=supplied)
        if source:
            bans, fourth = source
            answer = legal_line(x, [card_id], bans, fourth)["answers"][0]
            if not answer["meets"]:
                raise AssertionError("Practice replay does not meet the stated target")
            mask = block(x, bans)
            entry.update(
                bans=bans,
                fourth=fourth,
                last=answer["last"],
                score=answer["score"],
                enemy=answer["counters"][0]["enemy"],
                tests=answer["counters"][0]["tests"],
                alone=not x.response(rest, mask, fourth),
                inScope=bool(universe & (1 << x.index[mask])),
            )
        tests.append(entry)
    return tests


def practice(x, menu, must=(), required_ban=None, staff=None):
    """Exact allocation of 15-minute reps on the displayed book.

    The domain is held fixed as the budget changes. C9 avoids banning its
    prepared champions, and protects a specified ban if chosen. Prioritize
    coverage of the current rehearsal, then robust end states, then the
    count of distinct fourth-pick situations. This is a coverage objective,
    never an estimate of play frequency or effectiveness.
    """
    if len(menu) > 12:
        return None
    universe = x.passive(menu)
    if required_ban is not None:
        universe &= ~x.free[required_ban]
    needs = list(x.needs[c] & universe for c in x.calls)
    total = sum(v.bit_count() for v in needs)
    prefs = {i: x.preference(i) for i in menu}
    rows = []
    for slots in range(1, min(len(menu), 6) + 1):
        top = None
        for subset in combinations(menu, slots):
            if must and set(subset).isdisjoint(must):
                continue
            cover = x.contributions(subset)
            won = universe
            for mask in cover:
                won &= mask
            count = sum((mask & need).bit_count() for mask, need in zip(cover, needs))
            rank = (
                won.bit_count(),
                count,
                sum(len(prefs[i][0]) for i in subset),
                sum(prefs[i][1] for i in subset),
            )
            if not top or rank > top[0]:
                top = (rank, subset, won)
        rank, subset, won = top
        lost = universe & ~won
        # A witness for a budget cut must be recoverable with the full book.
        recoverable = lost & x.success(menu)
        example = None
        if recoverable:
            j = (recoverable & -recoverable).bit_length() - 1
            mask = x.bans[j]
            own = x.pool(menu)
            # Prefer a concrete four-ban practice line over padding wherever
            # the opponent has earlier stage appearances. Preserve the gap.
            for c in sorted(x.calls, key=lambda n: (-x.s["scouts"]["S"]["counts"][n], n)):
                if mask.bit_count() == 4:
                    break
                code = x.codes[c]
                if (own | mask) & code:
                    continue
                new = mask | code
                idx = x.index[new]
                if recoverable & (1 << idx):
                    j, mask = idx, new
            name = next(c for c in x.calls if x.needs[c] & (1 << j) and not x.response(subset, mask, c))
            example = dict(
                bans=practice_bans(x, menu, mask, required_ban),
                fourth=name,
                restore=x.response(menu, mask, name),
            )
        exercises = rehearsal_lines(x, menu, subset, universe, won, staff, required_ban)
        rows.append(
            dict(
                slots=slots,
                ids=subset,
                states=rank[0],
                situations=rank[1],
                example=example,
                exercises=exercises,
            )
        )
    return dict(states=universe.bit_count(), situations=total, rows=rows, pin=must, ban=required_ban)


def explore(payload):
    """Interactive turns 13–20 without changing the coach's original draft."""
    with _LOCK:
        config = payload.get("config", {})
        contract = payload.get("contract", "jobs")
        target = payload.get("target", 3)
        if not isinstance(contract, str) or type(target) is not int:
            raise ValueError("Choose a playbook test.")
        review = review_key(payload)
        x, menu, base, wide, alternate = _build(opening_key(config), contract, target, review)
        data = dict(base=base, wide=alternate, contract=contract, target=target, prefix=x.prefix)
        if review:
            if wide is None:
                raise ValueError("No one-off challenge for this pool.")
            data["review"] = [dict(role=role, champion=c) for role, c in review]
        if not menu:
            return data
        expanded = payload.get("wide", False)
        if type(expanded) is not bool or (expanded and wide is None):
            raise ValueError("No wider pool here.")
        scope = alternate if expanded else base
        w = wide if expanded else x
        fix = payload.get("swap")
        if fix is not None:
            if type(fix) is not int or not 0 <= fix < len(scope["swaps"]):
                raise ValueError("Choose a tested repair.")
            swap = scope["swaps"][fix]
            k = swap["slot"]
            menu = menu[:k] + (swap["id"],) + menu[k + 1 :]
        data.update(expanded=expanded, swap=fix, menu=[card(w, i) for i in menu], cost=cost(w, menu))
        bans = payload.get("bans", [])
        pick = payload.get("fourth")
        action = payload.get("demo")
        if action == "sample":
            bans, pick = sample(w, menu)
        elif action in ("attack", "ban", "swap"):
            proof = scope["attack"]
            if proof is None:
                raise ValueError("There is no unprotected line in this study.")
            if action == "attack":
                bans, pick = proof["bans"], proof["fourth"]
            else:
                name = payload.get("ban")
                if action == "ban" and name not in scope["fixes"]:
                    raise ValueError("Choose a verified ban.")
                if action == "swap" and fix is None:
                    raise ValueError("Choose a tested substitution.")
                bans, pick = repair_line(w, menu, proof, name if action == "ban" else None)
        elif action is not None:
            raise ValueError("Unknown rehearsal.")
        block(w, bans)
        data.update(bans=bans, fourth=pick)
        if len(bans) < 4:
            if pick is not None:
                raise ValueError("Complete both teams’ bans first.")
            data.update(choices=ban_rows(w, menu, bans), other=[c for c in w.neutral if c not in bans])
        else:
            data["picks"] = pick_rows(w, menu, bans)
            if pick is not None:
                data["line"] = legal_line(w, menu, bans, pick)
        must = [r["id"] for r in data.get("line", {}).get("answers", []) if r["meets"]]
        required = next((c for c in data["cost"]["fixes"] if c in bans), None)
        data["practice"] = practice(w, menu, must, required, data.get("line"))
        return data
