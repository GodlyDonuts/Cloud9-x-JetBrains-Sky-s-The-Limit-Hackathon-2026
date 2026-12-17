"""Offline pre-match exercise about opening bans that expire between games.

Keep outcomes in a separate projection. Never let the list of scored names,
annotations about actual choices, or the illustration labels reach the client
through the input route. This is a replay exercise, not an exam security layer.
"""

from __future__ import annotations

from functools import lru_cache
from math import log1p
from pathlib import Path
import json

from .ban_release import FEATURES, HISTORY, SERIES

SOURCE = Path(__file__).with_name("open")
IDENTITY = ("event", "series", "at", "game", "club", "other", "seat", "color")
PREFIX = IDENTITY + (
    "ref",
    "patch",
    "freeze",
    "latest",
    "choices",
    "current_bans",
    "previous_bans",
    "swapped",
    "prior_late",
    "released",
    "prior_picks",
    "warnings",
)
AUDIT = (
    "counts",
    "intervals",
    "verdict",
    "credit",
    "source",
    "interpretation",
    "coverage",
    "forecast_sha256",
)


def fields(source, keys):
    return {k: source[k] for k in keys}


@lru_cache(maxsize=1)
def _archive():
    a = json.loads((SOURCE / "releases.json").read_bytes())
    features = json.loads((SOURCE / "release-inputs.json").read_bytes())
    weights = json.loads((SOURCE / "release-weights.json").read_bytes())
    if weights["features"] != list(FEATURES):
        raise ValueError("The coefficient columns have changed.")
    menu = []
    special = {}
    for i, (r, matrix) in enumerate(zip(a["decisions"], features, strict=True), 1):
        key = [r["ref"], r["seat"]]
        if [matrix["ref"], matrix["seat"]] != key or len(matrix["counts"]) != r[
            "choices"
        ]:
            raise ValueError("Misaligned forecast inputs.")
        menu.append({"id": i, **fields(r, IDENTITY)})
        for name, sample in a["illustrations"].items():
            if key == sample:
                special[name] = i
    return a, features, weights["coefficients"], menu, special


@lru_cache(maxsize=12)
def _projection(index):
    _, inputs, weights, _, _ = _archive()
    return rank(inputs[index]["counts"], weights)


def rank(counts, weights):
    """Reapply the fixed coefficients to a single seat's outcome-free counts."""
    series = weights["series"]
    history = weights["history"]
    pivot = len(HISTORY)
    signals = {}
    scores = {}
    for name in sorted(counts):
        raw = counts[name]
        if len(raw) != len(FEATURES):
            raise ValueError("Invalid forecast row.")
        prior = tuple(raw[pivot:])
        earlier = tuple(log1p(n) for n in raw[:pivot])
        total = round(
            sum(a * b for a, b in zip(earlier + prior, series, strict=True)), 6
        )
        base = round(sum(a * b for a, b in zip(earlier, history, strict=True)), 6)
        delta = sum(a * b for a, b in zip(prior, series[pivot:], strict=True))
        # As in the locked report, subtract the contributions *after* score rounding.
        scores[name] = (base, total, round(total - delta, 6))
        if any(prior):
            signals[name] = {k: v for k, v in zip(SERIES, prior) if v}
    return scores, signals


def ordered(scores, col, exclude=()):
    def key(c):
        return scores[c][2 if c in exclude else col]

    return sorted(scores, key=key, reverse=True)


def project(row, index, mask):
    scores, signals = _projection(index)
    if (
        not isinstance(mask, list)
        or not all(isinstance(c, str) and c in signals for c in mask)
        or len(mask) != len(set(mask))
    ):
        raise ValueError("Select distinct champions with earlier bans in this series.")
    history = ordered(scores, 0)
    full = ordered(scores, 1)
    if (
        history[:3] != row["warnings"]["history"]
        or full[:3] != row["warnings"]["series"]
    ):
        raise ValueError("The rankings disagree with the locked forecasts.")
    return {
        **fields(row, PREFIX),
        "history": history,
        "full": full,
        "without": ordered(scores, 2),
        "projection": ordered(scores, 1, set(mask)),
        "signals": signals,
        "mask": sorted(mask),
    }


def api(payload):
    """Number decisions from one. A result always needs a deliberate reveal."""
    if not isinstance(payload, dict):
        raise ValueError("Choose a draft.")
    a, inputs, _, menu, special = _archive()
    op = payload.get("mode", "open")
    if op == "audit" and set(payload) == {"mode"}:
        return fields(a, AUDIT)
    if op == "menu" and set(payload) == {"mode"}:
        return {"rows": menu}
    allowed = {"mode", "id", "choice"} if op == "reveal" else {"mode", "id", "mask"}
    if op not in ("open", "reveal") or set(payload) - allowed:
        raise ValueError("Unknown draft command.")
    key = payload.get("id", special["gain"])
    if type(key) is not int or not 1 <= key <= len(menu):
        raise ValueError("Unknown decision number.")
    if op == "reveal" and "id" not in payload:
        raise ValueError("Choose the decision to reveal.")
    index = key - 1
    r = a["decisions"][index]
    if op == "open":
        featured = [special["gain"], special["loss"]]
        return {
            "id": key,
            "total": len(menu),
            "featured": key in featured,
            "partner": featured[1] if key == featured[0] else featured[0],
            **project(r, index, payload.get("mask", [])),
        }
    choice = payload.get("choice")
    if choice is not None and (
        not isinstance(choice, str) or choice not in inputs[index]["counts"]
    ):
        raise ValueError("Choose one of the available champions.")
    return {
        "id": key,
        "choice": choice,
        "correct": None if choice is None else choice in r["picks"],
        "totals": {
            key: a["counts"]["all"]["hits"][key] for key in ("series", "ban_history")
        },
        "example": next((k for k, v in special.items() if v == key), None),
        **fields(r, ("picks", "opposing", "hits", "top3", "missing")),
    }
