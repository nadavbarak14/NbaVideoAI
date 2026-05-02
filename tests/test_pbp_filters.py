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

from lib.pbp_filters import is_and_one, tag_possession_context

def test_is_and_one_made_fg_then_shooting_foul_then_made_ft():
    actions = [
        {"actionNumber": 100, "actionType": "Made Shot", "personId": 2544,
         "teamId": 1610612747, "description": "James 24' 3PT",
         "shotResult": "Made", "isFieldGoal": 1, "scoreHome": 10, "scoreAway": 8},
        {"actionNumber": 101, "actionType": "Foul", "subType": "Shooting",
         "teamId": 1610612744, "description": "Foul: Curry"},
        {"actionNumber": 102, "actionType": "Free Throw",
         "personId": 2544, "shotResult": "Made", "description": "James FT 1 of 1"},
    ]
    assert is_and_one(actions, action_number=100)

def test_is_not_and_one_when_ft_missed():
    actions = [
        {"actionNumber": 100, "actionType": "Made Shot", "personId": 2544,
         "teamId": 1610612747, "shotResult": "Made", "isFieldGoal": 1},
        {"actionNumber": 101, "actionType": "Foul", "subType": "Shooting",
         "teamId": 1610612744},
        {"actionNumber": 102, "actionType": "Free Throw",
         "personId": 2544, "shotResult": "Missed"},
    ]
    assert not is_and_one(actions, action_number=100)

def test_tag_possession_off_turnover():
    actions = [
        {"actionNumber": 50, "actionType": "Turnover", "teamId": 1610612747},
        {"actionNumber": 51, "actionType": "Made Shot", "teamId": 1610612744,
         "isFieldGoal": 1},
    ]
    tag = tag_possession_context(actions, action_number=51)
    assert tag["off_turnover"] is True
    assert tag["second_chance"] is False

def test_tag_possession_second_chance():
    actions = [
        {"actionNumber": 60, "actionType": "Missed Shot", "teamId": 1610612747},
        {"actionNumber": 61, "actionType": "Rebound", "teamId": 1610612747,
         "subType": "offensive"},
        {"actionNumber": 62, "actionType": "Made Shot", "teamId": 1610612747,
         "isFieldGoal": 1},
    ]
    tag = tag_possession_context(actions, action_number=62)
    assert tag["second_chance"] is True
