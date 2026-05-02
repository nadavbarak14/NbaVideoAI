from typing import Literal, Optional, Union, List
from pydantic import BaseModel, ConfigDict, Field

EventType = Literal[
    "FG3M","FG3A","FGM","FGA","FTM","FTA",
    "AST","BLK","STL","TOV","OREB","DREB","REB","PF","PFD",
]
ShotZoneBasic = Literal[
    "Restricted Area","In The Paint (Non-RA)","Mid-Range",
    "Left Corner 3","Right Corner 3","Above the Break 3","Backcourt",
]
ShotAction = Literal[
    "layup","driving layup","floater","dunk","alley-oop","putback","tip",
    "jumper","pullup","step-back","fadeaway","turnaround","hook",
    "catch-and-shoot","running",
]
SeasonType = Literal["Regular Season","Playoffs","Play In","All Star"]
ClutchTime = Literal[
    "Last 5 Min","Last 4 Min","Last 3 Min","Last 2 Min",
    "Last 1 Min","Last 30 Sec","Last 10 Sec",
]

class FilterDict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Subject
    player: Optional[str] = None
    team: Optional[str] = None

    # Action
    event_type: Optional[Union[EventType, List[EventType]]] = None
    shot_made: Optional[bool] = None
    tov_subtype: Optional[Union[str, List[str]]] = None
    foul_subtype: Optional[Union[str, List[str]]] = None
    rebound_type: Optional[Literal["off","def","team"]] = None

    # Shot detail
    shot_zone: Optional[Union[ShotZoneBasic, List[ShotZoneBasic]]] = None
    shot_zone_area: Optional[str] = None
    shot_zone_range: Optional[str] = None
    shot_distance_min: Optional[int] = None
    shot_distance_max: Optional[int] = None
    shot_action: Optional[Union[ShotAction, List[ShotAction]]] = None
    dribble_range: Optional[str] = None
    touch_time: Optional[str] = None
    defender_distance: Optional[str] = None
    shot_clock_range: Optional[str] = None

    # Shot context
    assisted: Optional[bool] = None
    blocked: Optional[bool] = None
    blocked_by: Optional[str] = None
    and_one: Optional[bool] = None
    assisted_by: Optional[str] = None
    defended_by: Optional[str] = None

    # Possession context
    fast_break: Optional[bool] = None
    second_chance: Optional[bool] = None
    off_turnover: Optional[bool] = None

    # On / off court
    on_court_teammates: Optional[List[str]] = None
    off_court_teammates: Optional[List[str]] = None
    on_court_opponents: Optional[List[str]] = None
    off_court_opponents: Optional[List[str]] = None

    # When
    season: str = "2025-26"
    season_type: SeasonType = "Regular Season"
    series: Optional[Literal["current"]] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    last_n_games: Optional[int] = None
    vs_team: Optional[str] = None
    game_id: Optional[str] = None

    # Game context
    location: Optional[Literal["Home","Road"]] = None
    outcome: Optional[Literal["W","L"]] = None
    period: Optional[Union[int, Literal["OT"], List[Union[int, Literal["OT"]]]]] = None
    game_segment: Optional[Literal["First Half","Second Half","Overtime"]] = None
    clutch: Optional[ClutchTime] = None
    ahead_behind: Optional[str] = None
    point_diff_max: Optional[int] = None
    score_margin_at_least: Optional[int] = None

    # Result shaping
    limit: int = 50
    order: Literal["chronological","recency","random"] = "recency"
    split_by: Optional[dict] = None

    def normalized(self) -> "FilterDict":
        d = self.model_dump()
        for key in ("event_type","shot_zone","shot_action","tov_subtype",
                    "foul_subtype","period"):
            v = d.get(key)
            if v is not None and not isinstance(v, list):
                d[key] = [v]
        return FilterDict.model_construct(**d)


def to_video_details_params(f: FilterDict, *, player_id: int, team_id: int,
                             vs_team_id: int) -> dict:
    """Build kwargs for nba_api.stats.endpoints.VideoDetailsAsset.
    Only fields the endpoint natively supports get pushed down."""
    p: dict = {
        "PlayerID": player_id,
        "TeamID": team_id,
        "Season": f.season,
        "SeasonType": f.season_type,
        "OpponentTeamID": vs_team_id,
        "VsConference": "",
        "VsDivision": "",
        "Outcome": f.outcome or "",
        "Location": f.location or "",
        "DateFrom": f.date_from or "",
        "DateTo": f.date_to or "",
        "Month": 0,
        "LastNGames": f.last_n_games or 0,
        "Period": 0,
        "GameID": f.game_id or "",
        "ClutchTime": f.clutch or "",
        "AheadBehind": f.ahead_behind or "",
        "PointDiff": f.point_diff_max or 0,
        "RangeType": 0,
        "StartPeriod": 0,
        "EndPeriod": 0,
        "StartRange": 0,
        "EndRange": 0,
        "ContextFilter": "",
        "ContextMeasure": "",
        "PlayerPosition": "",
        "RookieYear": "",
        "GameSegment": f.game_segment or "",
        "SeasonSegment": "",
        "LeagueID": "00",
        "Position": "",
    }
    if f.event_type and len(f.event_type) == 1:
        p["ContextMeasure"] = f.event_type[0]
    if f.period and len(f.period) == 1 and isinstance(f.period[0], int):
        p["Period"] = f.period[0]
    return p
