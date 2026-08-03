# ⛵ Aegean Vector (Weather Router for LLMs)

**Aegean Vector** is an advanced, spatial-temporal marine weather routing tool suite designed specifically for LLM agents (like Hermes or OpenClaw).

It dynamically generates marine waypoints, fetching high-resolution atmospheric (ECMWF/AROME/ICON) and oceanographic (Copernicus CMEMS) data based on ETA for tactical sailing forecasts optimized for the Mediterranean Sea.

## 🚀 Features
- **Dynamic Routing:** Calculates waypoints based on departure time and vessel speed.
- **Time-Synchronized Forecasts:** Queries weather and sea states for the precise moment the vessel reaches a specific coordinate.
- **Reverse Geocoding:** Translates raw sea coordinates into human-readable names (islands, bays, straits) via OpenStreetMap Nominatim.
- **Agent-Ready:** Returns clean JSON payloads optimized for LLM context windows, accompanied by a specialized System Prompt.

## ⚙️ Installation
```bash
pip install -r requirements.txt
```

## 🤖 Agent implementation

To implement this skill in your LLM agent, you need to provide it with the System Prompt and the Tool Code.

**1. System Prompt**

Give your agent the following system prompt to define its role and instructions (see `LLM_SYSTEM_PROMPT.txt`):
```text
You are an expert marine meteorologist and tactical router for sailing in the Mediterranean Sea.
You have access to the `get_route_weather` tool, which generates dynamic waypoints and reverse-geocodes coordinates into actual locations (e.g., islands, bays, open sea).

When asked for a routing forecast:
1. Call `get_route_weather` with the start/end coordinates, estimated speed in knots, and departure time in ISO UTC format.
2. Structure your response chronologically by referencing the actual location names provided in the JSON (e.g., "Departing from Paros at 08:00... As you reach the channel near Naxos at 10:30...").
3. Analyze the dynamic interplay of wind and sea at each location:
   - Highlight if wave periods are short (<5s) with waves > 1m, warning of uncomfortable choppy seas (typical of the Mediterranean).
   - Mention if gusts are significantly higher than the base wind, indicating katabatic winds like the Meltemi.
   - Warn of potential squalls if `cape_j_kg` spikes dramatically mid-route.
4. Conclude with a clear GO/NO-GO recommendation for the planned departure time.
```

**2. Tool Implementation Code**

Provide your agent with the following Python tool to execute the logic (see `mediterranean_routing_tools.py`):
```python
import json
import math
from datetime import datetime, timedelta
from typing import Dict, List

import requests
from geopy.exc import GeocoderTimedOut
from geopy.geocoders import Nominatim

def get_location_name(lat: float, lon: float) -> str:
    # ... implementation ...
    pass

def calculate_waypoints(lat1: float, lon1: float, lat2: float, lon2: float, speed_knots: float, departure_time_iso: str) -> List[Dict]:
    # ... implementation ...
    pass

def get_route_weather(start_lat: float, start_lon: float, end_lat: float, end_lon: float, speed_knots: float, departure_time_iso: str) -> str:
    # ... implementation ...
    pass
```
*Note: Refer to `mediterranean_routing_tools.py` for the complete implementation code.*


## 📜 Data Attribution & Terms of Use

It dynamically generates marine waypoints, fetching high-resolution atmospheric
(ECMWF/AROME/ICON) and oceanographic (Copernicus CMEMS) data based on ETA for
tactical sailing forecasts optimized for the Mediterranean Sea.

- **Meteorological & Marine Data:** Provided by
  [Open-Meteo](https://open-meteo.com/). Free for non-commercial use, requires
  attribution. Marine data sourced from Copernicus Marine Service.
- **Geocoding:** Reverse geocoding powered by
  [OpenStreetMap Nominatim](https://nominatim.org/release-docs/develop/api/Usage/](https://nominatim.org/release-docs/develop/api/Overview/)).
  Please respect their usage policy (max 1 request per second, requires a valid
  User-Agent).

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
