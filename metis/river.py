"""Build the retrospective replay layer after evaluating the fourth-player cue.

The renderer may use a post-hoc example, the kill clock and the detector samples.
They are purposefully unavailable to movement.features and movement.study.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict
from pathlib import Path

from .movement import EVENTS, OBJECTIVES, Moment, csv_rows, presence, verdict

STEP = 2


def film_links(directory: Path, cohort):
    vod = {
        s["GameId"]: s for s in csv_rows(directory / "vod_manifest.csv") if s["set"] == "core_worlds2025"
    }
    segments = defaultdict(list)
    for s in csv_rows(directory / "clock_segments.csv"):
        if s["live"] == "True":
            segments[s["name"]].append([float(s[k]) for k in ("vod_start_s", "vod_end_s", "offset_s")])
    for m in cohort:
        record = vod[m.game.source_id]
        if (
            not re.fullmatch("[a-zA-Z0-9_-]{11}", record["youtube_id"])
            or record["RiotPlatformGameId"] != m.game.game
        ):
            raise ValueError("Mismatched public broadcast identifier")
        name = re.sub(r"[^A-Za-z0-9_-]", "_", m.game.source_id)
        offsets = [
            m.minute * 60 - delta
            for start, end, delta in segments[name]
            if start <= m.minute * 60 - delta <= end
        ]
        if len(offsets) == 1:
            # The upstream builder requests 5 s pre-roll. Cuts can snap to a key
            # frame. Back up an additional 12 seconds and ask for a HUD check.
            start = max(0, int(record["start_s"]) - 5)
            yield m.key, (record["youtube_id"], max(0, math.floor(start + offsets[0]) - 12))


def clock_notes(directory: Path):
    """Only accessed after the study. An absent kill time stays unknown."""
    for r in csv_rows(directory / "objective_spawns.csv"):
        if r["event"] != EVENTS[1] or r["objective"] not in OBJECTIVES:
            continue
        key = f"{r['RiotPlatformGameId']}-{OBJECTIVES[r['objective']]}{r['idx']}"
        yield key, float(r["kill_s"]) if r["kill_s"] else None


def samples(directory: Path, cohort: list[Moment]):
    """Sparse detector samples at two-second grid points, no gap filling.

    Batch filter in Arrow to avoid materializing millions of Python objects.
    Select a single shared frame per tick, breaking a tie toward the earlier
    observation. Missing, held or interpolated positions stay absent.
    """
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    ids = sorted({m.game.game for m in cohort})
    keys = pa.array(ids)
    stride = 100000
    desired = sorted(
        {
            ids.index(m.game.game) * stride + second
            for m in cohort
            for second in range(m.minute * 60 + STEP, (m.minute + 1) * 60, STEP)
        }
    )
    wanted = pa.array(desired, type=pa.int64())
    samples = {}
    stamps = {}
    track = pq.ParquetFile(directory / "minimap_tracks_2fps.parquet")
    for b in track.iter_batches(columns=["RiotPlatformGameId", "game_s", "pid", "x", "y", "state", "k"]):
        ix = pc.cast(pc.index_in(b.column(0), value_set=keys), pa.int64())
        t = b.column(1)
        secs = pc.round(t)
        code = pc.add(pc.multiply(ix, stride), pc.cast(secs, pa.int64()))
        mask = pc.and_(
            pc.less_equal(pc.abs(pc.subtract(t, secs)), 0.26), pc.is_in(code, value_set=wanted)
        )
        for r in b.filter(mask).to_pylist():
            sec = r["game_s"]
            key = (r["RiotPlatformGameId"], round(sec))
            priority = (abs(round(sec) - sec), sec, r["k"])
            if key not in stamps or priority < stamps[key]:
                samples[key] = {}
                stamps[key] = priority
            if stamps[key] != priority or r["state"] != "det":
                continue
            x, y, pid = r["x"], r["y"], r["pid"]
            if not (1 <= pid <= 10 and 0 <= x <= 15000 and 0 <= y <= 15000):
                continue
            positions = samples[key]
            positions[pid] = None if pid in positions else (round(x), round(y))
    return {key: [row.get(i) for i in range(1, 11)] for key, row in samples.items()}


def point(p):
    return [int(x) if x == int(x) else round(x, 3) for x in p] if p else None


def exemplar(m):
    """Post-hoc prompt, never interpreted as a score or a live selection rule.

    Start at the first upper-river setup with exactly a minute to spawn, some
    players already on each side, tied counts and a clear late split under all
    three radii. No game identifiers or outcomes are shipped as constants.
    """
    if m.objective == "Dragon" or m.minute * 60 + 60 != m.spawn or None in m.after:
        return False
    a, b = [presence(m.cue[i : i + 5], m.site, 3000)[0] for i in (0, 5)]
    outcomes = [
        tuple(verdict(presence(m.after[i : i + 5], m.site, r)) for i in (0, 5))
        for r in (2500, 3000, 3500)
    ]
    return a == b > 0 and len(set(outcomes)) == 1 and sum(outcomes[0]) == 1


def archive(directory: Path, cohort: list[Moment]):
    replay = [m for m in cohort if m.game.event == EVENTS[1] and m.complete]
    recordings = dict(film_links(directory, replay))
    times = dict(clock_notes(directory))
    detections = samples(directory, replay)
    intro = next((i for i, m in enumerate(replay) if exemplar(m)), None)
    results = []
    for m in replay:
        g = m.game
        results.append(
            {
                "key": m.key,
                "date": g.date[:10],
                "teams": g.teams,
                "game": g.map_no,
                "minute": m.minute,
                "kind": m.objective,
                "ordinal": m.number,
                "site": m.site,
                "spawn": round(m.spawn, 3),
                "kill": times[m.key],
                "vod": recordings.get(m.key),
                "cue": list(map(point, m.cue)),
                "after": list(map(point, m.after)),
                "estimates": [
                    detections.get((g.game, t))
                    for t in range(m.minute * 60 + STEP, (m.minute + 1) * 60, STEP)
                ],
            }
        )
    return {"step": STEP, "intro": intro, "records": results}
