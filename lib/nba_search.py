"""End-to-end search pipeline. CLI: `python -m lib.nba_search '{...}'`.
Steps: validate -> resolve names -> resolve series -> push-down API filter
-> per-game PBP fetch -> reconstruct lineups -> post-filter -> resolve URLs
-> compute auto-stats -> write state."""
import json, sys
from pathlib import Path
from typing import Optional

from lib.filters import FilterDict, to_video_details_params
from lib.lookups import resolve_player, resolve_team
from lib.series import resolve_current_series
from lib.video import fetch_video_details, parse_video_details, fetch_single_event_video
from lib.pbp_fetch import fetch_pbp
from lib.pbp_lineup import build_lineup_index, fetch_starters, fetch_rosters
from lib.pbp_filters import (matches_tov_subtype, matches_foul_subtype,
                              matches_shot_action, is_and_one,
                              tag_possession_context)
from lib.stats import compute_auto_stats
from lib.split import invert_split
from lib.state import write_state


def _build_title(f: FilterDict) -> str:
    parts = []
    if f.player: parts.append(f.player)
    if f.event_type: parts.append("/".join(f.event_type))
    if f.shot_zone: parts.append(", ".join(f.shot_zone))
    if f.vs_team: parts.append(f"vs {f.vs_team}")
    if f.season_type != "Regular Season": parts.append(f.season_type.lower())
    if f.last_n_games: parts.append(f"last {f.last_n_games}")
    return " · ".join(parts) or "All plays"


def _post_filter(plays, f, *, lineup_indexes, home_tids, target_team_id,
                 on_ids, off_ids, on_opp_ids, off_opp_ids):
    out = []
    for p in plays:
        gid = p["game_id"]; eid = p["event_id"]
        idx = lineup_indexes.get(gid)
        if idx and (on_ids or off_ids or on_opp_ids or off_opp_ids):
            home, away = idx.lineup_at(eid)
            same  = home if home_tids[gid] == target_team_id else away
            other = away if home_tids[gid] == target_team_id else home
            if not all(pid in same  for pid in on_ids): continue
            if any  (pid in same  for pid in off_ids): continue
            if not all(pid in other for pid in on_opp_ids): continue
            if any  (pid in other for pid in off_opp_ids): continue
        if f.tov_subtype and not matches_tov_subtype(p.get("description",""), f.tov_subtype):
            continue
        if f.foul_subtype and not matches_foul_subtype(p.get("description",""), f.foul_subtype):
            continue
        if f.shot_action and not matches_shot_action(p.get("description",""), f.shot_action):
            continue
        if f.and_one is True:
            actions = p.get("_pbp_actions", [])
            if not actions or not is_and_one(actions, action_number=eid):
                continue
        out.append(p)
    return out


def compute_payload(filter_in: dict) -> dict:
    """Run the full pipeline up to the payload dict, without writing to disk.
    Caller decides what to do with it (write_state for the single-side case,
    or compose into a split payload)."""
    f = FilterDict.model_validate(filter_in).normalized()

    player_id   = resolve_player(f.player) if f.player else 0
    team_id     = resolve_team(f.team) if f.team else 0
    vs_team_id  = resolve_team(f.vs_team) if f.vs_team else 0
    on_ids      = [resolve_player(n) for n in (f.on_court_teammates  or [])]
    off_ids     = [resolve_player(n) for n in (f.off_court_teammates or [])]
    on_opp_ids  = [resolve_player(n) for n in (f.on_court_opponents  or [])]
    off_opp_ids = [resolve_player(n) for n in (f.off_court_opponents or [])]

    if f.series == "current" and team_id and vs_team_id:
        win = resolve_current_series(team_id=team_id, vs_team_id=vs_team_id, season=f.season)
        f = f.model_copy(update={"date_from": win["date_from"], "date_to": win["date_to"]})

    params = to_video_details_params(f, player_id=player_id, team_id=team_id, vs_team_id=vs_team_id)
    raw = fetch_video_details(**params)
    plays = parse_video_details(raw)

    needs_lineups = any([on_ids, off_ids, on_opp_ids, off_opp_ids,
                         f.tov_subtype, f.foul_subtype, f.shot_action, f.and_one])
    lineup_indexes: dict = {}
    home_tids: dict = {}
    if needs_lineups:
        unique_games = {p["game_id"] for p in plays}
        for gid in unique_games:
            home_roster, away_roster, home_tid, _away_tid = fetch_rosters(gid)
            home_starters, away_starters = fetch_starters(gid)
            pbp = fetch_pbp(gid)
            home_tids[gid] = home_tid
            lineup_indexes[gid] = build_lineup_index(
                pbp,
                home_team_id=home_tid,
                starters_home=home_starters,
                starters_away=away_starters,
                roster_home=home_roster,
                roster_away=away_roster,
            )
            for p in plays:
                if p["game_id"] == gid:
                    p["_pbp_actions"] = pbp["game"]["actions"]

    plays = _post_filter(plays, f,
                         lineup_indexes=lineup_indexes, home_tids=home_tids,
                         target_team_id=team_id,
                         on_ids=on_ids, off_ids=off_ids,
                         on_opp_ids=on_opp_ids, off_opp_ids=off_opp_ids)

    for p in plays:
        if not p.get("video_url"):
            p["video_url"] = fetch_single_event_video(p["game_id"], p["event_id"]) or ""
    plays = [p for p in plays if p.get("video_url")]

    if f.order == "recency":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)), reverse=True)
    elif f.order == "chronological":
        plays.sort(key=lambda p: (p.get("game_date",""), p.get("event_id",0)))
    plays = plays[: f.limit]

    answer = compute_auto_stats(
        [{**p, "is_shot": p.get("event_id") is not None} for p in plays],
        event_filter=f.event_type,
    )

    payload = {
        "view": "plays",
        "title": _build_title(f),
        "filters": f.model_dump(exclude_none=True),
        "answer": answer,
        "plays": [{k: v for k, v in p.items() if not k.startswith("_")} for p in plays],
        "highlighted": plays[0]["event_id"] if plays else None,
    }
    return payload


def run_search(filter_in: dict, *, state_root: Optional[Path] = None) -> None:
    f_check = FilterDict.model_validate(filter_in).normalized()
    if f_check.split_by:
        inverted = invert_split(f_check.split_by)
        base_dict = filter_in | f_check.split_by
        invert_dict = filter_in | inverted
        for d in (base_dict, invert_dict):
            d.pop("split_by", None)
        side_a = compute_payload(base_dict)
        side_b = compute_payload(invert_dict)
        payload = {
            "view": "split",
            "title": _build_title(f_check),
            "filters": f_check.model_dump(exclude_none=True),
            "panels": [
                {"label": _label_split(f_check.split_by),
                 "answer": side_a["answer"],
                 "plays":  side_a["plays"]},
                {"label": _label_split(inverted),
                 "answer": side_b["answer"],
                 "plays":  side_b["plays"]},
            ],
        }
    else:
        payload = compute_payload(filter_in)
    write_state(payload, state_root=state_root)


def _label_split(split: dict) -> str:
    (k, v), = split.items()
    return f"{k}={v}"


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("usage: python -m lib.nba_search '<json-dict>'", file=sys.stderr)
        sys.exit(2)
    run_search(json.loads(sys.argv[1]))
    print("Wrote state/current.json — open http://localhost:3000")
