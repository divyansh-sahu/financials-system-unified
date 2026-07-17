"""
US-GAAP XBRL extraction pipeline.

Handles 10-K and 10-K/A filers only. Reads exclusively from the us-gaap namespace.

Two-step pipeline:
  1. build_snapshot()  →  flat {tag: value} for one accession + period
  2. extract()         →  {field: value} via the GAAP taxonomy map
"""

from datetime import date
from .taxonomy.manager import taxonomy_for_year
from .taxonomy.gaap.map import MAP as GAAP_MAP
from .utils import fill_derived

ANNUAL_FORMS = frozenset({"10-K", "10-K/A", "20-F", "20-F/A"})
# Non-monetary units to skip; everything else (USD, EUR, CNY, JPY, GBP, etc.) is allowed
_SKIP_UNITS  = frozenset({"pure", "shares", "USD/shares", "EUR/shares", "CNY/shares", "JPY/shares"})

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


class GAAPExtractor:
    """
    Extracts and maps XBRL data from US-GAAP (10-K) filings.

    Reads only the us-gaap namespace. Uses the two-tier waterfall:
      Tier 1 — curated tags from taxonomy/gaap/map.py  (ordered by preference)
      Tier 2 — auto-discovered tags from taxonomy/gaap/concepts.py patterns
    """

    def __init__(self):
        self._cache: dict[int, dict[str, list[str]]] = {}

    # ── Public interface ──────────────────────────────────────────────────────

    def build_snapshot(
        self, facts: dict, accession: str, period_end: str
    ) -> dict[str, float]:
        """
        Flat {tag: value} for one annual GAAP filing.

        Filters to: accn == accession, form in ANNUAL_FORMS, end == period_end,
        annual duration (10–14 months). Falls back to any annual record for the
        same period_end when accession is not yet indexed by SEC.
        """
        namespace = facts.get("us-gaap", {})
        snapshot: dict[str, float] = {}

        for tag, entry in namespace.items():
            for unit, recs in entry.get("units", {}).items():
                if unit in _SKIP_UNITS or "/" in unit:
                    continue
                for r in recs:
                    if (
                        r.get("accn") == accession
                        and r.get("form") in ANNUAL_FORMS
                        and r.get("end") == period_end
                        and _is_annual_duration(r.get("start"), period_end)
                    ):
                        # Prefer the first-seen currency (home currency for 20-F filers)
                        # rather than overwriting with a later USD translation.
                        snapshot.setdefault(tag, r["val"])
                        break

        if not snapshot and period_end:
            for tag, entry in namespace.items():
                for unit, recs in entry.get("units", {}).items():
                    if unit in _SKIP_UNITS or "/" in unit:
                        continue
                    for r in recs:
                        if (
                            r.get("form") in ANNUAL_FORMS
                            and r.get("end") == period_end
                            and _is_annual_duration(r.get("start"), period_end)
                        ):
                            snapshot.setdefault(tag, r["val"])
                            break

        return snapshot

    def extract(
        self, snapshot: dict[str, float], fiscal_year: int, fields: set[str]
    ) -> dict:
        """Map snapshot tags → output fields using the GAAP taxonomy for this year."""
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
        Waterfall across ALL GAAP tags for a field, building a full multi-year timeline.

        Processes tags lowest-priority-first so higher-priority tags overwrite them,
        giving the most authoritative value per period_end.
        """
        tags      = self.tags(fiscal_year).get(field, [])
        namespace = facts.get("us-gaap", {})

        merged: dict[str, dict] = {}
        for tag in reversed(tags):
            entry = namespace.get(tag)
            if not entry:
                continue
            units    = entry.get("units", {})
            # Accept any monetary unit (USD, EUR, CNY, JPY, GBP, ...); skip non-monetary
            raw_list = next(
                (recs for unit, recs in units.items()
                 if unit not in _SKIP_UNITS and "/" not in unit),
                None,
            )
            if raw_list:
                merged.update(self._annual_values(raw_list))
        return merged

    def tags(self, year: int) -> dict[str, list[str]]:
        """
        Full tag list for every GAAP field, for this taxonomy year.

        Two-tier waterfall:
          1. Curated tags from map.py   — precise ordering, tried first.
          2. Auto-expanded from the     — discovered via concept patterns in
             year's taxonomy data.        concepts.py; appended as fallbacks.
        """
        tm = taxonomy_for_year(year)
        if tm.year not in self._cache:
            result: dict[str, list[str]] = {}
            for field, curated in GAAP_MAP.items():
                primary  = tm.get_tags(curated)
                expanded = tm.auto_expand_field(field)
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
