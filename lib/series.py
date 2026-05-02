"""Resolve series='current' to a date range and list of GameIDs.
Strategy: pull team's playoff games for the season, filter by opponent
(matchup string), keep the most recent contiguous chunk."""
from nba_api.stats.endpoints import LeagueGameLog
from nba_api.stats.static import teams
from lib.api import call_with_retry

def _fetch_team_playoff_games(team_id: int, season: str) -> list[dict]:
    raw = call_with_retry(lambda: LeagueGameLog(
        season=season, season_type_all_star="Playoffs",
        player_or_team_abbreviation="T").get_dict())
    rs = raw["resultSets"][0]
    headers = rs["headers"]
    rows = rs["rowSet"]
    out = []
    for r in rows:
        d = dict(zip(headers, r))
        if d.get("TEAM_ID") == team_id:
            out.append(d)
    return out

def _opponent_abbr(team_id: int) -> str:
    for t in teams.get_teams():
        if t["id"] == team_id:
            return t["abbreviation"]
    raise ValueError(f"unknown team_id {team_id}")

def resolve_current_series(*, team_id: int, vs_team_id: int,
                            season: str) -> dict:
    games = _fetch_team_playoff_games(team_id, season)
    opp = _opponent_abbr(vs_team_id)
    matched = [g for g in games if opp in (g.get("MATCHUP") or "")]
    if not matched:
        raise ValueError(f"no current playoff series found for "
                          f"team {team_id} vs {opp}")
    matched.sort(key=lambda g: g["GAME_DATE"])
    return {
        "date_from": matched[0]["GAME_DATE"],
        "date_to":   matched[-1]["GAME_DATE"],
        "game_ids":  [g["GAME_ID"] for g in matched],
    }
