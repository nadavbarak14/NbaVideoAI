"""Resolve human strings to NBA Stats IDs.
Uses nba_api's static catalog for the canonical IDs; falls back to fuzzy
match by lowercased substring across full_name and alternate spellings."""
from functools import lru_cache
from nba_api.stats.static import players, teams

# Common nicknames that don't match by substring.
_PLAYER_ALIASES = {
    "wemby": "Victor Wembanyama",
    "the king": "LeBron James",
    "kd": "Kevin Durant",
    "steph": "Stephen Curry",
    "luka": "Luka Doncic",
    "joker": "Nikola Jokic",
    "embiid": "Joel Embiid",
    "giannis": "Giannis Antetokounmpo",
    "pg": "Paul George",
    "pg13": "Paul George",
    "dame": "Damian Lillard",
    "klay": "Klay Thompson",
    "kawhi": "Kawhi Leonard",
    "ad": "Anthony Davis",
}

@lru_cache(maxsize=None)
def _all_active_players():
    return players.get_active_players()

@lru_cache(maxsize=256)
def resolve_player(query: str) -> int:
    if not query:
        raise ValueError("player query is empty")
    q = query.strip().lower()
    if q in _PLAYER_ALIASES:
        q = _PLAYER_ALIASES[q].lower()
    # Exact full_name match first
    for p in _all_active_players():
        if p["full_name"].lower() == q:
            return p["id"]
    # Then last-name match if unique
    last_matches = [p for p in _all_active_players() if p["last_name"].lower() == q]
    if len(last_matches) == 1:
        return last_matches[0]["id"]
    # Then substring match if unique
    sub_matches = [p for p in _all_active_players() if q in p["full_name"].lower()]
    if len(sub_matches) == 1:
        return sub_matches[0]["id"]
    raise ValueError(f"could not resolve player {query!r}; "
                     f"got {len(sub_matches)} candidates")

@lru_cache(maxsize=64)
def resolve_team(query: str) -> int:
    if not query:
        raise ValueError("team query is empty")
    q = query.strip().lower()
    for t in teams.get_teams():
        if t["abbreviation"].lower() == q:
            return t["id"]
        if t["full_name"].lower() == q:
            return t["id"]
        if t["nickname"].lower() == q:
            return t["id"]
        if t["city"].lower() == q:
            return t["id"]
    raise ValueError(f"could not resolve team {query!r}")
