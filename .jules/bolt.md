## 2024-05-15 - Open-Meteo API wind_speed_unit rejection
**Learning:** The Open-Meteo API now rejects "knots" as a valid `wind_speed_unit` string, returning a 400 Bad Request. The correct unit parameter must be "kn".
**Action:** Always use "kn" instead of "knots" when requesting wind speed in knots from Open-Meteo.

## 2024-05-15 - Geocoding rate limits & precision cache
**Learning:** Nominatim reverse geocoding is extremely slow and rate limited. A naive LRU cache on precise coordinates fails because interpolated coordinates in sea routes are nearly unique. Rounding coordinates before passing them to the cache is required for cache hits.
**Action:** Always round float coordinates (e.g., to 2 decimals) before passing them to reverse geocoders if precise pinpointing isn't strictly necessary, enabling effective caching for nearby points.
