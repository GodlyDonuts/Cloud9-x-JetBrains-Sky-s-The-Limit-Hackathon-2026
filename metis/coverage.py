"""Exact maximum coverage over the last picks worth rehearsing at a fixed S4."""

from collections import defaultdict


def practice_menu(replies, counts, slots=6):
    """One bit per scored opposing finish. No distribution over tactics or picks.

    At equal coverage, rehearse fewer answers, then prefer more team experience.
    If two menus cover the exact same bit set only the cheaper one can ever help
    a future extension. Iterate champions once so this dominance is valid.
    """
    scored = [r for r in replies if r["hidden"] is not None]
    if not scored:
        return []
    masks = defaultdict(int)
    for i, row in enumerate(scored):
        for c in row["optimalLast"]:
            masks[c] |= 1 << i

    def cost(menu):
        return len(menu), -sum(counts.get(c, 0) for c in menu), menu

    states = {0: ()}
    for champion, hits in sorted(masks.items()):
        for mask, menu in list(states.items()):
            if len(menu) >= slots or hits | mask == mask:
                continue
            new = (*menu, champion)
            combined = mask | hits
            if combined not in states or cost(new) < cost(states[combined]):
                states[combined] = new
            # Keep extreme custom pools responsive. No greedy approximation is
            # silently substituted, and the draft result remains inspectable.
            if len(states) > 60000:
                return []
    ranked = sorted(states.items(), key=lambda item: (-item[0].bit_count(), cost(item[1])))
    ladder = []
    for k in range(1, slots + 1):
        mask, menu = next((m, x) for m, x in ranked if len(x) <= k)
        ordered = sorted(menu, key=lambda c: (-masks[c].bit_count(), -counts.get(c, 0), c))
        drills = []
        for c in ordered:
            others = 0
            for alt in menu:
                if alt != c:
                    others |= masks[alt]
            unique = masks[c] & ~others
            # Every chosen champion has a witness: otherwise a smaller menu wins.
            cases = [r for i, r in enumerate(scored) if unique & (1 << i)]
            example = max(cases, key=lambda r: (r["ambiguity"], r["hidden"], -len(r["optimalLast"])))
            drills.append(
                dict(
                    champion=c,
                    unique=len(cases),
                    pair=example["pair"],
                    hidden=example["hidden"],
                    ambiguity=example["ambiguity"],
                )
            )
        ladder.append(
            dict(
                slots=k,
                covered=mask.bit_count(),
                total=len(scored),
                menu=ordered,
                drills=drills,
                miss=next((r["pair"] for i, r in enumerate(scored) if not mask & (1 << i)), None),
            )
        )
    return ladder
