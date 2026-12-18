"""Loopback-only judge build. Serve just the UI bundle and explicit JSON routes."""

import argparse
import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from .assets import PUBLIC
from .draft import picks
from .lab import context, decision, metadata, opening, reveal, short_result, stress
from .series import reserve

ROOT = Path(__file__).with_name("public").resolve()


@lru_cache(maxsize=1)
def rank_benchmark():
    from .replies import benchmark

    b = benchmark()
    return {k: b[k] for k in ("primary", "success", "cloud9First")}


@lru_cache(maxsize=1)
def supported_openings():
    """Use the public prefix and default role pools. Never open the held-out four picks."""
    menu = metadata()
    supported = []
    for game in menu["cases"] + menu["defenseCases"]:
        data = decision({"id": game["id"]})
        if "plans" in data.get("result", {}) or data.get("defense", {}).get(
            "recommended"
        ):
            supported.append(game["id"])
    return supported


def api(route, config):
    if route == "/api/closing":
        from .closing_view import api as replay
        return replay(config)
    if route == "/api/anticipate":
        from .anticipate import api as anticipate
        return anticipate(config)
    if route == "/api/travel":
        from .travel import api as travel

        return travel(config)
    if route == "/api/switch":
        from .switch import api as switches

        return switches(config)
    if route == "/api/whole":
        from .whole_book import api as whole

        return whole(config)
    if route == "/api/hinge":
        from .hinge import api as hinge

        return hinge(config)
    if route == "/api/last":
        from .last_pick import api as last

        return last(config)
    if route == "/api/last-record":
        from .last_pick import reveal as reveal_last

        return reveal_last(config["id"])
    if route == "/api/partners":
        from .partners import api as partners

        return partners(config)
    if route == "/api/partners-audit":
        from .partners import audit as partner_audit, totals

        rows = partner_audit(config.get("variant", "base"))
        return {
            "drafts": len(rows),
            "series": len({r["series"] for r in rows}),
            "all": totals(rows),
            "same": totals(rows, "same"),
            "played": totals(rows, played=True),
        }
    if route == "/api/opportunity":
        from .opportunity import report as opportunities

        return opportunities(
            context(config["config"]),
            config["bench"],
            config["phase"],
            config.get("seat"),
        )
    if route == "/api/secure":
        from .secure import api as secure

        return secure(config)
    if route == "/api/returns":
        from .returns import api as replay

        return replay(config)
    if route == "/api/wave":
        from .wave import api as wave

        return wave(config)
    if route == "/api/wave-scripts":
        from .scripts import api as scripts

        return scripts(config)
    if route == "/api/wave-salvage":
        from .salvage import api as salvage

        return salvage(config)
    if route == "/api/may-bans":
        from .may_bans import api as may

        return may(config)
    if route == "/api/relay":
        from .relay_view import api as relay

        return relay(config)
    if route == "/api/qualifier":
        from .qualifier import api as qualifier

        return qualifier(config)
    if route == "/api/maokai":
        from .maokai import api as maokai

        return maokai(config)
    if route == "/api/liquid-review":
        from .liquid_review import api as liquid_review

        return liquid_review(config)
    if route == "/api/wave-counter":
        from .response_test import api as counter

        return counter(config)
    if route == "/api/wave-record":
        from .draft import REPLAYS
        from .wave import freeze

        state = freeze(config.get("id"), "default")
        return {"actions": REPLAYS[state["id"]]["actions"][14:]}
    if route == "/api/wave-audit":
        from .wave import population

        return population()
    if route == "/api/forecast":
        from .bridge import slate

        return slate()
    if route == "/api/openings":
        return supported_openings()
    if route == "/api/rank-benchmark":
        return rank_benchmark()
    if route == "/api/duties":
        from .duties import inspect

        return inspect(config)
    if route == "/api/book":
        from .pressure import explore

        return explore(config)
    if route == "/api/continuity":
        from .carry import continuity

        return continuity(config)
    if route == "/api/answer":
        from .defense import answer

        return answer(context(config), config["fourth"], config["pair"])
    if route == "/api/defense-audit":
        from .defense import audit as defensive_audit

        return defensive_audit(player_minimum=config.get("playerMinimum", 1))
    if route == "/api/audit":
        from .audit import audit

        return audit(player_minimum=config.get("playerMinimum", 1))
    if route == "/api/meta":
        return metadata()
    if route == "/api/visible-audit":
        from .visible import audit as visible_audit

        return visible_audit()
    if route == "/api/repertoire-audit":
        from .repertoire import audit as compare_openings

        return compare_openings()
    if route == "/api/repertoire":
        from .repertoire import report

        return report(config)
    if route == "/api/solve":
        from .role_gap import diagnose

        state = decision(config, with_rank=True) if config else opening()
        state = {**state, "gap": diagnose(state)}
        if "plans" in state.get("result", {}):
            from .intervention import summary
            from .repertoire import compare

            # Same pools and timing as the board. The analysis sees the
            # first 15 turns only, even when the current last ban is edited.
            target = state["result"]["floor"]
            cut = summary(state, target) if target > 0 else {}
            alternative = None
            if "rows" in cut:
                alternative = {
                    "bans": [r["ban"] for r in cut["rows"] if r["qualifying"]],
                    "required": cut["mandatory"][:1],
                    "eligible": cut["eligible"],
                }
            return {**state, "repertoire": compare(state), "lastBan": alternative}
        search = state.get("result", {}).get("search", {})
        if search and not (search["ourPairs"] and search["theirPairs"]):
            from .visible import previews

            return {**state, "visible": previews(config, state)}
        return state
    if route == "/api/ability":
        from .intervention import ability_test

        return ability_test(config)
    if route == "/api/fixed-rehearsal":
        from .intervention import fixed_rehearsal

        return fixed_rehearsal(config)
    if route == "/api/intervention":
        from .intervention import intervention

        return intervention(config)
    if route == "/api/reveal":
        from .visible import revealed_roles

        return {**reveal(config), "roles": revealed_roles(config)}
    if route == "/api/sensitivity":
        return [
            short_result({**config, "minimum": n, "opponentMinimum": n})
            for n in (1, 2, 3, 4, 5)
        ]
    if route == "/api/stress":
        return stress(config)
    if route == "/api/reserve":
        s = context(config)
        used = set(s["locked"])
        if len(s["games"][-1]) != 20:
            raise ValueError("Complete the current game first.")
        used.update(picks(s["games"][-1]))
        horizon = config["horizon"]
        if type(horizon) is not int or not 1 <= horizon <= 5 - len(s["games"]):
            raise ValueError("Choose a valid future game count.")
        return reserve(s["pools"]["F"], s["pools"]["S"], used, horizon)
    if route == "/api/fixture":
        from .evidence import synthetic_report

        return synthetic_report(cutoff=config.get("cutoff", "2026-11-01"))
    raise ValueError("Unknown analysis.")


class Handler(BaseHTTPRequestHandler):
    def respond(self, data, status=200, kind="application/json"):
        if not isinstance(data, bytes):
            data = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header(
            "Cache-Control", "no-store" if kind == "application/json" else "no-cache"
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def trusted(self):
        host = self.headers.get("Host")
        port = self.server.server_port
        return (
            host in {f"127.0.0.1:{port}", f"localhost:{port}"}
            and self.headers.get("Origin", "http://" + host) == "http://" + host
        )

    def do_GET(self):
        if not self.trusted():
            return self.respond({}, 403)
        path = urlsplit(self.path).path
        item = (ROOT / ("index.html" if path == "/" else path.lstrip("/"))).resolve()
        if (
            not item.is_relative_to(ROOT)
            or not item.is_file()
            or item.relative_to(ROOT).as_posix() not in PUBLIC
        ):
            return self.respond({}, 404)
        # Windows registry MIME mappings can label .js as text/plain.
        kind = {
            ".js": "text/javascript",
            ".css": "text/css",
            ".webp": "image/webp",
        }.get(item.suffix)
        self.respond(
            item.read_bytes(),
            kind=kind
            or mimetypes.guess_type(item.name)[0]
            or "application/octet-stream",
        )

    def do_POST(self):
        if not self.trusted() or self.headers.get_content_type() != "application/json":
            return self.respond({}, 403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= 65536:
                raise ValueError("Invalid request size.")
            config = json.loads(self.rfile.read(size))
            if not isinstance(config, dict):
                raise ValueError("Expected settings object.")
            self.respond(api(self.path, config))
        except ValueError as ex:
            self.respond(dict(error=str(ex)), 400)
        except (TypeError, KeyError, AttributeError, IndexError, RecursionError):
            self.respond(dict(error="Invalid settings."), 400)

    def log_message(self, *args):
        pass


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        opening()
        print(
            f"MĒTIS • http://127.0.0.1:{server.server_port} • Ctrl+C to close",
            flush=True,
        )
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
