from lib.stats import compute_auto_stats

def test_auto_stats_fg_pct():
    plays = [
        {"shot_made": True,  "is_shot": True},
        {"shot_made": True,  "is_shot": True},
        {"shot_made": False, "is_shot": True},
    ]
    s = compute_auto_stats(plays, event_filter=["FGM","FGA"])
    assert s["count"] == 3
    assert s["made"] == 2
    assert s["attempts"] == 3
    assert s["pct"] == "66.7%"
    assert "headline" in s

def test_auto_stats_count_only_for_tov():
    plays = [{"is_shot": False} for _ in range(7)]
    s = compute_auto_stats(plays, event_filter=["TOV"])
    assert s["count"] == 7
    assert s["headline"].endswith("turnovers")
