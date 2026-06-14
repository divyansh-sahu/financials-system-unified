"""Companies House API endpoint wrappers."""

from config import COMPANIES_HOUSE
from .client import ChClient

_BASE = COMPANIES_HOUSE["base_url"]
_DOCS = COMPANIES_HOUSE["document_url"]
_EP   = COMPANIES_HOUSE["endpoints"]


class ChEndpoints:

    def __init__(self, client: ChClient):
        self._c = client

    # ── Search ────────────────────────────────────────────────────────────────

    def search(self, query: str, items_per_page: int = 20) -> dict:
        return self._c.get(
            _BASE + _EP["search"],
            params={"q": query, "items_per_page": items_per_page},
        )

    # ── Company profile ───────────────────────────────────────────────────────

    def company(self, number: str) -> dict:
        return self._c.get(_BASE + _EP["company"].format(number=number))

    # ── Filing history ─────────────────────────────────────────────────────────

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

    def all_filings(self, number: str, category: str | None = None) -> list[dict]:
        """Paginate through all filing history items."""
        items: list[dict] = []
        start = 0
        page  = 100
        while True:
            batch = self.filing_history(number, category=category,
                                        items_per_page=page, start_index=start)
            chunk = batch.get("items", [])
            items.extend(chunk)
            if len(items) >= batch.get("total_count", 0) or not chunk:
                break
            start += page
        return items

    # ── Officers ──────────────────────────────────────────────────────────────

    def officers(
        self,
        number: str,
        items_per_page: int = 100,
        start_index: int = 0,
    ) -> dict:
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

    # ── Persons with Significant Control ──────────────────────────────────────

    def pscs(self, number: str, items_per_page: int = 100) -> dict:
        return self._c.get(
            _BASE + _EP["pscs"].format(number=number),
            params={"items_per_page": items_per_page},
        )

    # ── Documents ─────────────────────────────────────────────────────────────

    def document_html(self, doc_id: str) -> str:
        """Download an iXBRL accounts document as HTML."""
        url = _DOCS + _EP["document"].format(doc_id=doc_id)
        result = self._c.get(url, accept="application/xhtml+xml")
        if isinstance(result, bytes):
            return result.decode("utf-8", errors="replace")
        return result

    def document_pdf(self, doc_id: str) -> bytes:
        url = _DOCS + _EP["document"].format(doc_id=doc_id)
        result = self._c.get(url, accept="application/pdf")
        if isinstance(result, str):
            return result.encode()
        return result
