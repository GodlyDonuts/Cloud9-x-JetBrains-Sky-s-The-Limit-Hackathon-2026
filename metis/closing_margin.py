"""Explain the frozen turn-17 ranker's additive score on the same opening."""

from __future__ import annotations

from base64 import b85decode
from functools import lru_cache
import json
from lzma import FILTER_LZMA2, FORMAT_RAW, decompress
from math import fsum
from struct import Struct

from .closing import FEATURES
from .closing_trial import DATA, WEIGHTS
from .role_transfer import file_sha256, object_sha256

# Each column in the frozen model is counted once. The original feature order
# remains the order for the full-precision score and its ranking tie-break.
GROUPS = (
    (
        "Open role",
        "role_log simple_log role_match simple_match lane_recent lane_all lane_last seen_field",
    ),
    (
        "Field and patch",
        "picks_all picks_42 picks_14 season patch league_42 league_year",
    ),
    (
        "Draft timing and bans",
        "closer_all last_all closer_42 last_42 second_all bans_42 bans_14 bans_all "
        "expired_first expired_second",
    ),
    (
        "Team and player history",
        "lane_team lane_player seen_player seen_team team_all own_year own_42 own_14 "
        "own_last ban_against self_ban",
    ),
    (
        "Picks on this board",
        "their_picks risk_picks risk risk_priority allies enemies ally_excess ally_high "
        "ally_low enemy_excess enemy_high enemy_low team_allies allies_42 enemies_42 "
        "counter lane_opponent",
    ),
    (
        "Fourth-pick pairings",
        "duo duo_late duo_late_42 duo_both team_duo foreign_duo imported",
    ),
)
LABELS = tuple(label for label, _ in GROUPS)
COLUMNS = tuple(tuple(FEATURES.index(k) for k in keys.split()) for _, keys in GROUPS)
if sorted(i for columns in COLUMNS for i in columns) != list(range(len(FEATURES))):
    raise ValueError("Closing score groups must partition the model.")

ARCHIVE = DATA / "closing-margins.json"
DIGEST = "66a27e70448bdb03fe7d4ce0959411c574a16215f5ff38226f515941c2207ff8"
FORMAT = "metis-closing-margin-v1"
RECORD = Struct(f"<B{len(GROUPS) + 1}d")
FILTER = dict(id=FILTER_LZMA2, preset=6, dict_size=16384, lc=0, pb=0)


def board_rankings(board, weights):
    """Return each candidate's score and its six additive components, in rank order."""
    if board.op.cutoff != board.history.clock or len(weights) != len(FEATURES):
        raise ValueError("Use a current board and the fitted closing weight vector.")
    values = []
    for name, features in zip(board.options, board.matrix()):
        weighted = tuple(w * value for w, value in zip(weights, features))
        score = fsum(weighted)
        parts = tuple(fsum(weighted[i] for i in indices) for indices in COLUMNS)
        values.append((name, score, parts))
    return sorted(values, key=lambda row: (-row[1], row[0]))


def _contrast(rows, a, b):
    positions = {
        name: (i, score, parts) for i, (name, score, parts) in enumerate(rows, 1)
    }
    if (
        not isinstance(a, str)
        or not isinstance(b, str)
        or a not in positions
        or b not in positions
    ):
        raise ValueError("Choose champions in the model's candidate pool at turn 17.")
    ra, score_a, parts_a = positions[a]
    rb, score_b, parts_b = positions[b]
    factors = [
        dict(label=label, value=x - y) for label, x, y in zip(LABELS, parts_a, parts_b)
    ]
    return dict(
        a=a,
        b=b,
        rankA=ra,
        rankB=rb,
        gap=score_a - score_b,
        factors=sorted(factors, key=lambda factor: -abs(factor["value"])),
    )


def board_contrast(board, weights, a, b):
    """Explain two names on a working model Board before its chronology moves."""
    return _contrast(board_rankings(board, weights), a, b)


@lru_cache(maxsize=1)
def _archive():
    from .anticipate import INDEX
    from .closing_view import CLOUD9, FORECAST

    if file_sha256(ARCHIVE) != DIGEST:
        raise ValueError("Closing score archive changed.")
    raw = json.loads(ARCHIVE.read_bytes())
    bindings = dict(
        trial=FORECAST,
        cloud9=CLOUD9,
        history=INDEX,
        weights=WEIGHTS,
        groups=object_sha256(GROUPS),
    )
    if raw["format"] != FORMAT or raw["bindings"] != bindings:
        raise ValueError("Closing scores do not match the frozen model and replays.")
    return tuple(raw["champions"]), raw["rows"]


def _decode(packed, names):
    raw = decompress(b85decode(packed), format=FORMAT_RAW, filters=[FILTER])
    # Each byte position occupies a plane so similar values compress together.
    size, remainder = divmod(len(raw), RECORD.size)
    if remainder or not size:
        raise ValueError("Incomplete closing score row.")
    planes = [raw[i : i + size] for i in range(0, len(raw), size)]
    records = bytes(byte for row in zip(*planes) for byte in row)
    return tuple(
        (names[n], score, tuple(parts))
        for n, score, *parts in RECORD.iter_unpack(records)
    )


@lru_cache(maxsize=1)
def _replication():
    from .challenge_records import FORECAST

    path = DATA / "challenge-margins.json"
    if (
        file_sha256(path)
        != "e90a111bb780cd011dc29fddf9f45bf455ae3338bd5be1193f6957c1c6d9a5bd"
    ):
        raise ValueError("Replication score archive changed.")
    raw = json.loads(path.read_bytes())
    expected = dict(forecasts=FORECAST, groups=object_sha256(GROUPS), weights=WEIGHTS)
    if raw["format"] != FORMAT or raw["bindings"] != expected:
        raise ValueError("Replication scores do not match the frozen ranking.")
    return tuple(raw["champions"]), raw["rows"]


@lru_cache(maxsize=32)
def _cached_row(key):
    names, rows = _replication() if key.startswith("r") else _archive()
    if key not in rows:
        raise ValueError("Choose an available replay.")
    return _decode(rows[key], names)


def _row(key):
    if type(key) is not str:
        raise ValueError("Choose an available replay.")
    return _cached_row(key)


def options(key: str) -> list[str]:
    """Return all turn-17 model candidates in alphabetical order."""
    return sorted(name for name, _, _ in _row(key))


def ranked(key: str) -> list[str]:
    """Return the complete frozen model order, highest score first."""
    return [name for name, _, _ in _row(key)]


def contrast(key: str, a: str, b: str) -> dict:
    """Return the score gap and signed contributions for a versus b."""
    return _contrast(_row(key), a, b)
