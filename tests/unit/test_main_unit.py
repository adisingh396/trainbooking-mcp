import importlib


def test_format_request_smoke():
    main = importlib.import_module("main")
    sample = {
        "train_number": "12345",
        "train_name": "Test Express",
        "type": "EXP",
        "mins_since_dep": 10,
        "current_station_name": "Alpha",
        "next_station_name": "Beta",
        "next_arrival_minutes": 20,
        "distance_from_source_km": 100,
    }
    out = main.format_request(sample)
    assert isinstance(out, str)
    assert "Train Number: 12345" in out

