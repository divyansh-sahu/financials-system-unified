import json
import logging
from pathlib import Path

logger = logging.getLogger("sources.sec")

TAXONOMY_DIR  = Path(__file__).parent
_DATA_FILE    = TAXONOMY_DIR / "gaap" / "data.json"
_IFRS_FILE    = TAXONOMY_DIR / "ifrs" / "data.json"

# Lazy-loaded datasets
_raw_data:      dict[str, dict] | None = None
_ifrs_raw_data: dict[str, dict] | None = None


def _load_raw() -> dict[str, dict]:
    # data.json (taxonomy tag popularity per year) is OPTIONAL — it only re-sorts and
    # auto-expands the curated map.py tags. If it's absent, extraction falls back to the
    # curated map.py order, so we degrade gracefully instead of crashing.
    global _raw_data
    if _raw_data is None:
        try:
            _raw_data = json.loads(_DATA_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            logger.warning("taxonomy %s missing — using curated map.py tags only", _DATA_FILE.name)
            _raw_data = {}
    return _raw_data


def _load_ifrs_raw() -> dict[str, dict]:
    global _ifrs_raw_data
    if _ifrs_raw_data is None:
        try:
            _ifrs_raw_data = json.loads(_IFRS_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            logger.warning("taxonomy %s missing — using curated map.py tags only", _IFRS_FILE.name)
            _ifrs_raw_data = {}
    return _ifrs_raw_data


def available_years() -> list[int]:
    """Return sorted list of taxonomy years present in data.json."""
    return sorted(int(y) for y in _load_raw())


_manager_cache:      dict[int, "TaxonomyManager"] = {}
_ifrs_manager_cache: dict[int, "TaxonomyManager"] = {}


def taxonomy_for_year(fiscal_year: int) -> "TaxonomyManager":
    """
    Return a cached TaxonomyManager for the best-matching US-GAAP taxonomy year.
    Prefers exact match, then nearest older year, then oldest available.
    """
    years = available_years()
    if years:
        candidates = [y for y in years if y <= fiscal_year]
        best = max(candidates) if candidates else min(years)
    else:
        best = 0        # no data.json → empty manager, extraction uses curated map.py tags
    if best not in _manager_cache:
        _manager_cache[best] = TaxonomyManager(year=best, ifrs=False)
    return _manager_cache[best]


def available_ifrs_years() -> list[int]:
    """Return sorted list of IFRS taxonomy years present in ifrs_data.json."""
    return sorted(int(y) for y in _load_ifrs_raw())


def ifrs_taxonomy(fiscal_year: int = 2025) -> "TaxonomyManager":
    """
    Return a cached TaxonomyManager for the best-matching IFRS taxonomy year.
    Prefers exact match, then nearest older year, then oldest available.
    Mirrors the behaviour of taxonomy_for_year() for US-GAAP.
    """
    years = available_ifrs_years()
    if years:
        candidates = [y for y in years if y <= fiscal_year]
        best = max(candidates) if candidates else min(years)
    else:
        best = 0        # no ifrs data.json → empty manager, extraction uses curated map.py tags
    if best not in _ifrs_manager_cache:
        _ifrs_manager_cache[best] = TaxonomyManager(year=best, ifrs=True)
    return _ifrs_manager_cache[best]


class TaxonomyManager:
    """
    Thin wrapper over taxonomy/data.json (US-GAAP) or taxonomy/ifrs_data.json (IFRS).
    Provides tag validation and ordered tag lists.
    """

    def __init__(self, year: int = 2024, ifrs: bool = False):
        if ifrs:
            raw      = _load_ifrs_raw()
            datafile = _IFRS_FILE
        else:
            raw      = _load_raw()
            datafile = _DATA_FILE
        self.year  = year
        self.ifrs  = ifrs
        # Missing year/data → empty index. get_tags() then returns the candidate map.py
        # tags unchanged (all treated as "unknown"), so extraction still works.
        year_data = raw.get(str(year), {})
        # _index: {tag: {prefix, filer_count, deprecated}}
        self._index: dict[str, dict] = {
            name: {
                "prefix":      entry["p"],
                "filer_count": entry.get("fc", 0),
                "deprecated":  entry.get("d", False),
            }
            for name, entry in year_data.items()
        }

    def validate(self, tag: str) -> bool:
        """True if the tag exists in this taxonomy version."""
        return tag in self._index

    def info(self, tag: str) -> dict:
        """Returns {prefix, filer_count, deprecated} for a tag, or {} if not found."""
        return self._index.get(tag, {})

    def get_tags(self, candidates: list[str]) -> list[str]:
        """
        Given a list of candidate tag names:
          1. Tags known to this taxonomy sorted by filer_count descending
          2. Unknown candidates appended as fallbacks (may exist in older filings)
        """
        known   = [t for t in candidates if t in self._index]
        known.sort(key=lambda t: self._index[t]["filer_count"], reverse=True)
        unknown = [t for t in candidates if t not in self._index]
        return known + unknown

    def missing(self, candidates: list[str]) -> list[str]:
        """Returns candidates not present in this taxonomy year."""
        return [t for t in candidates if t not in self._index]

    def auto_expand_field(self, field: str, min_fc: int = 30) -> list[str]:
        """
        Return additional tags from this taxonomy year that match the field's concept pattern.

        Patterns are defined in taxonomy/gaap/concepts.py (US-GAAP) and
        taxonomy/ifrs/concepts.py (IFRS). Tags are sorted by filer_count descending
        and are intended as fallbacks after the curated primary list in map.py.
        """
        if self.ifrs:
            try:
                from taxonomy.ifrs.concepts import CONCEPT_PATTERNS
            except ImportError:
                return []
        else:
            try:
                from taxonomy.gaap.concepts import CONCEPT_PATTERNS
            except ImportError:
                return []

        pattern = CONCEPT_PATTERNS.get(field)
        if not pattern:
            return []

        includes = pattern.get("include", [])
        excludes = pattern.get("exclude", [])
        threshold = pattern.get("min_fc", min_fc)

        matched: list[tuple[str, int]] = []
        for tag, info in self._index.items():
            if info.get("deprecated"):
                continue
            if not any(p in tag for p in includes):
                continue
            if any(p in tag for p in excludes):
                continue
            fc = info.get("filer_count", 0)
            if fc < threshold:
                continue
            matched.append((tag, fc))

        return [tag for tag, _ in sorted(matched, key=lambda x: x[1], reverse=True)]
