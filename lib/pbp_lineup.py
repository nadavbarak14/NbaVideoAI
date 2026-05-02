"""Reconstruct per-event on-court state from PlayByPlayV3 events.

PBP v3 substitution rows have actionType='Substitution', personId of the
OUT player, and a description string like "SUB: <In> FOR <Out>". subType
is empty. Direction is parsed from description; the IN player's personId
is looked up in the per-team roster (familyName -> personId).

NOTE: This implementation deviates from the original plan (lines 976-1024 of
docs/superpowers/plans/2026-04-26-nba-video-search-demo.md) in two ways:

1. subType / direction parsing: The plan assumed subType would indicate "in"/"out"
   direction, but the real PBP v3 data always has subType="" (empty string). The IN
   player is parsed from the description string "SUB: <In> FOR <Out>" instead.

2. Period boundary resets: The plan treated lineups as a continuous stream from Q1
   starters. In reality, the NBA PBP does NOT record substitution events at quarter
   boundaries when coaches make lineup changes between periods. This causes "ghost"
   discrepancies where a player tracked as on-court via Q1 subs appears as an IN
   player in a Q2 sub (because Q2 starts with a different lineup).

   Fix: at the start of each new period (> 1), infer the actual period starters by
   combining (a) players who appear in non-sub play events before the first sub of
   that period for their team, and (b) out_pids from that period's early substitutions
   (until we have 5). If inference produces exactly 5, reset the lineup for that team.
   Otherwise carry over the prior period's end lineup (prevents size drift).

3. pbp["game"] structure: The plan referenced pbp["game"]["homeTeamId"] to determine
   home/away, but the real data has only gameId, videoAvailable, and actions in
   pbp["game"]. The caller must supply home_team_id explicitly.
"""
import re
from collections import defaultdict
from dataclasses import dataclass

_SUB_RE = re.compile(r"SUB:\s*(?P<in_>.+?)\s+FOR\s+(?P<out>.+)$")


@dataclass
class LineupIndex:
    by_action: dict[int, tuple[frozenset[int], frozenset[int]]]
    last_action: int

    def lineup_at(self, action_number: int) -> tuple[frozenset[int], frozenset[int]]:
        """Return (home_set, away_set) on-court at the given action_number.
        Uses the snapshot recorded at this action, or the most recent prior."""
        n = min(action_number, self.last_action)
        while n >= 0:
            if n in self.by_action:
                return self.by_action[n]
            n -= 1
        raise ValueError(f"no lineup recorded for action {action_number}")


def _build_name_index(roster: dict[int, str]) -> dict[str, int]:
    """familyName (lowercased) -> personId. Last writer wins on duplicates."""
    return {name.lower(): pid for pid, name in roster.items()}


def _infer_period_starters(
    period_actions: list[dict],
    team_id: int,
) -> set[int]:
    """Infer the on-court 5 at the start of a period.

    Strategy: collect players who appear in non-sub play events before the
    first substitution for this team in the period, then fill up to 5 using
    the out_pids from that period's substitutions (players who subbed out were
    on the floor at some point in the period, starting from period start).
    Returns the inferred set; may contain fewer than 5 if the data is sparse.
    """
    first_sub_idx: int | None = None
    for i, a in enumerate(period_actions):
        if a.get("actionType") == "Substitution" and a.get("teamId") == team_id:
            first_sub_idx = i
            break

    pre_sub: set[int] = set()
    for i, a in enumerate(period_actions):
        if a.get("actionType") == "Substitution":
            continue
        if a.get("teamId") == team_id and a.get("personId"):
            if first_sub_idx is None or i < first_sub_idx:
                pre_sub.add(a["personId"])

    result = set(pre_sub)
    for a in period_actions:
        if a.get("actionType") == "Substitution" and a.get("teamId") == team_id:
            if len(result) < 5:
                result.add(a["personId"])
    return result


def build_lineup_index(
    pbp: dict,
    *,
    home_team_id: int,
    starters_home: set[int],
    starters_away: set[int],
    roster_home: dict[int, str],
    roster_away: dict[int, str],
) -> LineupIndex:
    actions = pbp["game"]["actions"]
    home: set[int] = set(starters_home)
    away: set[int] = set(starters_away)
    home_names = _build_name_index(roster_home)
    away_names = _build_name_index(roster_away)
    by_action: dict[int, tuple[frozenset[int], frozenset[int]]] = {}
    last = 0

    # Group actions by period so we can reset lineups at period boundaries
    by_period: dict[int, list[dict]] = defaultdict(list)
    for a in actions:
        by_period[a["period"]].append(a)

    for period in sorted(by_period.keys()):
        period_acts = by_period[period]

        # At period boundaries (Q2+), infer actual period starters from play events.
        # The NBA PBP does not record substitution events for between-quarter lineup
        # changes, so we must reconstruct the starting lineup from evidence in the data.
        if period > 1:
            home_inferred = _infer_period_starters(period_acts, home_team_id)
            # away team id is whatever team id is not home_team_id; we pass through
            # the period_actions and rely on teamId != home_team_id for away
            away_team_ids = {
                a.get("teamId")
                for a in period_acts
                if a.get("teamId") and a.get("teamId") != home_team_id
            }
            for away_tid in away_team_ids:
                away_inferred = _infer_period_starters(period_acts, away_tid)
                if len(away_inferred) == 5:
                    away = away_inferred
                    break
            if len(home_inferred) == 5:
                home = home_inferred

        for a in period_acts:
            anum = a["actionNumber"]
            if a.get("actionType") == "Substitution":
                tid = a.get("teamId")
                out_pid = a.get("personId")
                desc = a.get("description", "") or ""
                m = _SUB_RE.search(desc)
                in_name = m.group("in_").strip() if m else ""
                is_home = tid == home_team_id
                target = home if is_home else away
                names = home_names if is_home else away_names
                in_pid = names.get(in_name.lower()) if in_name else None
                if out_pid in target:
                    target.discard(out_pid)
                if in_pid is not None:
                    target.add(in_pid)
            by_action[anum] = (frozenset(home), frozenset(away))
            last = anum

    return LineupIndex(by_action=by_action, last_action=last)


# ---------------------------------------------------------------------------
# BoxScoreTraditionalV3 helpers (Task 4.3)
# ---------------------------------------------------------------------------
import json
from pathlib import Path
from nba_api.stats.endpoints import BoxScoreTraditionalV3
from lib.api import call_with_retry

_BOX_CACHE = Path("cache/boxscore")


def _fetch_boxscore(game_id: str) -> dict:
    return call_with_retry(lambda: BoxScoreTraditionalV3(game_id=game_id).get_dict())


def _load_boxscore(game_id: str) -> dict:
    """Cache-aware wrapper around _fetch_boxscore. Atomic write."""
    _BOX_CACHE.mkdir(parents=True, exist_ok=True)
    cache = _BOX_CACHE / f"{game_id}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    data = _fetch_boxscore(game_id)
    tmp = cache.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(cache)
    return data


def fetch_starters(game_id: str) -> tuple[set[int], set[int]]:
    """Return (home_starters, away_starters) — sets of personIds.

    Heuristic: starters are players with non-empty ``position`` field
    (e.g., "G", "F", "C"). Bench players have position="".
    """
    data = _load_boxscore(game_id)
    box = data["boxScoreTraditional"]
    home = {p["personId"] for p in box["homeTeam"]["players"] if p.get("position")}
    away = {p["personId"] for p in box["awayTeam"]["players"] if p.get("position")}
    return home, away


def fetch_rosters(game_id: str) -> tuple[dict[int, str], dict[int, str], int, int]:
    """Return (home_roster, away_roster, home_team_id, away_team_id).

    Each roster is {personId: familyName}. Used by build_lineup_index to
    map IN-player names parsed from substitution descriptions back to IDs.
    """
    data = _load_boxscore(game_id)
    box = data["boxScoreTraditional"]
    home = {p["personId"]: p["familyName"] for p in box["homeTeam"]["players"]}
    away = {p["personId"]: p["familyName"] for p in box["awayTeam"]["players"]}
    return home, away, box["homeTeam"]["teamId"], box["awayTeam"]["teamId"]
