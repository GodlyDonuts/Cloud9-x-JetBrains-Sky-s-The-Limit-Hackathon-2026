"""One visible reply followed by a choice between two plans."""

def compare(replies: dict[str, tuple[int | None, int | None]]) -> tuple[int, int]:
    """Return best fixed pure plan and best contingent plan guarantees.

    None denotes a denied continuation. Zero is the fallback when no
    chosen plan survives. This toy model assumes nonnegative utility.
    """
    if not replies:
        raise ValueError("At least one reply is required")
    rows = []
    for pair in replies.values():
        if len(pair) != 2 or any(v is not None and v < 0 for v in pair):
            raise ValueError("Expected two nonnegative scores or None")
        rows.append(tuple(0 if v is None else v for v in pair))
    fixed = max(min(column) for column in zip(*rows))
    delayed = min(max(row) for row in rows)
    return fixed, delayed
