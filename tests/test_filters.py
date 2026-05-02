import pytest
from pydantic import ValidationError
from lib.filters import FilterDict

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
