"""Independent enumeration for the two-partner test. No plan cache used."""

from copy import deepcopy
from itertools import permutations
from unittest import TestCase

from metis.catalog import ROLES
from metis.draft import REPLAYS, picks, snapshot, validate
from metis.lab import context, DEFAULT
from metis.partners import Closing, VARIANTS, audit, totals
from metis.server import api


def seen(scout, seats, names, same=False):
    for g in scout["games"]:
        if same and g["seat"] != "S":
            continue
        p = g.get("players", {})
        if all(
            r in p and p[r][0] == scout["lineup"][r] and p[r][1] == name
            for name, r in zip(names, seats)
        ):
            return True
    return False


def endings(s, seat, same=False):
    """Place the three openers and any two different, available role names."""
    board = s["games"][-1]
    shown = picks(board, seat)
    blocked = set(s["locked"] + board)
    pool = s["pools"][seat]
    result = {}
    for pos in permutations(ROLES):
        if not all(v in pool[r] for v, r in zip(shown, pos)):
            continue
        for x in pool[pos[3]]:
            if x in blocked:
                continue
            for y in pool[pos[4]]:
                if y in blocked or x == y:
                    continue
                key = (x, y)
                result[key] = result.get(key, False) or seen(
                    s["scouts"][seat], pos[3:], key, same
                )
    return result


class PartnerStudy(TestCase):
    def test_openings_without_assuming_a_reply(self):
        for variant, (our, their) in VARIANTS.items():
            rows = audit(variant)
            self.assertEqual(len(rows), 43)
            self.assertEqual(len({r["series"] for r in rows}), 23)
            for row in rows:
                s = context(
                    dict(
                        id=row["id"],
                        minimum=our,
                        opponentMinimum=their,
                        sequential=True,
                    )
                )
                ours = endings(s, "F")
                for key in ("choices", "same"):
                    theirs = endings(s, "S", key == "same")
                    expected = {}
                    for (x, y), known in theirs.items():
                        if not any(x not in a and y not in a for a in ours):
                            continue
                        allies = expected.setdefault(x, set())
                        if known:
                            allies.add(y)
                    self.assertEqual(set(expected), {r["fourth"] for r in row[key]})
                    for result in row[key]:
                        x = result["fourth"]
                        names = tuple(
                            sorted(
                                y
                                for (v, y), known in theirs.items()
                                if v == x and known
                            )
                        )
                        self.assertEqual(names, result["partners"])
                        self.assertEqual(len(names) == 2, result["double"])
                        viable = names in ours and any(
                            v == x and y not in names for v, y in theirs
                        )
                        self.assertEqual(viable, result["legal"])
                        self.assertEqual(viable and ours[names], result["shown"])

    def test_selected_case_and_seat_sensitivity(self):
        result = api("/api/partners-audit", {})
        self.assertEqual(result["all"]["any"], [309, 15, 11])
        self.assertEqual(result["all"]["double"], [56, 10, 8])
        self.assertEqual(result["all"]["shown"], [1, 1, 1])
        self.assertEqual(result["all"]["holds"], [0, 0, 0])
        self.assertEqual(result["same"]["legal"], [0, 0, 0])
        self.assertEqual(result["played"]["legal"], [0, 0, 0])
        self.assertEqual(totals(audit("bothTwo"))["legal"], [0, 0, 0])
        self.assertEqual(totals(audit("bothOne"))["legal"], [2, 2, 2])
        row = next(r for r in audit() if any(c["legal"] for c in r["choices"]))
        self.assertEqual((row["id"], row["actual"]), (DEFAULT, "Naafiri"))

    def test_the_price_of_taking_both(self):
        for variant, count in (
            ("default", 0),
            ("sequential", 3),
            ("ambessa_start", 1),
            ("duelist_veto", 0),
            ("jax_start", 0),
            ("both_top_starts", 0),
        ):
            query = dict(
                variant=variant, first="Annie", second="Gragas", fourth="Wukong"
            )
            d = api("/api/partners", {"wave": query})
            self.assertEqual(
                (d["game"], d["assignments"], len(d["pairs"])), (3, 68, 60)
            )
            self.assertEqual(d["matchingTurn"], 0)
            self.assertEqual(len(d["opposing"]), 3)
            self.assertEqual(d["strict"]["partners"], ())
            self.assertTrue(all(g["seat"] == "F" for g in d["opposing"]))
            kills = [r for r in d["pairs"] if not r["still"]]
            self.assertEqual(len(kills), 1)
            both = kills[0]
            self.assertEqual(both["names"], ("Ambessa", "K'Sante"))
            self.assertEqual(
                both["replies"], ["Camille", "Jax", "Jayce", "Shen", "Sylas", "Yorick"]
            )
            self.assertEqual(
                [g["at"][:10] for g in both["seats"][0]["earlier"]],
                ["2026-02-15", "2026-04-25"],
            )
            self.assertFalse(both["holds"])
            self.assertEqual(sum(p["holds"] for p in d["pairs"]), count)
            if variant == "sequential":
                trial = both["seats"][0]["table"][0]
                self.assertEqual(trial["solo"], "K'Sante")
                self.assertEqual(trial["tools"]["reset"], ("Lulu",))
                self.assertTrue(all(r["miss"] == ["exit"] for r in trial["checks"]))
                self.assertTrue(all(not r["shown"] for r in d["pairs"] if r["holds"]))
            for p in d["pairs"]:
                for last in p["replies"]:
                    validate(
                        snapshot(DEFAULT)[:-1]
                        + [d["prefix"] + ["Wukong", *p["names"], last]]
                    )

    def test_changed_lineup_and_flex_do_not_combine_history(self):
        s = context({"opponentMinimum": 1})
        original = deepcopy(s)
        table = Closing(s)
        self.assertEqual(table.row("Wukong")["partners"], ("Ambessa", "K'Sante"))
        table.report("Wukong")
        self.assertEqual(s, original)
        s["scouts"]["F"]["lineup"]["Top"] = "Other player"
        row = Closing(s).row("Wukong")
        self.assertTrue(row["legal"])
        self.assertFalse(row["shown"])
        s["scouts"]["S"]["lineup"]["Jungle"] = "Other jungler"
        self.assertFalse(Closing(s).row("Wukong")["double"])

    def test_seat_switch_and_partial_drafts(self):
        state = context({})
        changed = deepcopy(state)
        changed["first"] = changed["scouts"]["S"]["team"]
        table = Closing(changed)
        self.assertEqual((table.first, table.second), ("S", "F"))
        state["games"][-1] = [*state["games"][-1], "Wukong"]
        table = Closing(state)
        self.assertEqual(table.report()["fourth"], "Wukong")
        with self.assertRaises(ValueError):
            table.report("Naafiri")
        for n in (2, 15, 18, 19, 20):
            with self.assertRaises(ValueError):
                Closing({**state, "games": [REPLAYS[DEFAULT]["actions"][:n]]})

    def test_literal_ban_branches_and_coupled_co_starts(self):
        for variant in (
            "sequential",
            "gragas_no_start",
            "jax_start",
            "duelist_veto",
            "ambessa_start",
            "yunara_clear",
        ):
            query = dict(
                first="Annie", second="Gragas", fourth="Wukong", variant=variant
            )
            literal = api("/api/partners", {"branch": query})
            self.assertEqual(literal, api("/api/partners", {"wave": query}))
            h = api("/api/hinge", query)
            matching = {tuple(r["pair"]) for r in h["line"]["answers"] if r["works"]}
            self.assertEqual(
                matching, {r["names"] for r in literal["pairs"] if r["holds"]}
            )
            self.assertEqual(literal["public"][1], ["Neeko", "Viktor", "Ezreal"])
            self.assertEqual(literal["duel"], variant == "duelist_veto")
        for extra, n in [([], 3), (["Ambessa"], 1), (["Jax"], 0)]:
            result = api(
                "/api/partners",
                {
                    "wave": dict(
                        first="Annie",
                        second="Gragas",
                        fourth="Wukong",
                        variant="yunara_clear",
                        extra=extra,
                    )
                },
            )
            self.assertEqual(sum(p["holds"] for p in result["pairs"]), n)
            self.assertEqual(result["starts"]["Top"]["Twisted Fate"], 1)
            self.assertFalse(result["staged"])
            for p in result["pairs"]:
                for c in p["replies"]:
                    self.assertTrue(result["enemyLineups"][c])
        for a in ("Jax", "Shen", "Xin Zhao", "Ahri"):
            menu = api(
                "/api/partners",
                {"branch": dict(first="Jayce", second=a, fourth="Wukong")},
            )
            self.assertEqual(menu["prefix"][-1], a)
            for p in menu["pairs"]:
                self.assertEqual(
                    p["witnessed"],
                    any(t["passes"] and t["earlier"] for t in p["seats"]),
                )
                for m in p["seats"]:
                    for r in m["table"]:
                        for trial in r["checks"]:
                            self.assertEqual(trial["enemy"]["start"], trial["starts"])
        for bad in [
            dict(id=True),
            dict(id=-1),
            dict(variant="none"),
            dict(first="Gnar"),
            dict(fourth="Lulu"),
            dict(second="Jayce"),
            dict(unknown=1),
        ]:
            with self.assertRaises(ValueError):
                api("/api/partners", {"branch": bad})
