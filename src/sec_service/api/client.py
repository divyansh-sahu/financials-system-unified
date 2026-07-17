"""Rate-limited HTTP client for SEC EDGAR."""

import time
import requests
from config import EDGAR


class EdgarClient:

    def __init__(self):
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": EDGAR["user_agent"],
            "Accept-Encoding": "gzip, deflate",
        })
        self._min_interval = 1.0 / EDGAR["rate_limit_per_second"]
        self._last_call = 0.0

    def get(self, url: str, params: dict | None = None) -> dict | str | bytes:
        elapsed = time.monotonic() - self._last_call
        if elapsed < self._min_interval:
            time.sleep(self._min_interval - elapsed)
        resp = self._session.get(url, params=params, timeout=30)
        resp.raise_for_status()
        self._last_call = time.monotonic()
        ct = resp.headers.get("Content-Type", "")
        if "json" in ct:
            return resp.json()
        if "pdf" in ct or "octet-stream" in ct:
            return resp.content
        return resp.text
