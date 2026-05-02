import datetime
from lib.series import resolve_current_series

def test_resolve_current_series(monkeypatch):
    fake_games = [
        {"GAME_ID": "0042500101", "GAME_DATE": "2026-04-21",
         "MATCHUP": "POR vs. SAS"},
        {"GAME_ID": "0042500102", "GAME_DATE": "2026-04-23",
         "MATCHUP": "POR vs. SAS"},
        {"GAME_ID": "0042500103", "GAME_DATE": "2026-04-25",
         "MATCHUP": "POR @ SAS"},
    ]
    monkeypatch.setattr("lib.series._fetch_team_playoff_games",
                         lambda team_id, season: fake_games)
    out = resolve_current_series(team_id=1610612757, vs_team_id=1610612759,
                                  season="2025-26")
    assert out["date_from"] == "2026-04-21"
    assert out["date_to"]   == "2026-04-25"
    assert out["game_ids"] == ["0042500101","0042500102","0042500103"]
