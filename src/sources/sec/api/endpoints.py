"""Raw EDGAR API wrappers — one method per EDGAR data endpoint."""

import re
from config import EDGAR
from .client import EdgarClient
from ..utils import normalise_accn

_SUBMISSIONS_PAGE = "https://data.sec.gov/submissions/{name}"


class EdgarEndpoints:

    def __init__(self, client: EdgarClient):
        self._client = client
        self._ep = EDGAR["endpoints"]
        self._tickers_cache: dict | None = None
        self._submissions_cache: dict[str, dict] = {}

    # ── Cached endpoints ──────────────────────────────────────────────────────

    def tickers(self) -> dict:
        """Full ticker → CIK map for all public companies (cached for the session)."""
        if self._tickers_cache is None:
            self._tickers_cache = self._client.get(self._ep["tickers"])
        return self._tickers_cache

    def submissions(self, cik: str) -> dict:
        """Company metadata + filing history index (cached per CIK)."""
        if cik not in self._submissions_cache:
            self._submissions_cache[cik] = self._client.get(
                self._ep["submissions"].format(cik=cik)
            )
        return self._submissions_cache[cik]

    # ── Uncached endpoints ────────────────────────────────────────────────────

    def company_facts(self, cik: str) -> dict:
        """All XBRL-tagged financials for a company across every filing."""
        return self._client.get(self._ep["company_facts"].format(cik=cik))

    def filing_document(self, cik: str, accession: str, doc: str) -> str | bytes:
        """Raw content of one document (HTML or PDF) inside a filing."""
        url = self._ep["filing_doc"].format(
            cik=cik.lstrip("0"),
            accession=accession.replace("-", ""),
            doc=doc,
        )
        return self._client.get(url)

    def filing_index(self, cik: str, accession_id: str) -> dict:
        """
        Parse the EDGAR filing index page for one accession.
        Returns dict with primary_doc, viewer_url, and documents list.
        """
        accn_dashed  = normalise_accn(accession_id)
        accn_clean   = accn_dashed.replace("-", "")
        cik_stripped = cik.lstrip("0")
        url = (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{cik_stripped}/{accn_clean}/{accn_dashed}-index.htm"
        )
        html = self._client.get(url)

        base = (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{cik_stripped}/{accn_clean}/"
        )
        documents = []
        for row in re.finditer(r"<tr[^>]*>.*?</tr>", html, re.DOTALL | re.IGNORECASE):
            cells = re.findall(r"<td[^>]*>(.*?)</td>", row.group(), re.DOTALL | re.IGNORECASE)
            if len(cells) < 3:
                continue

            def _text(s: str) -> str:
                return re.sub(r"<[^>]+>", "", s).strip()

            seq  = _text(cells[0])
            desc = _text(cells[1]) if len(cells) > 1 else ""
            href = (re.search(r'href="([^"]+)"', cells[2], re.IGNORECASE) or [None, None])[1]
            fname = href.split("/")[-1] if href else _text(cells[2])
            dtype = _text(cells[3]) if len(cells) > 3 else ""
            size  = _text(cells[4]) if len(cells) > 4 else ""
            if not fname or not seq.isdigit():
                continue
            documents.append({
                "sequence": seq, "description": desc,
                "document": fname, "url": base + fname,
                "type": dtype, "size": size,
            })

        primary_doc = next(
            (d["document"] for d in documents if d["type"] in ("10-K", "10-K/A", "20-F", "20-F/A")),
            documents[0]["document"] if documents else None,
        )

        return {
            "accession_id": accn_dashed,
            "viewer_url":   url,
            "primary_doc":  primary_doc,
            "documents":    documents,
        }

    # ── Helpers that combine multiple endpoint calls ───────────────────────────

    def filing_meta(self, cik: str, accn: str) -> dict:
        """Return {period, filed, form} for one accession from the submissions JSON."""
        for block in self._submission_blocks(cik):
            for i, a in enumerate(block.get("accessionNumber", [])):
                if a == accn:
                    return {
                        "period": block.get("reportDate",  [])[i],
                        "filed":  block.get("filingDate",  [])[i],
                        "form":   block.get("form",        [])[i],
                    }
        return {}

    def primary_doc(self, cik: str, accession_id: str) -> str | None:
        """Primary document filename from submissions JSON (no extra HTTP call if cached)."""
        accn_dashed = normalise_accn(accession_id)
        for block in self._submission_blocks(cik):
            for accn, pdoc in zip(
                block.get("accessionNumber", []),
                block.get("primaryDocument", []),
            ):
                if accn == accn_dashed:
                    return pdoc or None
        return None

    def all_filing_blocks(self, cik: str) -> list[dict]:
        """All submission block dicts — recent page + any paginated extras."""
        return list(self._submission_blocks(cik))

    def _submission_blocks(self, cik: str):
        filing_data = self.submissions(cik).get("filings", {})
        yield filing_data.get("recent", {})
        for page in filing_data.get("files", []):
            yield self._client.get(_SUBMISSIONS_PAGE.format(name=page["name"]))
