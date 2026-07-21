"""
iXBRL (inline XBRL) parser for Companies House annual accounts documents.

Extracts financial data from XHTML documents produced by UK accountancy software.
Handles FRS 102, UK-GAAP, and IFRS namespaces.
"""

import re
import warnings
from bs4 import BeautifulSoup, Tag


def _local(qname: str) -> str:
    return qname.split(":")[-1] if ":" in qname else qname


def _parse_contexts(soup) -> dict[str, dict]:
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


def _parse_units(soup) -> dict[str, str]:
    units: dict[str, str] = {}
    for el in soup.find_all(re.compile(r"(?i)(xbrli:)?unit")):
        uid = el.get("id")
        if not uid:
            continue
        measure = el.find(re.compile(r"(?i)(xbrli:)?measure"))
        if measure:
            m = measure.get_text(strip=True)
            units[uid] = m.split(":")[-1].upper()
    return units


_CLEAN_RE = re.compile(r"[\s,\xa0]")


def _parse_value(el: Tag) -> float | None:
    if el.get("nil") in ("true", "True", "1"):
        return None
    raw     = el.get_text(strip=True)
    cleaned = _CLEAN_RE.sub("", raw)
    if not cleaned:
        return None
    try:
        val = float(cleaned)
    except ValueError:
        return None
    scale_attr = el.get("scale") or el.get("xbrli:scale")
    if scale_attr:
        try:
            val *= 10 ** int(scale_attr)
        except (ValueError, TypeError):
            pass
    if el.get("sign") == "-":
        val = -val
    return val


def _pick_period_end(contexts: dict[str, dict]) -> str | None:
    dates: list[str] = []
    for ctx in contexts.values():
        d = ctx.get("end") or ctx.get("instant")
        if d and re.match(r"\d{4}-\d{2}-\d{2}", d):
            dates.append(d)
    return max(dates) if dates else None


def _is_current_period(ctx: dict, period_end: str) -> bool:
    end = ctx.get("end") or ctx.get("instant")
    return end == period_end


def build_snapshot(html: str) -> tuple[dict[str, float], str, str]:
    """
    Parse iXBRL HTML and return (snapshot, period_end, currency).
    snapshot: {LocalTagName: value_in_full_units} for the current period.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        soup = BeautifulSoup(html, "lxml")

    contexts   = _parse_contexts(soup)
    units      = _parse_units(soup)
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

        if period_end and not _is_current_period(ctx, period_end):
            continue

        if unit and unit.lower() in ("shares", "pure", "1"):
            continue

        val = _parse_value(el)
        if val is None:
            continue

        if local not in snapshot:
            snapshot[local] = val

        if unit:
            currency_counts[unit] = currency_counts.get(unit, 0) + 1

    currency = "GBP"
    if currency_counts:
        currency = max(currency_counts, key=currency_counts.get)

    return snapshot, period_end or "", currency


def build_full_snapshot(html: str) -> tuple[dict[str, dict[str, float]], str, str]:
    """
    Parse iXBRL and return ALL numeric tags grouped by year.
    Returns (years, period_end, currency) where years = {"2025": {tag: value}, "2024": {...}}.
    Includes both current and prior year comparatives.
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        soup = BeautifulSoup(html, "lxml")

    contexts   = _parse_contexts(soup)
    units      = _parse_units(soup)
    period_end = _pick_period_end(contexts)

    years: dict[str, dict[str, float]] = {}
    currency_counts: dict[str, int] = {}

    for el in soup.find_all(re.compile(r"(?i)ix:nonfraction")):
        name = el.get("name", "")
        if not name:
            continue
        local    = _local(name)
        ctx_ref  = el.get("contextref") or el.get("contextRef")
        unit_ref = el.get("unitref") or el.get("unitRef")
        ctx      = contexts.get(ctx_ref, {})
        unit     = units.get(unit_ref, "")

        if unit and unit.lower() in ("shares", "pure", "1"):
            continue

        val = _parse_value(el)
        if val is None:
            continue

        period = ctx.get("end") or ctx.get("instant") or ""
        year   = period[:4] if len(period) >= 4 else ""
        if not year:
            continue

        if unit:
            currency_counts[unit] = currency_counts.get(unit, 0) + 1

        if year not in years:
            years[year] = {}
        if local not in years[year]:
            years[year][local] = val

    currency = "GBP"
    if currency_counts:
        currency = max(currency_counts, key=currency_counts.get)

    return years, period_end or "", currency


def detect_filing_standard(html: str) -> str:
    """Returns one of: 'IFRS', 'FRS-101', 'FRS-102', 'UK-GAAP'."""
    low = html[:8000].lower()
    if "ifrs-full" in low or "xbrl.iasb.org" in low:
        return "IFRS"
    if "frs-101" in low or "frs101" in low:
        return "FRS-101"
    if "frs-102" in low or "frs102" in low or "xbrl.frc.org.uk" in low:
        return "FRS-102"
    if "uk-gaap" in low or "xbrl.org/uk/gaap" in low:
        return "UK-GAAP"
    return "FRS-102"
