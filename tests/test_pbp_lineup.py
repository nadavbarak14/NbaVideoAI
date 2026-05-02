from lib.pbp_lineup import build_lineup_index, fetch_starters, fetch_rosters

HOME_TEAM_ID = 1610612738
AWAY_TEAM_ID = 1610612752
HOME_STARTERS = {1627759, 1628369, 201143, 1628401, 201950}
AWAY_STARTERS = {1628384, 1628404, 1626157, 1628969, 1628973}
HOME_ROSTER = {1627759: "Brown", 1628369: "Tatum", 201143: "Horford", 1628401: "White",
               201950: "Holiday", 1628436: "Kornet", 1630202: "Pritchard", 1630573: "Hauser",
               1630214: "Tillman", 1641775: "Walsh", 1629674: "Queta", 1631248: "Scheierman",
               1630531: "Springer"}
AWAY_ROSTER = {1628384: "Anunoby", 1628404: "Hart", 1626157: "Towns", 1628969: "Bridges",
               1628973: "Brunson", 1630579: "Sims", 1630540: "McBride", 1626166: "Payne",
               1642359: "Dadiet", 1630574: "Hukporti", 1642278: "Kolek", 1631210: "Toppin"}


def test_starters_at_first_action(load_fixture):
    pbp = load_fixture("pbp_v3_sample.json")
    index = build_lineup_index(
        pbp,
        home_team_id=HOME_TEAM_ID,
        starters_home=HOME_STARTERS,
        starters_away=AWAY_STARTERS,
        roster_home=HOME_ROSTER,
        roster_away=AWAY_ROSTER,
    )
    first = pbp["game"]["actions"][0]["actionNumber"]
    on_home, on_away = index.lineup_at(first)
    assert on_home == frozenset(HOME_STARTERS)
    assert on_away == frozenset(AWAY_STARTERS)


def test_substitution_swaps_player(load_fixture):
    pbp = load_fixture("pbp_v3_sample.json")
    actions = pbp["game"]["actions"]
    sub = next(a for a in actions if a.get("actionType") == "Substitution")
    # First sub in the fixture: BOS sub at action 59 — Kornet IN, Holiday OUT
    assert sub["actionNumber"] == 59
    assert sub["teamId"] == HOME_TEAM_ID
    assert sub["personId"] == 201950  # Holiday OUT
    index = build_lineup_index(
        pbp,
        home_team_id=HOME_TEAM_ID,
        starters_home=HOME_STARTERS,
        starters_away=AWAY_STARTERS,
        roster_home=HOME_ROSTER,
        roster_away=AWAY_ROSTER,
    )
    on_home_after, on_away_after = index.lineup_at(sub["actionNumber"])
    # Holiday out, Kornet in
    assert 201950 not in on_home_after
    assert 1628436 in on_home_after  # Kornet
    # Away unchanged
    assert on_away_after == frozenset(AWAY_STARTERS)


def test_lineup_size_invariant(load_fixture):
    """At every recorded action, both teams should have exactly 5 on the floor."""
    pbp = load_fixture("pbp_v3_sample.json")
    index = build_lineup_index(
        pbp,
        home_team_id=HOME_TEAM_ID,
        starters_home=HOME_STARTERS,
        starters_away=AWAY_STARTERS,
        roster_home=HOME_ROSTER,
        roster_away=AWAY_ROSTER,
    )
    for action_num, (home, away) in index.by_action.items():
        assert len(home) == 5, f"home lineup size {len(home)} at action {action_num}"
        assert len(away) == 5, f"away lineup size {len(away)} at action {action_num}"


def test_fetch_starters(monkeypatch, load_fixture, tmp_path):
    sample = load_fixture("boxscore_v3_sample.json")
    monkeypatch.setattr("lib.pbp_lineup._fetch_boxscore", lambda gid: sample)
    monkeypatch.setattr("lib.pbp_lineup._BOX_CACHE", tmp_path / "boxscore_starters")
    home, away = fetch_starters("0022400061")
    assert len(home) == 5
    assert len(away) == 5
    # known BOS starters
    assert home == {1627759, 1628369, 201143, 1628401, 201950}
    # known NYK starters
    assert away == {1628384, 1628404, 1626157, 1628969, 1628973}


def test_fetch_rosters(monkeypatch, load_fixture, tmp_path):
    sample = load_fixture("boxscore_v3_sample.json")
    monkeypatch.setattr("lib.pbp_lineup._fetch_boxscore", lambda gid: sample)
    monkeypatch.setattr("lib.pbp_lineup._BOX_CACHE", tmp_path / "boxscore_rosters")
    home_roster, away_roster, home_tid, away_tid = fetch_rosters("0022400061")
    assert home_tid == 1610612738  # BOS
    assert away_tid == 1610612752  # NYK
    assert home_roster[1627759] == "Brown"  # Jaylen Brown
    assert home_roster[1628369] == "Tatum"
    assert away_roster[1626157] == "Towns"
    assert away_roster[1628973] == "Brunson"
    assert len(home_roster) == 13
    assert len(away_roster) == 12
