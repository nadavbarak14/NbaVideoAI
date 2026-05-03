"""Wrappers around VideoDetailsAsset and VideoEventsAsset.
The result-set shape is two parallel arrays (`playlist` and `Meta.videoUrls`)
joined by index. We collapse them into a list of dicts."""
from nba_api.stats.endpoints import VideoDetailsAsset, VideoEvents
from lib.api import call_with_retry


def fetch_video_details(**params) -> dict:
    return call_with_retry(lambda: VideoDetailsAsset(**params).get_dict())


def parse_video_details(raw: dict) -> list[dict]:
    rs = raw["resultSets"]
    if isinstance(rs, list):
        play_set = next(r for r in rs if r["name"] == "playlist")
        meta_set = next(r for r in rs if r["name"] == "Meta")
        play_rows = play_set["rowSet"]
        play_headers = play_set["headers"]
        meta_rows = meta_set["videoUrls"]
    else:
        play_rows = rs["playlist"]
        play_headers = list(play_rows[0].keys()) if play_rows else []
        meta_rows = rs["Meta"]["videoUrls"]
    out: list[dict] = []
    for play, meta in zip(play_rows, meta_rows):
        d = play if isinstance(play, dict) else dict(zip(play_headers, play))
        y, m, day = d.get("y"), d.get("m"), d.get("d")
        if y and m and day:
            game_date = f"{y}-{str(m).zfill(2)}-{str(day).zfill(2)}"
        else:
            game_date = d.get("gd") or d.get("GAME_DATE") or ""
        out.append({
            "game_id":     str(d.get("gi") or d.get("GameID") or d.get("GAME_ID") or ""),
            "event_id":    int(d.get("ei") or d.get("EVENTNUM") or d.get("EVENT_ID") or 0),
            "description": d.get("dsc") or d.get("DESCRIPTION") or "",
            "game_date":   game_date,
            "home":        d.get("ha")  or d.get("HOME") or "",
            "away":        d.get("va")  or d.get("AWAY") or "",
            "period":      d.get("p")   or d.get("PERIOD"),
            "clock":       d.get("cl")  or d.get("PCTIMESTRING") or "",
            "video_url":   meta.get("lurl") or meta.get("murl") or meta.get("surl") or "",
            "thumb_url":   meta.get("lth") or meta.get("mth") or meta.get("sth") or "",
        })
    return out


def fetch_single_event_video(game_id: str, event_id: int) -> str | None:
    raw = call_with_retry(lambda: VideoEvents(
        game_id=game_id, game_event_id=event_id).get_dict())
    rs = raw["resultSets"]
    meta = rs["Meta"]["videoUrls"] if isinstance(rs, dict) else \
        next(r for r in rs if r["name"] == "Meta")["videoUrls"]
    if not meta:
        return None
    return meta[0].get("lurl") or meta[0].get("murl") or meta[0].get("surl")
