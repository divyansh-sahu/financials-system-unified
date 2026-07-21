"""
IFRS XBRL extraction pipeline.

Handles 20-F and 20-F/A filers only. Reads exclusively from the ifrs-full namespace.

Two-step pipeline:
  1. build_snapshot()  →  flat {tag: value} for one accession + period
  2. extract()         →  {field: value} via the IFRS taxonomy map

Output field names are identical to GAAP (same IncomeStatement / BalanceSheet /
CashFlow Pydantic models are used for both standards). Only the tag lookup
differs — each field maps to the IFRS equivalent tag(s) for that concept.
"""

from datetime import date
from .taxonomy.manager import ifrs_taxonomy
from .taxonomy.ifrs.map import MAP as IFRS_MAP
from .utils import fill_derived

ANNUAL_FORMS = frozenset({"20-F", "20-F/A"})
_SHARE_UNITS = frozenset({"shares"})


def _detect_currency(namespace: dict) -> str:
    """
    Return the primary monetary currency used in this IFRS filing.
    Picks whichever currency has the most recent 20-F data on Revenue / Assets.
    Prefers USD only when it has data as recent as the local currency.
    """
    best_currency = "USD"
    best_date     = ""

    for tag in ("Revenue", "RevenueFromContractsWithCustomers", "Assets", "ProfitLoss"):
        if tag not in namespace:
            continue
        for unit, recs in namespace[tag].get("units", {}).items():
            if unit == "pure" or "shares" in unit.lower():
                continue
            for r in recs:
                if r.get("form") in ANNUAL_FORMS:
                    d = r.get("end", "")
                    if d > best_date:
                        best_date     = d
                        best_currency = unit
        if best_date:
            break   # found a reliable indicator tag

    if not best_date:
        # broader scan — most common monetary unit across all tags
        counts: dict[str, int] = {}
        for entry in namespace.values():
            for unit in entry.get("units", {}):
                if unit != "pure" and "shares" not in unit.lower():
                    counts[unit] = counts.get(unit, 0) + 1
        best_currency = max(counts, key=counts.get) if counts else "USD"

    return best_currency

_MIN_MONTHS = 10
_MAX_MONTHS = 14


def _is_annual_duration(start: str | None, end: str) -> bool:
    if not start:
        return True
    try:
        s = date.fromisoformat(start)
        e = date.fromisoformat(end)
        months = (e.year - s.year) * 12 + (e.month - s.month)
        return _MIN_MONTHS <= months <= _MAX_MONTHS
    except ValueError:
        return True


class IFRSExtractor:
    """
    Extracts and maps XBRL data from IFRS (20-F) filings.

    Reads only the ifrs-full namespace. Uses the two-tier waterfall:
      Tier 1 — curated tags from taxonomy/ifrs/map.py  (ordered by preference)
      Tier 2 — auto-discovered tags from taxonomy/ifrs/concepts.py patterns
                (min_fc=0 since IFRS taxonomy records no filer usage data)

    Output uses the same field names as GAAPExtractor — both feed the same
    IncomeStatement, BalanceSheet, CashFlow models.
    """

    def __init__(self):
        self._cache: dict[int, dict[str, list[str]]] = {}

    # ── Public interface ──────────────────────────────────────────────────────

    def build_snapshot(
        self, facts: dict, accession: str, period_end: str
    ) -> dict[str, float]:
        """
        Flat {tag: value} for one annual IFRS filing.

        Filters to: accn == accession, form in ANNUAL_FORMS, end == period_end,
        annual duration (10–14 months). Falls back to any annual record for the
        same period_end when accession is not yet indexed by SEC.
        """
        namespace  = facts.get("ifrs-full", {})
        currency   = _detect_currency(namespace)
        valid_units = frozenset({currency, f"{currency}/shares", "shares", "USD/shares"})
        snapshot: dict[str, float] = {}

        for tag, entry in namespace.items():
            for unit, recs in entry.get("units", {}).items():
                if unit not in valid_units:
                    continue
                for r in recs:
                    if (
                        r.get("accn") == accession
                        and r.get("form") in ANNUAL_FORMS
                        and r.get("end") == period_end
                        and _is_annual_duration(r.get("start"), period_end)
                    ):
                        snapshot[tag] = r["val"]
                        break

        if not snapshot and period_end:
            for tag, entry in namespace.items():
                for unit, recs in entry.get("units", {}).items():
                    if unit not in valid_units:
                        continue
                    for r in recs:
                        if (
                            r.get("form") in ANNUAL_FORMS
                            and r.get("end") == period_end
                            and _is_annual_duration(r.get("start"), period_end)
                        ):
                            snapshot[tag] = r["val"]
                            break

        return snapshot

    def extract(
        self, snapshot: dict[str, float], fiscal_year: int, fields: set[str]
    ) -> dict:
        """Map snapshot tags → output fields using the IFRS taxonomy for this year."""
        resolved = self.tags(fiscal_year)
        result: dict = {}
        for field in fields:
            for tag in resolved.get(field, []):
                if tag in snapshot:
                    result[field] = snapshot[tag]
                    break
        fill_derived(result)
        return result

    def pick_tag_values(
        self, facts: dict, field: str, fiscal_year: int
    ) -> dict[str, dict]:
        """
        Waterfall across ALL IFRS tags for a field, building a full multi-year timeline.

        Processes tags lowest-priority-first so higher-priority tags overwrite them,
        giving the most authoritative value per period_end.
        """
        tags      = self.tags(fiscal_year).get(field, [])
        namespace = facts.get("ifrs-full", {})
        currency  = _detect_currency(namespace)

        merged: dict[str, dict] = {}
        for tag in reversed(tags):
            entry = namespace.get(tag)
            if not entry:
                continue
            units = entry.get("units", {})
            # prefer detected currency, fall back to shares / USD/shares
            raw_list = (
                units.get(currency)
                or units.get("shares")
                or units.get(f"{currency}/shares")
                or units.get("USD/shares")
            )
            if raw_list:
                merged.update(self._annual_values(raw_list))
        return merged

    def tags(self, year: int) -> dict[str, list[str]]:
        """
        Full tag list for every IFRS field, for this taxonomy year.

        Two-tier waterfall:
          1. Curated tags from ifrs/map.py — precise ordering, tried first.
          2. Auto-expanded from the year's — discovered via concept patterns in
             IFRS taxonomy data.             ifrs/concepts.py; appended as fallbacks.
             min_fc=0 because IFRS taxonomy records no filer usage data.
        """
        tm = ifrs_taxonomy(year)
        if tm.year not in self._cache:
            result: dict[str, list[str]] = {}
            for field, curated in IFRS_MAP.items():
                primary  = tm.get_tags(curated)
                # min_fc=0: IFRS taxonomy has no filer usage data (all fc=0)
                expanded = tm.auto_expand_field(field, min_fc=0)
                seen     = set(primary)
                result[field] = primary + [t for t in expanded if t not in seen]
            self._cache[tm.year] = result
        return self._cache[tm.year]

    # ── Private ───────────────────────────────────────────────────────────────

    @staticmethod
    def _annual_values(units: list[dict]) -> dict[str, dict]:
        """Keep the most-recently-filed annual record per period_end."""
        annual: dict[str, dict] = {}
        for rec in units:
            if rec.get("form") not in ANNUAL_FORMS:
                continue
            end = rec.get("end", "")
            if not end:
                continue
            if not _is_annual_duration(rec.get("start"), end):
                continue
            if end not in annual or rec.get("filed", "") > annual[end]["filed"]:
                annual[end] = {
                    "val":   rec["val"],
                    "fy":    rec.get("fy"),
                    "form":  rec.get("form"),
                    "filed": rec.get("filed", ""),
                }
        return annual
