"""
XBRLRouter — detects the filing standard and delegates to the correct extractor.

  GAAPExtractor  →  10-K / 10-K/A  (us-gaap namespace)
  IFRSExtractor  →  20-F / 20-F/A  (ifrs-full namespace)

Both extractors produce the same output field names so the same Pydantic models
(IncomeStatement, BalanceSheet, CashFlow) are used for both standards.
"""

from .gaap_extractor import GAAPExtractor
from .ifrs_extractor import IFRSExtractor


def is_ifrs_filer(facts: dict) -> bool:
    """True if the company files under IFRS (has data in the ifrs-full namespace)."""
    return bool(facts.get("ifrs-full"))


class XBRLRouter:
    """
    Thin router: detects GAAP vs IFRS and delegates all operations to the
    appropriate specialist extractor.

    All public methods accept `facts` and route automatically — callers do not
    need to know which standard the company uses.
    """

    def __init__(self):
        self._gaap = GAAPExtractor()
        self._ifrs = IFRSExtractor()

    def _extractor(self, facts: dict):
        return self._ifrs if is_ifrs_filer(facts) else self._gaap

    # ── Snapshot ──────────────────────────────────────────────────────────────

    def build_snapshot(
        self, facts: dict, accession: str, period_end: str
    ) -> dict[str, float]:
        """Route to the correct extractor's build_snapshot."""
        return self._extractor(facts).build_snapshot(facts, accession, period_end)

    # ── Field extraction ──────────────────────────────────────────────────────

    def extract(
        self, snapshot: dict[str, float], facts: dict, fiscal_year: int, fields: set[str]
    ) -> dict:
        """Route to the correct extractor's extract."""
        return self._extractor(facts).extract(snapshot, fiscal_year, fields)

    def pick_tag_values(
        self, facts: dict, field: str, fiscal_year: int
    ) -> dict[str, dict]:
        """Route to the correct extractor's pick_tag_values."""
        return self._extractor(facts).pick_tag_values(facts, field, fiscal_year)

    # ── Tag lists (for get_mapped / taxonomy API) ─────────────────────────────

    def tags_for_filer(self, facts: dict, fiscal_year: int) -> dict[str, list[str]]:
        """Full tag list for this filer's standard and taxonomy year."""
        return self._extractor(facts).tags(fiscal_year)

    def gaap_tags(self, fiscal_year: int) -> dict[str, list[str]]:
        """GAAP tag list — used by /taxonomy endpoint and gaap_tags_for_year()."""
        return self._gaap.tags(fiscal_year)

    def ifrs_tags(self, fiscal_year: int) -> dict[str, list[str]]:
        """IFRS tag list — used by /taxonomy endpoint."""
        return self._ifrs.tags(fiscal_year)

    # ── Passthrough helpers (for service.py) ──────────────────────────────────

    def is_ifrs_filer(self, facts: dict) -> bool:
        return is_ifrs_filer(facts)
