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
