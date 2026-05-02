import pytest
from pydantic import ValidationError
from lib.filters import FilterDict, to_video_details_params

def test_minimal_dict_validates():
    f = FilterDict.model_validate({"player": "LeBron James"})
    assert f.player == "LeBron James"
    assert f.season == "2025-26"           # default
    assert f.season_type == "Regular Season"
    assert f.limit == 50
    assert f.order == "recency"

def test_unknown_key_rejected():
    with pytest.raises(ValidationError):
        FilterDict.model_validate({"player": "X", "made_up_filter": True})

def test_event_type_string_coerces_to_list():
    f = FilterDict.model_validate({"event_type": "TOV"}).normalized()
    assert f.event_type == ["TOV"]

def test_event_type_list_kept():
    f = FilterDict.model_validate({"event_type": ["FGM","FGA"]}).normalized()
    assert f.event_type == ["FGM","FGA"]

def test_shot_zone_string_coerces_to_list():
    f = FilterDict.model_validate({"shot_zone": "Restricted Area"}).normalized()
    assert f.shot_zone == ["Restricted Area"]

def test_period_int_coerces_to_list():
    f = FilterDict.model_validate({"period": 4}).normalized()
    assert f.period == [4]

def test_video_details_params_basic():
    f = FilterDict.model_validate({
        "player": "LeBron James",     # name will be resolved later — pretend ID is 2544
        "event_type": "FG3M",
        "season": "2025-26",
        "season_type": "Regular Season",
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert params["PlayerID"] == 2544
    assert params["TeamID"] == 0
    assert params["Season"] == "2025-26"
    assert params["SeasonType"] == "Regular Season"
    assert params["ContextMeasure"] == "FG3M"

def test_video_details_params_clutch():
    f = FilterDict.model_validate({
        "player": "LeBron James",
        "event_type": "TOV",
        "clutch": "Last 5 Min",
        "ahead_behind": "Behind or Tied",
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert params["ClutchTime"] == "Last 5 Min"
    assert params["AheadBehind"] == "Behind or Tied"
    assert params["ContextMeasure"] == "TOV"

def test_video_details_params_drops_postfilter_only_keys():
    f = FilterDict.model_validate({
        "player": "LeBron James",
        "event_type": "TOV",
        "tov_subtype": "bad pass",                     # post-filter only
        "on_court_teammates": ["Anthony Davis"],       # post-filter only
        "and_one": True,                                # post-filter only
    }).normalized()
    params = to_video_details_params(f, player_id=2544, team_id=0, vs_team_id=0)
    assert "tov_subtype" not in params
    assert "on_court_teammates" not in params
    assert "and_one" not in params
