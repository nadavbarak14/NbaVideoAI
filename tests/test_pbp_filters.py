# tests/test_pbp_filters.py
from lib.pbp_filters import matches_tov_subtype, matches_foul_subtype, matches_shot_action

def test_tov_bad_pass():
    assert matches_tov_subtype("LeBron James Bad Pass Turnover", "bad pass")
    assert not matches_tov_subtype("LeBron James Lost Ball Turnover", "bad pass")
    assert matches_tov_subtype("LeBron James Lost Ball Turnover", "lost ball")

def test_tov_subtype_list():
    assert matches_tov_subtype("LeBron James Bad Pass Turnover",
                                ["bad pass", "lost ball"])

def test_foul_shooting():
    assert matches_foul_subtype("Shooting foul: Davis", "shooting")
    assert not matches_foul_subtype("Personal foul: Davis", "shooting")

def test_shot_action_layup():
    assert matches_shot_action("Driving Layup Shot", "layup")
    assert matches_shot_action("Tip Layup Shot", "layup")
    assert matches_shot_action("Cutting Layup Shot", "layup")
    assert not matches_shot_action("Jump Shot", "layup")

def test_shot_action_floater():
    assert matches_shot_action("Floating Jump Shot", "floater")
    assert matches_shot_action("Driving Floating Jump Shot", "floater")
