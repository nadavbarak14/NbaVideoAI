from lib.split import invert_split

def test_invert_on_court_opponents():
    base = {"on_court_opponents": ["Victor Wembanyama"]}
    out  = invert_split(base)
    assert out == {"off_court_opponents": ["Victor Wembanyama"]}

def test_invert_off_court_teammates():
    out = invert_split({"off_court_teammates": ["Anthony Davis"]})
    assert out == {"on_court_teammates": ["Anthony Davis"]}

def test_invert_location():
    assert invert_split({"location": "Home"}) == {"location": "Road"}
    assert invert_split({"location": "Road"}) == {"location": "Home"}

def test_invert_outcome():
    assert invert_split({"outcome": "W"}) == {"outcome": "L"}

def test_invert_period_4_to_other_periods():
    assert invert_split({"period": [4]}) == {"period": [1, 2, 3, "OT"]}

def test_invert_clutch_to_non_clutch():
    out = invert_split({"clutch": "Last 5 Min"})
    assert out == {"non_clutch": True}
