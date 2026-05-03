from lib.patterns import compute_patterns


def _shot(*, made, distance=10, area="Center", zone="Mid-Range",
          period=1, assisted=False, blocked=False, season_type="Regular Season",
          game_date="2026-04-15"):
    return {
        "shot_made": made, "shot_distance": distance, "shot_area": area,
        "shot_zone": zone, "period": period, "assisted": assisted,
        "blocked": blocked, "season_type": season_type, "game_date": game_date,
    }


def test_returns_none_when_too_few_shots():
    assert compute_patterns([_shot(made=True), _shot(made=False)]) is None


def test_returns_none_when_no_shot_rows():
    plays = [{"description": "TOV", "period": 1} for _ in range(20)]
    assert compute_patterns(plays) is None


def test_overall_stats():
    plays = [_shot(made=True) for _ in range(4)] + [_shot(made=False) for _ in range(6)]
    p = compute_patterns(plays)
    assert p["overall"]["n"] == 10
    assert p["overall"]["made"] == 4
    assert p["overall"]["pct"] == "40.0%"


def test_split_by_area_surfaced():
    plays = (
        [_shot(made=True, area="Left") for _ in range(5)] +
        [_shot(made=False, area="Left") for _ in range(1)] +
        [_shot(made=False, area="Right") for _ in range(5)] +
        [_shot(made=True, area="Right") for _ in range(1)]
    )
    out = compute_patterns(plays)
    side_dim = next(d for d in out["dimensions"] if d["key"] == "shot_area")
    by_value = {b["value"]: b for b in side_dim["buckets"]}
    assert by_value["Left"]["pct"] == "83.3%"
    assert by_value["Right"]["pct"] == "16.7%"
    assert by_value["Left"]["lift_pp"] > 0
    assert by_value["Right"]["lift_pp"] < 0


def test_dimension_dropped_when_only_one_bucket_eligible():
    plays = [_shot(made=True, area="Left") for _ in range(3)] + \
            [_shot(made=False, area="Left") for _ in range(7)]
    out = compute_patterns(plays)
    assert not any(d["key"] == "shot_area" for d in out["dimensions"])


def test_distance_bucket_ordering():
    plays = (
        [_shot(made=True, distance=2) for _ in range(5)] +
        [_shot(made=False, distance=20) for _ in range(5)]
    )
    out = compute_patterns(plays)
    dist = next(d for d in out["dimensions"] if d["key"] == "distance")
    values = [b["value"] for b in dist["buckets"]]
    assert values == ["0-4 ft", "19-22 ft"]


def test_dimensions_sorted_by_score_desc():
    plays = (
        [_shot(made=True, area="Left", period=1) for _ in range(8)] +
        [_shot(made=False, area="Right", period=1) for _ in range(8)]
    )
    out = compute_patterns(plays)
    scores = [d["score"] for d in out["dimensions"]]
    assert scores == sorted(scores, reverse=True)
