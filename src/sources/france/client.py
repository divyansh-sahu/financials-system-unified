"""INPI RNE API client — auth + authenticated GET, plus the free company-search API.

The RNE API authenticates with the account's own login (email/password) → a bearer
token. Tokens expire, so we cache one and transparently re-login on a 401.
"""

from __future__ import annotations

import os
import threading

import requests

_RNE_BASE = "https://registre-national-entreprises.inpi.fr/api"
_SEARCH_BASE = "https://recherche-entreprises.api.gouv.fr"


class InpiClient:
    def __init__(self, username: str | None = None, password: str | None = None, timeout: int = 45):
        self._user = username or os.environ.get("INPI_USERNAME", "")
        self._pass = password or os.environ.get("INPI_PASSWORD", "")
        self._timeout = timeout
        self._token: str | None = None
        self._lock = threading.Lock()

    # ── auth ────────────────────────────────────────────────────────────────────
    def _login(self) -> str:
        r = requests.post(f"{_RNE_BASE}/sso/login",
                          json={"username": self._user, "password": self._pass},
                          timeout=self._timeout)
        if r.status_code != 200:
            raise RuntimeError(f"INPI login failed ({r.status_code}): {r.text[:200]}")
        token = r.json().get("token")
        if not token:
            raise RuntimeError("INPI login returned no token")
        return token

    def _get_token(self) -> str:
        with self._lock:
            if self._token is None:
                self._token = self._login()
            return self._token

    # ── authenticated RNE GET (re-logins once on 401) ───────────────────────────
    def rne_get(self, path: str, params: dict | None = None) -> requests.Response:
        for attempt in (1, 2):
            token = self._get_token()
            r = requests.get(f"{_RNE_BASE}{path}", params=params,
                             headers={"Authorization": f"Bearer {token}"}, timeout=self._timeout)
            if r.status_code == 401 and attempt == 1:
                with self._lock:
                    self._token = None      # force re-login
                continue
            return r
        return r

    def company(self, siren: str) -> dict:
        return self.rne_get(f"/companies/{siren}").json()

    def attachments(self, siren: str) -> dict:
        """{ actes, bilans, bilansSaisis } — bilansSaisis holds the structured financials."""
        r = self.rne_get(f"/companies/{siren}/attachments")
        return r.json() if r.status_code == 200 else {}

    def download(self, kind: str, doc_id: str) -> requests.Response:
        """Download an attachment PDF. kind is the API collection: 'actes' or 'bilans'.
        Returns the raw response (r.content is the PDF bytes); caller checks status_code."""
        return self.rne_get(f"/{kind}/{doc_id}/download")

    # ── free company search (no auth) ───────────────────────────────────────────
    def search(self, query: str, per_page: int = 10) -> list[dict]:
        r = requests.get(f"{_SEARCH_BASE}/search",
                         params={"q": query, "page": 1, "per_page": per_page},
                         timeout=self._timeout)
        return r.json().get("results", []) if r.status_code == 200 else []
