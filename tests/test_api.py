import responses
import pytest
from nba_api.stats.endpoints import PlayByPlayV3
from lib.api import call_with_retry

@responses.activate
def test_call_with_retry_succeeds_first_try(monkeypatch):
    monkeypatch.setattr("lib.api.SLEEP_BASE", 0)  # speed up
    fake = {"resultSets": []}
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  json=fake, status=200)
    out = call_with_retry(lambda: PlayByPlayV3(game_id="0022501234").get_dict())
    assert "resultSets" in out

@responses.activate
def test_call_with_retry_recovers_from_429(monkeypatch):
    monkeypatch.setattr("lib.api.SLEEP_BASE", 0)
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  status=429)
    responses.add(responses.GET, "https://stats.nba.com/stats/playbyplayv3",
                  json={"resultSets": []}, status=200)
    out = call_with_retry(lambda: PlayByPlayV3(game_id="0022501234").get_dict(),
                          max_attempts=3)
    assert "resultSets" in out
