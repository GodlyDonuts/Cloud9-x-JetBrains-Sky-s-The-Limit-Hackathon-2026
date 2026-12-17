"""Chronological evaluation of regional draft-pattern adoption."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import sys
import time

METHOD = "regional-transfer-v1"
BASELINES = ("regional_transfer", "target_history", "never_adopts")


@dataclass(frozen=True)
class Series:
    id: str
    started_at: datetime
    ended_at: datetime
    available_at: datetime
    patch: str
    region: str
    team: str
    roster: str
    valid: bool
    opportunities: dict


def _identifier(value, name):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{name} must be a nonblank string without surrounding whitespace")
    return value


def _instant(value, name):
    if not isinstance(value, str) or not value.endswith("Z") or "T" not in value:
        raise ValueError(f"{name} must be an ISO 8601 UTC timestamp ending in Z")
    try:
        return datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError(f"{name} must be an ISO 8601 UTC timestamp ending in Z") from exc


def _utc(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _digest(value):
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _keys(value, expected, name):
    if not isinstance(value, dict) or value.keys() != set(expected.split()):
        raise ValueError(f"{name} must have these fields: {expected}")


def _protocol(value):
    _keys(value, "study_id evidence_kind training_start cutoff horizon_days readout_at opportunity_rule thresholds candidates", "protocol")
    _identifier(value["study_id"], "study_id")
    start = _instant(value["training_start"], "training_start")
    cutoff = _instant(value["cutoff"], "cutoff")
    readout = _instant(value["readout_at"], "readout_at")
    _identifier(value["opportunity_rule"], "opportunity_rule")
    if value["evidence_kind"] not in ("synthetic", "observed"):
        raise ValueError("evidence_kind must be synthetic or observed")
    horizon_days = value["horizon_days"]
    if type(horizon_days) is not int or not 1 <= horizon_days <= 3650:
        raise ValueError("horizon_days must be an integer in 1..3650")
    try:
        end = cutoff + timedelta(days=horizon_days)
    except OverflowError as exc:
        raise ValueError("horizon_end is out of range") from exc
    if not start < cutoff < end <= readout:
        raise ValueError("Expected training_start < cutoff < horizon_end <= readout_at")

    thresholds = value["thresholds"]
    minimums = "source_min_opportunities target_history_min_opportunities holdout_min_opportunities adoption_min_series"
    rates = "source_min_rate novelty_max_rate adoption_min_rate max_unknown_fraction alpha"
    _keys(thresholds, f"{minimums} {rates}", "thresholds")
    for name in minimums.split():
        item = thresholds[name]
        if type(item) is not int or item < 1:
            raise ValueError(f"{name} must be a positive integer")
    for name in rates.split():
        item = thresholds[name]
        if type(item) not in (int, float) or not 0 <= item <= 1:
            raise ValueError(f"{name} must be between 0 and 1")
    if not thresholds["novelty_max_rate"] < thresholds["adoption_min_rate"] < 1:
        raise ValueError("Expected novelty_max_rate < adoption_min_rate < 1")
    if not 0 < thresholds["alpha"] < 1:
        raise ValueError("alpha must be strictly between 0 and 1")

    candidates = value["candidates"]
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates must be a nonempty array")
    ids = set()
    definitions = set()
    for candidate in candidates:
        fields = "id label pattern patch roles source_region target_region target_team target_roster"
        _keys(candidate, fields, "candidate")
        for name in fields.split():
            if name != "roles":
                _identifier(candidate[name], f"candidate {name}")
        roles = candidate["roles"]
        if not isinstance(roles, list) or not roles:
            raise ValueError("candidate roles must be a nonempty array")
        for role in roles:
            _identifier(role, "candidate role")
        if len(set(roles)) != len(roles):
            raise ValueError("candidate roles must be unique")
        if candidate["target_region"] == candidate["source_region"]:
            raise ValueError("source and target must be different regions")
        definition = (
            candidate["pattern"], candidate["patch"], tuple(sorted(roles)), candidate["source_region"],
            candidate["target_region"], candidate["target_team"], candidate["target_roster"],
        )
        if candidate["id"] in ids or definition in definitions:
            raise ValueError("candidate ids and definitions must be unique")
        ids.add(candidate["id"])
        definitions.add(definition)
    return start, cutoff, end, readout


def _series(rows, protocol):
    if not isinstance(rows, list):
        raise ValueError("Expected a JSON array of whole-series records")
    candidate_ids = {item["id"] for item in protocol["candidates"]}
    ids = set()
    result = []
    for row in rows:
        fields = "id evidence_kind started_at ended_at available_at patch region team roster valid opportunities"
        _keys(row, fields, "series")
        for name in ("id", "patch", "region", "team", "roster"):
            _identifier(row[name], f"series {name}")
        if row["id"] in ids:
            raise ValueError(f"Duplicate series id: {row['id']}")
        ids.add(row["id"])
        if row["evidence_kind"] != protocol["evidence_kind"]:
            raise ValueError("Series evidence_kind must match protocol evidence_kind")
        if type(row["valid"]) is not bool or not isinstance(row["opportunities"], dict):
            raise ValueError("Series valid must be boolean and opportunities must be an object")
        started = _instant(row["started_at"], "started_at")
        ended = _instant(row["ended_at"], "ended_at")
        available = _instant(row["available_at"], "available_at")
        if not started < ended <= available:
            raise ValueError("Expected series started_at < ended_at <= available_at")
        for candidate_id, opportunity in row["opportunities"].items():
            if candidate_id not in candidate_ids:
                raise ValueError(f"Opportunity has an unregistered candidate id: {candidate_id}")
            _keys(opportunity, "state adopted reference", "opportunity")
            _identifier(opportunity["reference"], "opportunity reference")
            state = opportunity["state"]
            adopted = opportunity["adopted"]
            if state not in ("playable", "blocked", "unknown"):
                raise ValueError("Opportunity state must be playable, blocked or unknown")
            if adopted is not None and (state != "playable" or type(adopted) is not bool):
                raise ValueError("Only playable opportunities may have a boolean adoption outcome")
        result.append(Series(
            row["id"], started, ended, available, row["patch"], row["region"], row["team"],
            row["roster"], row["valid"], row["opportunities"],
        ))
    return sorted(result, key=lambda series: (series.started_at, series.id))


def _partition(series, start, stop, observed_by):
    counts = dict(outside_window=0, crosses_boundary=0, unavailable_at_snapshot=0, invalid_feed=0)
    kept = []
    for item in series:
        if item.ended_at <= start or item.started_at >= stop:
            counts["outside_window"] += 1
        elif item.started_at < start or item.ended_at > stop:
            counts["crosses_boundary"] += 1
        elif item.available_at > observed_by:
            counts["unavailable_at_snapshot"] += 1
        elif not item.valid:
            counts["invalid_feed"] += 1
        else:
            kept.append(item)
    counts["admitted_series"] = len(kept)
    return kept, counts


def _wilson(success, total):
    if not total:
        return None
    z = 1.959963984540054
    rate = success / total
    denominator = 1 + z * z / total
    center = (rate + z * z / (2 * total)) / denominator
    radius = z * math.sqrt((rate * (1 - rate) + z * z / (4 * total)) / total) / denominator
    return [max(0.0, center - radius), min(1.0, center + radius)]


def _summary(series, candidate, side):
    counts = Counter()
    examples = {"adopted": [], "not_adopted": [], "blocked": [], "unknown": []}
    for item in series:
        if side == "source":
            if item.region != candidate["source_region"]:
                continue
        elif item.region != candidate["target_region"] or item.team != candidate["target_team"]:
            continue
        if item.patch != candidate["patch"]:
            counts["patch_mismatch"] += 1
            continue
        if side == "target" and item.roster != candidate["target_roster"]:
            counts["roster_mismatch"] += 1
            continue
        opportunity = item.opportunities.get(candidate["id"])
        if opportunity is None:
            counts["missing_annotation"] += 1
            category = "unknown"
        elif opportunity["state"] == "blocked":
            category = "blocked"
        elif opportunity["adopted"] is None:
            category = "unknown"
            if opportunity["state"] == "playable":
                counts["missing_outcome"] += 1
            else:
                counts["unknown_playability"] += 1
        else:
            category = "adopted" if opportunity["adopted"] else "not_adopted"
        counts[category] += 1
        if len(examples[category]) < 3:
            examples[category].append({
                "series_id": item.id, "team": item.team, "roster": item.roster,
                "reference": opportunity["reference"] if opportunity else None,
            })
    adoptions = counts["adopted"]
    opportunities = adoptions + counts["not_adopted"]
    classifiable = opportunities + counts["blocked"]
    matching = classifiable + counts["unknown"]
    return {
        "adoptions": adoptions, "opportunities": opportunities,
        "rate": adoptions / opportunities if opportunities else None,
        "interval": _wilson(adoptions, opportunities), "matching_series": matching,
        "blocked": counts["blocked"], "unknown": counts["unknown"],
        "unknown_fraction": counts["unknown"] / matching if matching else None,
        "missing_annotation": counts["missing_annotation"], "missing_outcome": counts["missing_outcome"],
        "unknown_playability": counts["unknown_playability"], "patch_mismatch": counts["patch_mismatch"],
        "roster_mismatch": counts["roster_mismatch"], "examples": examples,
    }


def _adequate(summary, minimum, max_unknown):
    return summary["opportunities"] >= minimum and summary["unknown_fraction"] <= max_unknown


def _threshold_met(summary, thresholds):
    return (
        summary["adoptions"] >= thresholds["adoption_min_series"]
        and summary["rate"] >= thresholds["adoption_min_rate"]
    )


def freeze(protocol, history):
    """Lock a preregistered protocol and forecasts using only historical series."""
    start, cutoff, end, _ = _protocol(protocol)
    ordered = _series(history, protocol)
    if any(item.started_at >= cutoff for item in ordered):
        raise ValueError("Historical input contains a series starting at or after cutoff")
    series, exclusions = _partition(ordered, start, cutoff, cutoff)
    thresholds = protocol["thresholds"]
    max_unknown = thresholds["max_unknown_fraction"]
    forecasts = []
    for candidate in protocol["candidates"]:
        source = _summary(series, candidate, "source")
        target = _summary(series, candidate, "target")
        source_ready = _adequate(source, thresholds["source_min_opportunities"], max_unknown)
        target_ready = _adequate(target, thresholds["target_history_min_opportunities"], max_unknown)
        source_signal = source_ready and source["rate"] >= thresholds["source_min_rate"]
        novel = target_ready and target["rate"] <= thresholds["novelty_max_rate"]
        reasons = []
        if not source_ready:
            reasons.append("Source evidence below support or coverage requirement")
        elif not source_signal:
            reasons.append("Source rate below regional signal threshold")
        if not target_ready:
            reasons.append("Target history below playable opportunity or coverage requirement")
        elif not novel:
            reasons.append("Target history above novelty threshold")
        if source_signal and novel:
            reasons.append("Regional signal with playable target opportunities and low local uptake")
        forecasts.append({
            **candidate, "source": source, "target_history": target, "novel_candidate": novel,
            "forecast_kind": "model-derived", "predicted": source_signal and novel, "reasons": reasons,
            "target_history_prediction": target_ready and _threshold_met(target, thresholds),
        })
    manifest = {
        "method": METHOD, "protocol": protocol, "horizon_end": _utc(end),
        "history_series_ids": sorted(item.id for item in ordered),
        "history_sha256": _digest(sorted(history, key=lambda item: item["id"])),
        "history_exclusions": exclusions, "forecasts": forecasts,
    }
    # Copy nested data so a caller changing the preregistration cannot change the manifest.
    manifest = json.loads(_canonical(manifest))
    return {**manifest, "sha256": _digest(manifest)}


def _binomial_upper(successes, trials, rate):
    """One-sided binomial tail under the preregistered adoption-rate null."""
    if successes == 0:
        return 1.0
    log_p = math.log(rate)
    log_q = math.log1p(-rate)
    log_factorial = math.lgamma(trials + 1)
    return min(1.0, math.fsum(
        math.exp(log_factorial - math.lgamma(k + 1) - math.lgamma(trials - k + 1)
                 + k * log_p + (trials - k) * log_q)
        for k in range(successes, trials + 1)
    ))


def _holm(pvalues):
    ordered = sorted(pvalues, key=lambda candidate_id: (pvalues[candidate_id], candidate_id))
    adjusted = {}
    previous = 0.0
    for index, candidate_id in enumerate(ordered):
        previous = min(1.0, max(previous, (len(ordered) - index) * pvalues[candidate_id]))
        adjusted[candidate_id] = previous
    return adjusted


def _status(prediction, outcome):
    if outcome is None:
        return "unresolved"
    if prediction:
        return "hit" if outcome else "false_alarm"
    return "miss" if outcome else "correct_rejection"


def _score(candidates, methods):
    """Compare methods with the same known/unknown outcomes and named forecasts."""
    result = {}
    for method in methods:
        counts = dict(tp=0, fp=0, tn=0, fn=0, unresolved=0, unresolved_alerts=0)
        for candidate in candidates:
            predicted = candidate["predictions"][method]
            status = _status(predicted, candidate["outcome"])
            name = {"hit": "tp", "false_alarm": "fp", "miss": "fn", "correct_rejection": "tn"}.get(status, status)
            counts[name] += 1
            if status == "unresolved" and predicted:
                counts["unresolved_alerts"] += 1
        tp = counts["tp"]
        positive_alerts = tp + counts["fp"]
        adopted = tp + counts["fn"]
        result[method] = {
            **counts, "evaluated": positive_alerts + counts["tn"] + counts["fn"],
            "precision": tp / positive_alerts if positive_alerts else None,
            "recall": tp / adopted if adopted else None,
        }
    return result


def _test_family(candidates, adoption_rate, alpha):
    pvalues = {}
    for candidate in candidates:
        sample = candidate["target_holdout"]
        pvalues[candidate["id"]] = (
            1.0 if candidate["outcome"] is None
            else _binomial_upper(sample["adoptions"], sample["opportunities"], adoption_rate)
        )
    adjusted = _holm(pvalues)
    for candidate in candidates:
        candidate_id = candidate["id"]
        candidate["adoption_rate_test"] = {
            "p": pvalues[candidate_id], "holm_p": adjusted[candidate_id],
            "rejects_rate_null": adjusted[candidate_id] <= alpha,
        }
    return {
        "family_size": len(candidates), "alpha": alpha, "null_rate": adoption_rate,
        "rate_null_rejections": sum(p <= alpha for p in adjusted.values()),
    }


def evaluate(frozen, holdout):
    """Score a locked manifest against the preregistered holdout window."""
    if not isinstance(frozen, dict) or frozen.get("method") != METHOD:
        raise ValueError("Expected a regional-transfer-v1 manifest")
    manifest = {key: value for key, value in frozen.items() if key != "sha256"}
    if frozen.get("sha256") != _digest(manifest):
        raise ValueError("Forecast manifest checksum mismatch")
    protocol = frozen["protocol"]
    _, cutoff, end, readout = _protocol(protocol)
    ordered = _series(holdout, protocol)
    if set(frozen["history_series_ids"]).intersection(item.id for item in ordered):
        raise ValueError("Historical and holdout series ids overlap")
    series, exclusions = _partition(ordered, cutoff, end, readout)
    thresholds = protocol["thresholds"]
    candidates = []
    for forecast in frozen["forecasts"]:
        summary = _summary(series, forecast, "target")
        enough = _adequate(summary, thresholds["holdout_min_opportunities"], thresholds["max_unknown_fraction"])
        outcome = _threshold_met(summary, thresholds) if enough else None
        predicted = forecast["predicted"]
        candidates.append({
            **forecast, "target_holdout": summary, "outcome": outcome,
            "outcome_kind": protocol["evidence_kind"], "status": _status(predicted, outcome),
            "predictions": {"regional_transfer": predicted,
                            "target_history": forecast["target_history_prediction"], "never_adopts": False},
        })
    rate_tests = _test_family(candidates, thresholds["adoption_min_rate"], thresholds["alpha"])
    return {
        "evidence_kind": protocol["evidence_kind"], "forecast_kind": "model-derived",
        "method": METHOD, "forecast_sha256": frozen["sha256"],
        "protocol": {**protocol, "horizon_end": _utc(end)}, "candidates": candidates,
        "baselines": _score(candidates, BASELINES),
        "low_local_uptake_baselines": _score([item for item in candidates if item["novel_candidate"]], BASELINES),
        "families": {"holdout_rate": rate_tests},
        "exclusions": {"history": frozen["history_exclusions"], "holdout": exclusions},
    }


def demo_inputs():
    """Return the fixed synthetic protocol, historical input and holdout input."""
    names = (
        ("tide-relay", "Tide Relay", "Set up river early and turn into a grouped engage"),
        ("anchor-crash", "Anchor Crash", "Absorb pressure before collapsing through mid"),
        ("line-switch", "Line Switch", "Trade early objective pressure for lane swaps"),
        ("pocket-staging", "Pocket Staging", "Delay waves to create a flank around an objective"),
        ("tower-wedge", "Tower Wedge", "Threaten simultaneous pressure in two side lanes"),
        ("river-lock", "River Lock", "Control the river entrances with a front-to-back formation"),
    )
    protocol = {
        "study_id": "synthetic-regional-replay", "evidence_kind": "synthetic",
        "training_start": "2026-07-01T00:00:00Z", "cutoff": "2026-08-01T00:00:00Z",
        "horizon_days": 31, "readout_at": "2026-09-03T00:00:00Z",
        "opportunity_rule": "Synthetic annotations declare whether each exact patch-role pattern is playable",
        "thresholds": {
            "source_min_opportunities": 6, "target_history_min_opportunities": 6,
            "holdout_min_opportunities": 6, "source_min_rate": 0.50, "novelty_max_rate": 0.15,
            "adoption_min_rate": 0.35, "adoption_min_series": 3, "max_unknown_fraction": 0.20, "alpha": 0.05,
        },
        "candidates": [
            {"id": candidate_id, "label": label, "pattern": pattern, "patch": "SIM-1",
             "roles": ["jungle", "mid", "support"], "source_region": "East Circuit",
             "target_region": "West Circuit", "target_team": "Harbor", "target_roster": "Harbor-A"}
            for candidate_id, label, pattern in names
        ],
    }

    def series_set(prefix, month, region, team, totals):
        rows = []
        for index in range(12):
            day = index + 2
            key = f"sim-{prefix}-{index + 1:02}"
            opportunities = {}
            for (candidate_id, _, _), adoptions in zip(names, totals):
                state = "playable"
                if prefix == "holdout" and candidate_id == "tower-wedge" and index >= 4:
                    state = "blocked" if index < 11 else "unknown"
                opportunities[candidate_id] = {
                    "state": state, "adopted": index < adoptions if state == "playable" else None,
                    "reference": f"Synthetic annotation {key}: {state}",
                }
            rows.append({
                "id": key, "evidence_kind": "synthetic", "started_at": f"2026-{month:02}-{day:02}T16:00:00Z",
                "ended_at": f"2026-{month:02}-{day:02}T19:00:00Z", "available_at": f"2026-{month:02}-{day:02}T20:00:00Z",
                "patch": "SIM-1", "team": team, "region": region, "roster": f"{team}-A", "valid": True,
                "opportunities": opportunities,
            })
        return rows

    source = series_set("source", 7, "East Circuit", "Foxtail", (9, 9, 2, 1, 8, 5))
    history = series_set("history", 7, "West Circuit", "Harbor", (0, 0, 0, 0, 0, 8))
    holdout = series_set("holdout", 8, "West Circuit", "Harbor", (7, 2, 6, 1, 2, 8))
    holdout.extend([
        {**holdout[0], "id": "sim-invalid-draft", "valid": False, "opportunities": {}},
        {**holdout[1], "id": "sim-unmatched-roster", "roster": "Harbor-B"},
    ])
    return protocol, source + history, holdout


def demo_report():
    protocol, history, holdout = demo_inputs()
    return evaluate(freeze(protocol, history), holdout)


def _read(path):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=object_pairs)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timing", action="store_true", help="Print elapsed time to stderr")
    commands = parser.add_subparsers(dest="command")
    lock = commands.add_parser("freeze", help="Create a forecast manifest from a protocol and history")
    lock.add_argument("protocol", type=Path)
    lock.add_argument("history", type=Path)
    score = commands.add_parser("evaluate", help="Score a frozen forecast manifest with a disjoint holdout")
    score.add_argument("manifest", type=Path)
    score.add_argument("holdout", type=Path)
    args = parser.parse_args(argv)
    start = time.perf_counter()
    try:
        if args.command == "freeze":
            result = freeze(_read(args.protocol), _read(args.history))
        elif args.command == "evaluate":
            result = evaluate(_read(args.manifest), _read(args.holdout))
        else:
            result = demo_report()
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Foresight input error: {exc}\n")
    if args.timing:
        print(f"Elapsed seconds: {time.perf_counter() - start:.3f}", file=sys.stderr)


if __name__ == "__main__":
    main()
