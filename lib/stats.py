"""Compute headline stats from a filtered list of plays.
Branches by what's in the filter — shot events get FG%, TOV gets count, etc.
Pure deterministic computation; no LLM."""
from typing import Iterable, Optional

_SHOT_EVENTS  = {"FGM","FGA","FG3M","FG3A","FTM","FTA"}
_PCT_EVENTS   = {"FGM","FGA","FG3M","FG3A"}

def compute_auto_stats(plays: list[dict], *,
                       event_filter: Optional[list[str]]) -> dict:
    n = len(plays)
    if event_filter and set(event_filter) & _PCT_EVENTS:
        attempts = sum(1 for p in plays if p.get("is_shot"))
        made = sum(1 for p in plays if p.get("shot_made") is True)
        pct = f"{(100*made/attempts):.1f}%" if attempts else "—"
        label = "3PT" if event_filter == ["FG3M"] or event_filter == ["FG3A"] else "FG"
        return {
            "count": n, "attempts": attempts, "made": made, "pct": pct,
            "headline": f"{made}-of-{attempts} ({pct}) {label}",
        }
    if event_filter == ["TOV"]:
        return {"count": n, "headline": f"{n} turnovers"}
    if event_filter == ["AST"]:
        return {"count": n, "headline": f"{n} assists"}
    if event_filter == ["BLK"]:
        return {"count": n, "headline": f"{n} blocks"}
    if event_filter == ["STL"]:
        return {"count": n, "headline": f"{n} steals"}
    return {"count": n, "headline": f"{n} plays"}
