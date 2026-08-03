from mediterranean_routing_tools import haversine_distance_nm, get_route_weather
import json

def test_haversine():
    d = haversine_distance_nm(37.9, 23.7, 36.4, 25.4)
    assert 120 < d < 122

def test_validation():
    r1 = json.loads(get_route_weather(37.9, 23.7, 36.4, 25.4, 0, "2023-10-27T10:00:00Z"))
    assert "error" in r1
    r2 = json.loads(get_route_weather(137.9, 23.7, 36.4, 25.4, 5.0, "2023-10-27T10:00:00Z"))
    assert "error" in r2
    r3 = json.loads(get_route_weather(37.9, 23.7, 36.4, 25.4, 5.0, "invalid"))
    assert "error" in r3

def test_valid_route():
    r = json.loads(get_route_weather(37.9, 23.7, 36.4, 25.4, 50.0, "2023-10-27T10:00:00Z"))
    assert "route_forecast" in r
