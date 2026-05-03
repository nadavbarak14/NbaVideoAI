"""Compute pattern splits from a play list. Pure deterministic.
Splits each play set across known dimensions (zone, area, distance bucket,
period, assisted, blocked, season_type, month) and surfaces buckets with
FG% that deviates from the overall rate. Min sample threshold filters noise."""
import math
from typing import Optional

MIN_BUCKET_N = 4


def _distance_bucket(d):
    if d is None:
        return None
    if d <= 4:  return "0-4 ft"
    if d <= 9:  return "5-9 ft"
    if d <= 13: return "10-13 ft"
    if d <= 18: return "14-18 ft"
    if d <= 22: return "19-22 ft"
    if d <= 26: return "23-26 ft"
    return "27+ ft"


def _period_label(p):
    if p is None: return None
    if p <= 4:    return f"Q{p}"
    return "OT"


def _month(date: Optional[str]):
    if not date or len(date) < 7:
        return None
    return date[:7]


def _bool_label(v, *, true_label, false_label):
    if v is True:  return true_label
    if v is False: return false_label
    return None


def _situation_label(diff):
    if diff is None: return None
    if diff > 0: return "Leading"
    if diff < 0: return "Trailing"
    return "Tied"


def _clutch_label(c):
    if c is True:  return "Clutch"
    if c is False: return "Non-clutch"
    return None


def _bucket_value(p: dict, key: str):
    if key == "shot_zone":   return p.get("shot_zone")
    if key == "shot_area":   return p.get("shot_area")
    if key == "distance":    return _distance_bucket(p.get("shot_distance"))
    if key == "period":      return _period_label(p.get("period"))
    if key == "situation":   return _situation_label(p.get("score_diff"))
    if key == "clutch":      return _clutch_label(p.get("clutch"))
    if key == "blocked":     return _bool_label(p.get("blocked"),
                                                true_label="Blocked", false_label="Not blocked")
    if key == "season_type": return p.get("season_type")
    if key == "month":       return _month(p.get("game_date"))
    return None


_DIMS = [
    ("shot_zone",   "Zone"),
    ("shot_area",   "Side"),
    ("distance",    "Distance"),
    ("period",      "Quarter"),
    ("situation",   "Game State"),
    ("clutch",      "Clutch Time"),
    ("season_type", "Reg/Playoffs"),
    ("month",       "Month"),
]

_BUCKET_ORDER = {
    "distance":  ["0-4 ft","5-9 ft","10-13 ft","14-18 ft","19-22 ft","23-26 ft","27+ ft"],
    "period":    ["Q1","Q2","Q3","Q4","OT"],
    "situation": ["Leading","Tied","Trailing"],
    "clutch":    ["Non-clutch","Clutch"],
    "blocked":   ["Not blocked","Blocked"],
    "shot_area": ["Left","Center","Right"],
    "shot_zone": ["Restricted Area","In The Paint (Non-RA)","Mid-Range",
                  "Left Corner 3","Right Corner 3","Above the Break 3"],
}


def compute_patterns(plays: list[dict], *, min_n: int = MIN_BUCKET_N) -> Optional[dict]:
    """Return a patterns payload for the play list, or None when not applicable.
    Operates only on shot rows (those with shot_distance or shot_made set)."""
    shots = [p for p in plays if p.get("shot_distance") is not None or p.get("shot_made") is not None]
    if len(shots) < min_n * 2:
        return None

    n_total = len(shots)
    made_total = sum(1 for p in shots if p.get("shot_made") is True)
    base_pct = made_total / n_total if n_total else 0.0

    dims_out = []
    for key, label in _DIMS:
        buckets: dict[str, dict] = {}
        for p in shots:
            v = _bucket_value(p, key)
            if v is None: continue
            b = buckets.setdefault(v, {"n": 0, "made": 0})
            b["n"] += 1
            if p.get("shot_made") is True:
                b["made"] += 1
        eligible = [(v, d) for v, d in buckets.items() if d["n"] >= min_n]
        if len(eligible) < 2:
            continue
        out_buckets = []
        for v, d in eligible:
            pct = d["made"] / d["n"]
            out_buckets.append({
                "value": v,
                "n": d["n"],
                "made": d["made"],
                "pct": f"{100*pct:.1f}%",
                "lift_pp": round(100 * (pct - base_pct), 1),
            })
        order = _BUCKET_ORDER.get(key)
        if order:
            out_buckets.sort(key=lambda b: order.index(b["value"]) if b["value"] in order else 999)
        else:
            out_buckets.sort(key=lambda b: -b["n"])
        score = max(abs(b["lift_pp"]) * math.sqrt(b["n"]) for b in out_buckets) / 100.0
        dims_out.append({
            "key": key, "label": label,
            "buckets": out_buckets, "score": round(score, 3),
        })

    dims_out.sort(key=lambda d: -d["score"])

    assisted_makes = sum(1 for p in shots if p.get("shot_made") is True and p.get("assisted") is True)
    composition = {
        "assisted_of_makes": {
            "n": assisted_makes,
            "of": made_total,
            "pct": f"{(100*assisted_makes/made_total):.1f}%" if made_total else "—",
        }
    }

    return {
        "overall": {
            "n": n_total,
            "made": made_total,
            "pct": f"{100*base_pct:.1f}%",
        },
        "dimensions": dims_out,
        "composition": composition,
    }
