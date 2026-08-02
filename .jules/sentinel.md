## 2026-08-02 - External API Calls and Error Handling
**Vulnerability:** Missing timeouts on `requests.get` to `open-meteo.com` APIs, and a catch-all exception block returning `str(e)` in JSON.
**Learning:** These APIs can hang indefinitely causing DoS, and the error response leaked internal implementation specifics.
**Prevention:** Always include a `timeout` on HTTP requests and return generic, non-revealing error messages to users.
