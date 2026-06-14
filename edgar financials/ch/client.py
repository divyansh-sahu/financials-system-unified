"""Rate-limited HTTP client for the Companies House API (Basic Auth)."""

import time
import requests
from config import COMPANIES_HOUSE


class ChClient:

    def __init__(self, api_key: str | None = None):
        key = api_key or COMPANIES_HOUSE["api_key"]
        if not key:
            raise ValueError(
                "Companies House API key not set. "
                "Pass api_key= or set the CH_API_KEY environment variable."
            )
        self._session = requests.Session()
        # CH uses HTTP Basic Auth: key as username, empty password
        self._session.auth = (key, "")
        self._session.headers.update({"Accept": "application/json"})
        self._min_interval = 1.0 / COMPANIES_HOUSE["rate_limit_per_second"]
        self._last_call = 0.0

    def get(self, url: str, params: dict | None = None, accept: str | None = None) -> dict | str | bytes:
        elapsed = time.monotonic() - self._last_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)

        headers = {}
        if accept:
            headers["Accept"] = accept

        resp = self._session.get(url, params=params, headers=headers, timeout=30)
        resp.raise_for_status()
        self._last_call = time.monotonic()

        ct = resp.headers.get("Content-Type", "")
        if "json" in ct:
            return resp.json()
        if "pdf" in ct or "octet-stream" in ct:
            return resp.content
        return resp.text
