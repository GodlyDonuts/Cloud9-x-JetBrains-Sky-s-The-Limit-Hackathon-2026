"""Immutable public predictions and separately revealed Challengers endings."""

from functools import lru_cache
import json

from .closing_trial import DATA
from .role_transfer import object_sha256

FORECAST = "375a97bc5c363e81966f1e98c1ed33afb935d8cbe700437282f510d2d5322c0d"
RESULT = "707e9edd7a28b775b565b02615ea6a6f0dd52b373d0a3de52d7da97a36e47730"


@lru_cache(maxsize=1)
def records():
    product = json.loads((DATA / "challenge-forecasts.json").read_bytes())
    result = json.loads((DATA / "challenge-results.json").read_bytes())
    if (
        object_sha256(product) != FORECAST
        or object_sha256(result) != RESULT
        or result["forecast"] != FORECAST
    ):
        raise ValueError("Use the locked Challengers forecasts and matching reveal.")
    return product, result


def key_for(ordinal):
    """Index the full schedule, leaving visible gaps for quarantined drafts."""
    return f"r{ordinal}"


def games():
    product, result = records()
    n = 0
    for f, answers in zip(product["fixtures"], result["labels"], strict=True):
        if f["ref"] != answers["ref"]:
            raise ValueError("Inconsistent series order.")
        for d, label in zip(f["drafts"], answers["drafts"], strict=True):
            if d["ref"] != label["ref"]:
                raise ValueError("Inconsistent draft order.")
            yield key_for(n), f, d, label
            n += 1


@lru_cache(maxsize=1)
def sensitivity():
    data = json.loads((DATA / "challenge-seats.json").read_bytes())
    if (
        object_sha256(data)
        != "e598e8fcaeeae35c9835331ec5df324bb16bcdac6b23efdb4004b3937e0ea06f"
    ):
        raise ValueError("The supplemental first-pick study has changed.")
    if any(d["forecast"] != FORECAST for d in data.values()):
        raise ValueError("First-pick records have a different source.")
    return data
