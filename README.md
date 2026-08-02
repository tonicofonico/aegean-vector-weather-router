# aegean-vector-weather-router
A spatial-temporal marine weather router for LLM agents. It generates dynamic waypoints, fetching high-res atmospheric (ECMWF/AROME) and oceanographic (Copernicus) data based on ETA for tactical sailing forecasts in the Mediterranean.

## Data Attribution & Terms of Use

While the code in this repository is licensed under the [MIT License](LICENSE), the underlying data is provided by third-party APIs with their own usage policies:

*   **Meteorological & Marine Data:** Provided by [Open-Meteo](https://open-meteo.com/). Free for non-commercial use, requires attribution. Marine data is sourced from Copernicus Marine Service.
*   **Geocoding:** Reverse geocoding is powered by [OpenStreetMap Nominatim](https://nominatim.org/release-docs/develop/api/Usage/). Please ensure you comply with their usage policy, which includes strict rate limits and requires a valid User-Agent.
