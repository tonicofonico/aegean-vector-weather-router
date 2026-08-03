import json
import math
import functools
from datetime import datetime, timedelta
from typing import Dict, List

import requests
from geopy.distance import geodesic
from geopy.exc import GeocoderTimedOut
from geopy.geocoders import Nominatim

geolocator = Nominatim(user_agent="aegean_vector_router_v1")

# Optimization: Cache reverse geocoding results to prevent repeated slow network calls
# and avoid hitting Nominatim's strict rate limits when querying nearby coordinates.
@functools.lru_cache(maxsize=512)
def get_location_name(lat: float, lon: float) -> str:
    """Esegue il reverse geocoding per trasformare le coordinate nel nome del luogo più vicino."""
    try:
        location = geolocator.reverse(f"{lat}, {lon}", zoom=10, timeout=3)
        if location:
            return location.address.split(',')[0] + ", " + location.address.split(',')[-1].strip()
        else:
            return "Mare Aperto"
    except Exception:
        return "Mare Aperto"


def calculate_waypoints(lat1: float, lon1: float, lat2: float, lon2: float, speed_knots: float, departure_time_iso: str) -> List[Dict]:
    """Calcola i waypoint lungo la rotta marittima in base alla velocità."""
    start = (lat1, lon1)
    end = (lat2, lon2)
    total_distance_nm = geodesic(start, end).nautical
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
    Calcola le condizioni meteomarine lungo una rotta di navigazione.
    Ritorna dati meteorologici sincronizzati col tempo di arrivo previsto (ETA).
    """
    try:
        waypoints = calculate_waypoints(start_lat, start_lon, end_lat, end_lon, speed_knots, departure_time_iso)
        route_forecast = []

        lats = [wp["lat"] for wp in waypoints]
        lons = [wp["lon"] for wp in waypoints]

        # API Atmosferica (Best Match per il Mediterraneo)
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

        # API Marina (Copernicus)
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
         return json.dumps({"error": "Errore nel calcolo della rotta meteo."})
