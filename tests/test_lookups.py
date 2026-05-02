from lib.lookups import resolve_player, resolve_team

def test_resolve_player_canonical():
    pid = resolve_player("LeBron James")
    assert pid == 2544

def test_resolve_player_alias():
    # "Wemby" should fuzzy-resolve to Victor Wembanyama (ID 1641705)
    pid = resolve_player("Wemby")
    assert pid == 1641705

def test_resolve_team():
    tid = resolve_team("LAL")
    assert tid == 1610612747
    assert resolve_team("Lakers") == 1610612747
