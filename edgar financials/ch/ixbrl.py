"""
iXBRL (inline XBRL) parser for Companies House annual accounts documents.

Extracts financial data from XHTML documents produced by UK accountancy software.
Handles FRS 102, UK-GAAP, and IFRS namespaces.

Output: flat dict {tag_local_name: value} for the current reporting period,
where values are in full monetary units (GBP, USD, etc.).
"""

import re
import warnings
from bs4 import BeautifulSoup, Tag


# ── Namespace stripping ───────────────────────────────────────────────────────

def _local(qname: str) -> str:
    """'core:Turnover'  →  'Turnover'"""
    return qname.split(":")[-1] if ":" in qname else qname


# ── Context parsing ───────────────────────────────────────────────────────────

def _parse_contexts(soup) -> dict[str, dict]:
    """
    Return {context_id: {"instant": "YYYY-MM-DD"} | {"start": ..., "end": ...}}.
    Looks in both xbrli:context and plain context elements.
    """
    contexts: dict[str, dict] = {}
    for el in soup.find_all(re.compile(r"(?i)(xbrli:)?context")):
        cid = el.get("id")
        if not cid:
            continue
        instant = el.find(re.compile(r"(?i)(xbrli:)?instant"))
        if instant:
            contexts[cid] = {"instant": instant.get_text(strip=True)}
            continue
        start = el.find(re.compile(r"(?i)(xbrli:)?startdate"))
        end   = el.find(re.compile(r"(?i)(xbrli:)?enddate"))
        if end:
            contexts[cid] = {
                "start": start.get_text(strip=True) if start else None,
                "end":   end.get_text(strip=True),
            }
    return contexts


# ── Unit parsing ──────────────────────────────────────────────────────────────

def _parse_units(soup) -> dict[str, str]:
    """Return {unit_id: iso_currency_code}."""
    units: dict[str, str] = {}
    for el in soup.find_all(re.compile(r"(?i)(xbrli:)?unit")):
        uid = el.get("id")
        if not uid:
            continue
        measure = el.find(re.compile(r"(?i)(xbrli:)?measure"))
        if measure:
            m = measure.get_text(strip=True)
            # "iso4217:GBP" → "GBP",  "GBP" → "GBP"
            units[uid] = m.split(":")[-1].upper()
    return units


# ── Value extraction ──────────────────────────────────────────────────────────

_CLEAN_RE = re.compile(r"[\s,\xa0]")

def _parse_value(el: Tag) -> float | None:
    if el.get("nil") in ("true", "True", "1"):
        return None
    raw = el.get_text(strip=True)
    cleaned = _CLEAN_RE.sub("", raw)
    if not cleaned:
        return None
    try:
        val = float(cleaned)
    except ValueError:
        return None
    # iXBRL scale attribute: e.g. scale="3" means displayed value × 10³
    scale_attr = el.get("scale") or el.get("xbrli:scale")
    if scale_attr:
        try:
            val *= 10 ** int(scale_attr)
        except (ValueError, TypeError):
            pass
    # sign="-" means the value should be negated
    if el.get("sign") == "-":
        val = -val
    return val


# ── Period selection ──────────────────────────────────────────────────────────

def _pick_period_end(contexts: dict[str, dict]) -> str | None:
    """
    Heuristic: return the most recent 'end' date from all duration contexts,
    which corresponds to the current year's reporting period.
    """
    dates: list[str] = []
    for ctx in contexts.values():
        d = ctx.get("end") or ctx.get("instant")
        if d and re.match(r"\d{4}-\d{2}-\d{2}", d):
            dates.append(d)
    return max(dates) if dates else None


def _is_current_period(ctx: dict, period_end: str) -> bool:
    """True if this context covers the current reporting period."""
    end = ctx.get("end") or ctx.get("instant")
    return end == period_end


# ── Main parser ───────────────────────────────────────────────────────────────

def build_snapshot(html: str) -> tuple[dict[str, float], str, str]:
    """
    Parse iXBRL HTML and return:
      (snapshot, period_end, currency)

    snapshot: {LocalTagName: value_in_full_units}  for the current period.
    period_end: "YYYY-MM-DD" most recent period end date.
    currency: ISO 4217 code (e.g. "GBP").
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        soup = BeautifulSoup(html, "lxml")

    contexts = _parse_contexts(soup)
    units     = _parse_units(soup)
    period_end = _pick_period_end(contexts)

    snapshot: dict[str, float] = {}
    currency_counts: dict[str, int] = {}

    for el in soup.find_all(re.compile(r"(?i)ix:nonfraction")):
        name = el.get("name", "")
        if not name:
            continue
        local = _local(name)

        ctx_ref  = el.get("contextref") or el.get("contextRef")
        unit_ref = el.get("unitref") or el.get("unitRef")

        ctx  = contexts.get(ctx_ref, {})
        unit = units.get(unit_ref, "")

        # Skip if not the current period
        if period_end and not _is_current_period(ctx, period_end):
            continue

        # Skip non-monetary (shares, ratios)
        if unit and unit.lower() in ("shares", "pure", "1"):
            continue

        val = _parse_value(el)
        if val is None:
            continue

        # Only overwrite if same tag not already set from current period
        if local not in snapshot:
            snapshot[local] = val

        if unit:
            currency_counts[unit] = currency_counts.get(unit, 0) + 1

    # Determine reporting currency (most common monetary unit)
    currency = "GBP"
    if currency_counts:
        currency = max(currency_counts, key=currency_counts.get)

    return snapshot, period_end or "", currency


def detect_filing_standard(html: str) -> str:
    """
    Detect the accounting standard from namespace declarations.
    Returns one of: "IFRS", "FRS-101", "FRS-102", "UK-GAAP", "UNKNOWN".
    """
    low = html[:8000].lower()
    if "ifrs-full" in low or "xbrl.iasb.org" in low:
        return "IFRS"
    if "frs-101" in low or "frs101" in low:
        return "FRS-101"
    if "frs-102" in low or "frs102" in low or "xbrl.frc.org.uk" in low:
        return "FRS-102"
    if "uk-gaap" in low or "xbrl.org/uk/gaap" in low:
        return "UK-GAAP"
    return "FRS-102"   # most common default for CH filings
