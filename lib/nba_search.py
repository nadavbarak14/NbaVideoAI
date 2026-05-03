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
                              tag_possession_context, classify_shot_zone,
                              classify_shot_area, parse_assister, parse_blocker)
from lib.stats import compute_auto_stats
from lib.patterns import compute_patterns
from lib.split import invert_split
from lib.state import write_state


def _default_recent_date_from() -> str:
    from datetime import datetime, timedelta
    return (datetime.utcnow() - timedelta(days=14)).strftime("%Y-%m-%d")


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
        if f.shot_zone:
            z = p.get("shot_zone")
            if z not in f.shot_zone:
                continue
        if f.shot_made is not None and p.get("shot_made") is not None:
            if p["shot_made"] != f.shot_made:
                continue
        if f.assisted is not None and p.get("assisted") is not None:
            if p["assisted"] != f.assisted:
                continue
        if f.blocked is not None and p.get("blocked") is not None:
            if p["blocked"] != f.blocked:
                continue
        if f.blocked_by:
            bn = (p.get("blocker_name") or "").lower()
            if f.blocked_by.lower().split()[-1] not in bn:
                continue
        if f.defended_by:
            # Only available for blocked shots (PBP describes "BLK <Defender>").
            # For non-block plays, no defender info exists in public data.
            bn = (p.get("blocker_name") or "").lower()
            if not bn or f.defended_by.lower().split()[-1] not in bn:
                continue
        if f.shot_distance_min is not None and (p.get("shot_distance") or 0) < f.shot_distance_min:
            continue
        if f.shot_distance_max is not None and (p.get("shot_distance") or 999) > f.shot_distance_max:
            continue
        if f.and_one is True:
            actions = p.get("_pbp_actions", [])
            if not actions or not is_and_one(actions, action_number=eid):
                continue
        out.append(p)
    return out


def _clock_to_seconds(raw: str | None):
    if not raw or not raw.startswith("PT"):
        return None
    body = raw[2:]
    m, _, s = body.partition("M")
    s = s.rstrip("S")
    try:
        return int(m) * 60 + float(s)
    except (ValueError, TypeError):
        return None


def _build_score_before(actions: list[dict]) -> dict[int, tuple[int, int]]:
    """Walk actions in order; map each actionNumber to the (home, away) score
    going INTO that action. PBP only fills scoreHome/scoreAway on scoring
    events, so we carry the running score forward."""
    before: dict[int, tuple[int, int]] = {}
    h = a = 0
    for act in actions:
        an = act.get("actionNumber")
        if an is not None:
            before[an] = (h, a)
        sh_raw = act.get("scoreHome")
        sa_raw = act.get("scoreAway")
        if sh_raw not in (None, "") and sa_raw not in (None, ""):
            try:
                h = int(sh_raw)
                a = int(sa_raw)
            except (TypeError, ValueError):
                pass
    return before


def _shot_situation(action: dict, play_home: str, play_away: str,
                    score_before: tuple[int, int] | None):
    """Return (margin, clutch) for a shot action. margin = shooter_team_score -
    opponent_score, just before this shot. clutch = period >= 4, last 5 min,
    within 5 pts."""
    if score_before is None:
        return None, None
    sh, sa = score_before
    margin = (sh - sa) if action.get("teamTricode") == play_home else (sa - sh)
    period = action.get("period") or 0
    seconds = _clock_to_seconds(action.get("clock"))
    is_late = period >= 4 and seconds is not None and seconds <= 300
    is_clutch = bool(is_late and abs(margin) <= 5)
    return margin, is_clutch


def _merge_pbp_shot_data(plays: list[dict], pbp_actions_by_game: dict[str, list]) -> None:
    """Augment each play with shot_made, shot_distance, shot_zone, assisted,
    blocked, blocker_name, score_diff, clutch from the PBP action."""
    score_before_by_game = {gid: _build_score_before(acts)
                            for gid, acts in pbp_actions_by_game.items()}
    for p in plays:
        actions = pbp_actions_by_game.get(p["game_id"], [])
        eid = p.get("event_id")
        action = next((a for a in actions if a.get("actionNumber") == eid), None)
        if not action:
            continue
        score_before = score_before_by_game.get(p["game_id"], {}).get(eid)
        if not p.get("clock") and action.get("clock"):
            raw_clock = action["clock"]
            if raw_clock.startswith("PT"):
                m = raw_clock[2:].split("M")[0]
                ss = raw_clock.split("M")[1].rstrip("S")
                p["clock"] = f"{int(m)}:{ss.split('.')[0].zfill(2)}"
        is_fg = bool(action.get("isFieldGoal"))
        result = action.get("shotResult")
        if is_fg:
            p["shot_made"] = (result == "Made")
            p["shot_distance"] = action.get("shotDistance")
            p["shot_zone"] = classify_shot_zone(
                x_legacy=action.get("xLegacy"),
                y_legacy=action.get("yLegacy"),
                shot_distance=action.get("shotDistance"),
                shot_value=action.get("shotValue"),
            )
            p["shot_area"] = classify_shot_area(x_legacy=action.get("xLegacy"))
            assister = parse_assister(action.get("description", ""))
            p["assisted"] = bool(assister)
            if assister:
                p["assister_name"] = assister
            margin, clutch = _shot_situation(action, p.get("home", ""), p.get("away", ""), score_before)
            if margin is not None:
                p["score_diff"] = margin
                p["clutch"] = clutch
            blocker = parse_blocker(action.get("description", ""))
            p["blocked"] = bool(blocker)
            if blocker:
                p["blocker_name"] = blocker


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

    season_types = (["Regular Season", "Playoffs", "Play In"]
                    if f.season_type == "All"
                    else [f.season_type])
    league_wide = (not player_id and not team_id and not vs_team_id)
    if league_wide:
        from nba_api.stats.static.teams import get_teams
        team_iter = [t["id"] for t in get_teams()]
        f = f.model_copy(update={
            "date_from": f.date_from or _default_recent_date_from(),
        })
    else:
        team_iter = [team_id]

    plays = []
    seen = set()
    for st in season_types:
        for tid in team_iter:
            f_st = f.model_copy(update={"season_type": st})
            params = to_video_details_params(f_st, player_id=player_id, team_id=tid, vs_team_id=vs_team_id)
            try:
                raw = fetch_video_details(**params)
            except Exception:
                continue
            for pl in parse_video_details(raw):
                key = (pl["game_id"], pl["event_id"])
                if key in seen:
                    continue
                seen.add(key)
                pl["season_type"] = st
                plays.append(pl)

    if f.shot_action:
        plays = [p for p in plays
                 if matches_shot_action(p.get("description", ""), f.shot_action)]

    needs_lineups = any([on_ids, off_ids, on_opp_ids, off_opp_ids])
    needs_pbp_actions = any([
        f.tov_subtype, f.foul_subtype, f.shot_action, f.and_one,
        f.shot_zone, f.shot_made is not None, f.assisted is not None,
        f.blocked is not None, f.blocked_by, f.defended_by,
        f.shot_distance_min is not None, f.shot_distance_max is not None,
    ]) or (f.event_type and any(e in {"FGM","FGA","FG3M","FG3A"} for e in f.event_type))
    lineup_indexes: dict = {}
    home_tids: dict = {}
    pbp_actions_by_game: dict[str, list] = {}
    if needs_lineups or needs_pbp_actions:
        unique_games = {p["game_id"] for p in plays}
        for gid in unique_games:
            pbp = fetch_pbp(gid)
            actions = pbp["game"]["actions"]
            pbp_actions_by_game[gid] = actions
            if needs_lineups:
                home_roster, away_roster, home_tid, _away_tid = fetch_rosters(gid)
                home_starters, away_starters = fetch_starters(gid)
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
                    p["_pbp_actions"] = actions

    if pbp_actions_by_game:
        _merge_pbp_shot_data(plays, pbp_actions_by_game)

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
        [{**p, "is_shot": p.get("shot_distance") is not None} for p in plays],
        event_filter=f.event_type,
    )
    patterns = compute_patterns(plays)

    payload = {
        "view": "plays",
        "title": _build_title(f),
        "filters": f.model_dump(exclude_none=True),
        "answer": answer,
        "patterns": patterns,
        "subject": {
            "player_id": player_id or None,
            "player_name": f.player or None,
            "team_id": team_id or None,
            "team": f.team or None,
            "vs_team_id": vs_team_id or None,
            "vs_team": f.vs_team or None,
        },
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
