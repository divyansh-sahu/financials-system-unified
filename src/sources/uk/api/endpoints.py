"""Companies House API endpoint wrappers."""

from config import COMPANIES_HOUSE
from .client import ChClient

_BASE = COMPANIES_HOUSE["base_url"]
_DOCS = COMPANIES_HOUSE["document_url"]
_EP   = COMPANIES_HOUSE["endpoints"]


class ChEndpoints:

    def __init__(self, client: ChClient):
        self._c = client

    def search(self, query: str, items_per_page: int = 20) -> dict:
        return self._c.get(
            _BASE + _EP["search"],
            params={"q": query, "items_per_page": items_per_page},
        )

    def company(self, number: str) -> dict:
        return self._c.get(_BASE + _EP["company"].format(number=number))

    def filing_history(
        self,
        number: str,
        category: str | None = None,
        items_per_page: int = 100,
        start_index: int = 0,
    ) -> dict:
        params: dict = {"items_per_page": items_per_page, "start_index": start_index}
        if category:
            params["category"] = category
        return self._c.get(
            _BASE + _EP["filing_history"].format(number=number),
            params=params,
        )

    def all_filings(self, number: str, category: str | None = None, limit: int | None = None) -> list[dict]:
        items: list[dict] = []
        start = 0
        page  = min(100, limit) if limit else 100
        while True:
            batch = self.filing_history(number, category=category,
                                        items_per_page=page, start_index=start)
            chunk = batch.get("items", [])
            items.extend(chunk)
            if limit and len(items) >= limit:
                return items[:limit]
            if len(items) >= batch.get("total_count", 0) or not chunk:
                break
            start += page
        return items

    def officers(self, number: str, items_per_page: int = 100, start_index: int = 0) -> dict:
        return self._c.get(
            _BASE + _EP["officers"].format(number=number),
            params={"items_per_page": items_per_page, "start_index": start_index},
        )

    def all_officers(self, number: str) -> list[dict]:
        items: list[dict] = []
        start = 0
        page  = 100
        while True:
            batch = self.officers(number, items_per_page=page, start_index=start)
            chunk = batch.get("items", [])
            items.extend(chunk)
            if len(items) >= batch.get("total_results", 0) or not chunk:
                break
            start += page
        return items

    def search_officers(self, query: str, items_per_page: int = 20, start_index: int = 0) -> dict:
        return self._c.get(
            _BASE + _EP["search_officers"],
            params={"q": query, "items_per_page": items_per_page, "start_index": start_index},
        )

    def officer_appointments(self, officer_id: str, items_per_page: int = 50, start_index: int = 0) -> dict:
        return self._c.get(
            _BASE + _EP["officer_appointments"].format(officer_id=officer_id),
            params={"items_per_page": items_per_page, "start_index": start_index},
        )

    def pscs(self, number: str, items_per_page: int = 100) -> dict:
        return self._c.get(
            _BASE + _EP["pscs"].format(number=number),
            params={"items_per_page": items_per_page},
        )

    def document_html(self, doc_id: str) -> str:
        url    = _DOCS + _EP["document"].format(doc_id=doc_id)
        result = self._c.get(url, accept="application/xhtml+xml")
        if isinstance(result, bytes):
            return result.decode("utf-8", errors="replace")
        return result

    def document_pdf(self, doc_id: str) -> bytes:
        url    = _DOCS + _EP["document"].format(doc_id=doc_id)
        result = self._c.get(url, accept="application/pdf")
        if isinstance(result, str):
            return result.encode()
        return result

    def document_metadata(self, doc_id: str) -> dict:
        """Document metadata (page count, per-format content_length) — no file download."""
        # The metadata resource is the document URL without the trailing /content.
        url    = _DOCS + _EP["document"].format(doc_id=doc_id).replace("/content", "")
        result = self._c.get(url, accept="application/json")
        return result if isinstance(result, dict) else {}

    def document_direct_url(self, doc_id: str, fmt: str = "pdf") -> str | None:
        """Return the pre-signed S3 URL without following the redirect."""
        import time as _t
        import requests as _r
        accept = "application/pdf" if fmt == "pdf" else "application/xhtml+xml"
        url    = _DOCS + _EP["document"].format(doc_id=doc_id)
        _t.sleep(1.0 / COMPANIES_HOUSE["rate_limit_per_second"])
        resp = _r.get(
            url,
            auth=(COMPANIES_HOUSE["api_key"], ""),
            headers={"Accept": accept},
            allow_redirects=False,
            timeout=15,
        )
        if resp.status_code in (301, 302, 303, 307, 308):
            return resp.headers.get("Location")
        return None
