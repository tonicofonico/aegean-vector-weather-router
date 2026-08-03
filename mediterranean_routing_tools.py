import json
import math
import functools
from datetime import datetime, timedelta
from typing import Dict, List

import requests

# Optimization: Cache reverse geocoding results to prevent repeated slow network calls
# and avoid hitting Nominatim's strict rate limits when querying nearby coordinates.
@functools.lru_cache(maxsize=512)
def get_location_name(lat: float, lon: float) -> str:
    """Performs reverse geocoding to transform coordinates into the nearest location name."""
    try:
        resp = requests.get(
            f"https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=jsonv2&zoom=10",
            headers={"User-Agent": "aegean_vector_router_v1"},
            timeout=3
        )
        if resp.status_code == 200:
            data = resp.json()
            if "error" not in data:
                display_name = data.get("display_name", "")
                parts = display_name.split(',')
                if len(parts) >= 2:
                    return parts[0].strip() + ", " + parts[-1].strip()
                elif parts:
                    return parts[0].strip()
        return "Open Sea"
    except Exception:
        return "Open Sea"


# ponytail: calculating distance using Haversine formula assuming perfect sphere instead of WGS-84 ellipsoid
def haversine_distance_nm(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 3440.065 # Radius of earth in nautical miles
    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    a = min(1.0, max(0.0, a))
    c = 2 * math.asin(math.sqrt(a))
    return R * c


def calculate_waypoints(lat1: float, lon1: float, lat2: float, lon2: float, speed_knots: float, departure_time_iso: str) -> List[Dict]:
    """Calculates waypoints along the maritime route based on speed."""
    total_distance_nm = haversine_distance_nm(lat1, lon1, lat2, lon2)
    total_time_hours = total_distance_nm / speed_knots

    departure_time = datetime.fromisoformat(departure_time_iso.replace('Z', '+00:00'))

    num_waypoints = max(2, math.ceil(total_time_hours))
    waypoints = []

    for i in range(num_waypoints):
        fraction = i / (num_waypoints - 1)
        current_lat = lat1 + (lat2 - lat1) * fraction
        current_lon = lon1 + (lon2 - lon1) * fraction
        current_time = departure_time + timedelta(hours=(total_time_hours * fraction))

        location_name = get_location_name(round(current_lat, 2), round(current_lon, 2))

        waypoints.append({
            "lat": round(current_lat, 4),
            "lon": round(current_lon, 4),
            "location_name": location_name,
            "time": current_time.isoformat(),
            "time_hour_index": current_time.replace(minute=0, second=0, microsecond=0).isoformat()
        })
    return waypoints


def get_route_weather(start_lat: float, start_lon: float, end_lat: float, end_lon: float, speed_knots: float, departure_time_iso: str) -> str:
    """
    Calculates weather and marine conditions along a navigation route.
    Returns meteorological data synchronized with the estimated time of arrival (ETA).
    """
    if speed_knots <= 0:
        return json.dumps({"error": "Invalid speed: must be strictly positive."})

    if not (-90 <= start_lat <= 90 and -90 <= end_lat <= 90 and -180 <= start_lon <= 180 and -180 <= end_lon <= 180):
        return json.dumps({"error": "Invalid coordinates: latitude must be between -90 and 90, longitude between -180 and 180."})

    try:
        datetime.fromisoformat(departure_time_iso.replace('Z', '+00:00'))
    except ValueError:
        return json.dumps({"error": "Invalid departure_time_iso: must be a valid ISO 8601 string."})

    try:
        waypoints = calculate_waypoints(start_lat, start_lon, end_lat, end_lon, speed_knots, departure_time_iso)
        route_forecast = []

        lats = [wp["lat"] for wp in waypoints]
        lons = [wp["lon"] for wp in waypoints]

        # Atmospheric API (Best Match for the Mediterranean)
        atm_url = "https://api.open-meteo.com/v1/forecast"
        atm_params = {
            "latitude": lats,
            "longitude": lons,
            "hourly": "wind_speed_10m,wind_direction_10m,wind_gusts_10m,cape",
            "models": "best_match",
            "wind_speed_unit": "kn",
            "timezone": "UTC"
        }
        atm_resp = requests.get(atm_url, params=atm_params, timeout=10)
        atm_resp.raise_for_status()
        atm_data = atm_resp.json()

        # Marine API (Copernicus)
        mar_url = "https://marine-api.open-meteo.com/v1/marine"
        mar_params = {
            "latitude": lats,
            "longitude": lons,
            "hourly": "wave_height,wave_direction,wave_period,ocean_current_velocity,ocean_current_direction",
            "timezone": "UTC"
        }
        mar_resp = requests.get(mar_url, params=mar_params, timeout=10)
        mar_resp.raise_for_status()
        mar_data = mar_resp.json()

        if isinstance(atm_data, dict) and "hourly" in atm_data:
            atm_data = [atm_data]
            mar_data = [mar_data]

        for idx, wp in enumerate(waypoints):
            target_time = wp["time_hour_index"][:13] + ":00"
            wp_atm = atm_data[idx]["hourly"]
            wp_mar = mar_data[idx]["hourly"]

            try:
                time_idx = wp_atm["time"].index(target_time)

                point_data = {
                    "waypoint": f"WP_{idx + 1}",
                    "location": wp["location_name"],
                    "eta_utc": wp["time"],
                    "coordinates": {"lat": wp["lat"], "lon": wp["lon"]},
                    "weather": {
                        "wind_knots": wp_atm["wind_speed_10m"][time_idx],
                        "wind_dir_deg": wp_atm["wind_direction_10m"][time_idx],
                        "gusts_knots": wp_atm["wind_gusts_10m"][time_idx],
                        "cape_j_kg": wp_atm["cape"][time_idx]
                    },
                    "sea_state": {
                        "wave_m": wp_mar["wave_height"][time_idx],
                        "wave_period_s": wp_mar["wave_period"][time_idx],
                        "current_kmh": wp_mar["ocean_current_velocity"][time_idx]
                    }
                }
                route_forecast.append(point_data)
            except ValueError:
                route_forecast.append({"waypoint": f"WP_{idx + 1}", "location": wp["location_name"], "error": "No hourly data for ETA."})

        result = {
            "route_summary": {
                "departure_time_utc": departure_time_iso,
                "estimated_speed_knots": speed_knots,
                "total_waypoints": len(waypoints)
            },
            "route_forecast": route_forecast
        }
        return json.dumps(result, indent=2)

    except Exception:
         return json.dumps({"error": "Error calculating weather route:"})
