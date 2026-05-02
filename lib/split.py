"""Compute the inverse of a single-key split filter dict.
Used to render `view: "split"` panels."""

_PAIRS = {
    "on_court_opponents":  "off_court_opponents",
    "on_court_teammates":  "off_court_teammates",
    "off_court_opponents": "on_court_opponents",
    "off_court_teammates": "on_court_teammates",
}
_FLIPS = {
    "location": {"Home": "Road", "Road": "Home"},
    "outcome":  {"W": "L", "L": "W"},
}

def invert_split(split: dict) -> dict:
    if not split or len(split) != 1:
        raise ValueError("split_by must have exactly one key")
    (k, v), = split.items()
    if k in _PAIRS:
        return {_PAIRS[k]: v}
    if k in _FLIPS:
        return {k: _FLIPS[k][v]}
    if k == "period":
        all_periods = [1, 2, 3, 4, "OT"]
        excluded = set(v if isinstance(v, list) else [v])
        return {"period": [p for p in all_periods if p not in excluded]}
    if k == "clutch":
        return {"non_clutch": True}
    raise ValueError(f"split_by key not invertible: {k}")
