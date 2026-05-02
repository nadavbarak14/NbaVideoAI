"""Fetch and cache PlayByPlayV3. Final games never change so the cache
is keyed only by GameID."""
import json
from pathlib import Path
from nba_api.stats.endpoints import PlayByPlayV3
from lib.api import call_with_retry

DEFAULT_CACHE = Path("cache/pbp")

def _fetch_remote(game_id: str) -> dict:
    return call_with_retry(lambda: PlayByPlayV3(game_id=game_id).get_dict())

def fetch_pbp(game_id: str, *, cache_root: Path | None = None) -> dict:
    cache_root = cache_root or DEFAULT_CACHE
    cache_root.mkdir(parents=True, exist_ok=True)
    path = cache_root / f"{game_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    data = _fetch_remote(game_id)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data))
    tmp.replace(path)
    return data
