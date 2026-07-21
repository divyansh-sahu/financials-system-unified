"""Response normalisation — flattens per-source input models into the unified output schema."""

import calendar

from models.responses import EntityType

_CH_PUBLIC = {
    "plc",
    "european-public-limited-liability-company-se",
    "old-public-company",
}
_CH_PRIVATE = {
    "ltd",
    "private-unlimited",
    "private-unlimited-nsc",
    "private-limited-guarant-nsc",
    "private-limited-guarant-nsc-limited-exemption",
    "private-limited-shares-section-30-exemption",
}
_CH_PARTNERSHIP = {
    "llp",
    "lp",
    "limited-partnership",
    "scottish-partnership",
    "scottish-limited-partnership",
}

_MONTH_ABBR = {i: calendar.month_abbr[i] for i in range(1, 13)}


def map_ch_entity_type(ch_type: str | None) -> EntityType:
    if not ch_type:
        return "other"
    t = ch_type.lower()
    if t in _CH_PUBLIC:
        return "public"
    if t in _CH_PRIVATE:
        return "private"
    if t in _CH_PARTNERSHIP:
        return "partnership"
    return "other"


def map_edgar_entity_type(tickers: list) -> EntityType:
    return "public" if tickers else "private"


def format_fiscal_year_end(mmdd: str | None) -> str | None:
    """Convert MMDD string to "Mon DD" e.g. "0926" → "Sep 26"."""
    if not mmdd or len(mmdd) != 4:
        return None
    try:
        month = int(mmdd[:2])
        day   = int(mmdd[2:])
        return f"{_MONTH_ABBR[month]} {day}"
    except (ValueError, KeyError):
        return None


def format_fiscal_year_end_from_parts(month: str | None, day: str | None) -> str | None:
    """Convert CH accounting_reference_date parts to "Mon DD" e.g. month=12, day=31 → "Dec 31"."""
    if not month or not day:
        return None
    try:
        return f"{_MONTH_ABBR[int(month)]} {int(day)}"
    except (ValueError, KeyError):
        return None


# ── Response normalisers ──────────────────────────────────────────────────────

def _edgar_location(r: dict) -> str | None:
    addr = r.get("registered_address") or {}
    city   = addr.get("city")
    region = addr.get("region") or r.get("state_of_incorporation")
    parts  = [p for p in [city, region, "US"] if p]
    return ", ".join(parts) or None


def _ch_location(r: dict) -> str | None:
    addr    = r.get("registered_address") or {}
    city    = addr.get("city")
    country = addr.get("country")
    parts   = [p for p in [city, country] if p]
    return ", ".join(parts) or None


def normalise_search_result(result: dict, source: str) -> dict:
    if source == "france":
        # France results already carry a `fr-`-prefixed id (from FranceService.search /
        # get_company). Handle both the search shape and the profile shape.
        raw_id = result.get("siren") or result.get("id", "")
        fid = raw_id if str(raw_id).startswith("fr-") else f"fr-{raw_id}"
        return {
            "id":                     fid,
            "name":                   result.get("name", ""),
            "source":                 "france",
            "location":               result.get("location"),
            "entity_type":            None,
            "latest_financial_report": result.get("latest_financial_report"),
        }
    if source == "edgar":
        raw_id = result.get("cik") or result.get("id", "")
        return {
            "id":                     f"sec-{raw_id}",
            "name":                   result.get("name", ""),
            "source":                 "edgar",
            "location":               _edgar_location(result),
            "entity_type":            map_edgar_entity_type(result.get("tickers") or []),
            "latest_financial_report": result.get("latest_10k"),
        }
    # companies_house
    raw_id = result.get("id") or result.get("company_number", "")
    # Support both raw CH API shape (accounts.last_accounts) and CompanyProfile model_dump (last_accounts)
    accounts = result.get("accounts") or {}
    last = accounts.get("last_accounts") or result.get("last_accounts") or {}
    made_up_to = last.get("made_up_to") or last.get("period_end_on")
    return {
        "id":                     f"chs-{raw_id}",
        "name":                   result.get("name") or result.get("company_name", ""),
        "source":                 "companies_house",
        "location":               _ch_location(result),
        "entity_type":            map_ch_entity_type(result.get("entity_type")),
        "latest_financial_report": made_up_to,
    }


def normalise_filing(filing: dict, source: str, company_id: str) -> dict:
    """
    Flatten Edgar FilingInfo, CH ChFilingInfo and France bilan entries to a common shape.
    company_id should be a raw (unprefixed) ID — we add the prefix here.
    """
    if source == "france":
        from sources.france.mapper import form_label
        period_end = filing.get("period_end", "")
        return {
            "company_id":         f"fr-{company_id}",
            "source":             "france",
            "report_id":          filing.get("report_id", ""),
            "form":               form_label(filing.get("type", "")),
            "period_end":         period_end,
            "filed_date":         filing.get("filed_date", ""),
            "fiscal_year":        int(period_end[:4]) if period_end else None,
            "has_structured_data": True,   # INPI bilansSaisis are always structured (no LLM)
            "download_url":       None,
            "view_url":           None,
        }
    if source == "edgar":
        return {
            "company_id":         f"sec-{company_id}",
            "source":             "edgar",
            "report_id":          filing.get("accession_id", ""),
            "form":               filing.get("form", ""),
            "period_end":         filing.get("period_end", ""),
            "filed_date":         filing.get("filed_date", ""),
            "fiscal_year":        filing.get("fiscal_year"),
            "has_structured_data": filing.get("has_xbrl", False),
            "download_url":       filing.get("download_url"),
            "view_url":           filing.get("view_url"),
        }
    # companies_house
    return {
        "company_id":         f"chs-{company_id}",
        "source":             "companies_house",
        "report_id":          filing.get("transaction_id", ""),
        "form":               filing.get("form", ""),
        "period_end":         filing.get("period_end", ""),
        "filed_date":         filing.get("filed_date", ""),
        "fiscal_year":        int(filing["period_end"][:4]) if filing.get("period_end") else None,
        "has_structured_data": filing.get("has_ixbrl", False),
        "download_url":       filing.get("download_url"),
        "view_url":           filing.get("view_url"),
    }


def normalise_company_profile(data: dict, source: str) -> dict:
    if source == "france":
        raw_id = data.get("siren") or data.get("id", "")
        fid = raw_id if str(raw_id).startswith("fr-") else f"fr-{raw_id}"
        return {
            "id":               fid,
            "name":             data.get("name", ""),
            "source":           "france",
            "status":           data.get("status"),
            "entity_type":      None,
            "jurisdiction":     "France",
            "date_of_creation": data.get("date_of_creation"),
            "date_of_cessation": None,
            "registered_address": data.get("registered_address"),
            "tickers":          [],
            "exchanges":        [],
            "sic_codes":        [],
            "sic_description":  data.get("activity"),
            "fiscal_year_end":  None,
            "filer_category":   None,
            "ein":              None,
            "phone":            None,
            "accounts":         None,
            "has_charges":      None,
            "has_insolvency_history": None,
        }
    if source == "edgar":
        raw_id = data.get("id") or data.get("cik", "")
        addr   = data.get("registered_address") or {}
        return {
            "id":               f"sec-{raw_id}" if not str(raw_id).startswith("sec-") else raw_id,
            "name":             data.get("name", ""),
            "source":           "edgar",
            "status":           data.get("status"),
            "entity_type":      map_edgar_entity_type(data.get("tickers") or []),
            "jurisdiction":     data.get("jurisdiction"),
            "date_of_creation": data.get("date_of_creation"),
            "date_of_cessation": data.get("date_of_cessation"),
            "registered_address": addr or None,
            "tickers":          data.get("tickers", []),
            "exchanges":        data.get("exchanges", []),
            "sic_codes":        data.get("sic_codes", []),
            "sic_description":  data.get("sic_description"),
            "fiscal_year_end":  format_fiscal_year_end(data.get("fiscal_year_end")),
            "filer_category":   data.get("filer_category"),
            "ein":              data.get("ein"),
            "phone":            data.get("phone"),
            "accounts":         None,
            "has_charges":      None,
            "has_insolvency_history": None,
        }
    # companies_house
    raw_id   = data.get("id") or data.get("company_number", "")
    addr     = data.get("registered_address") or {}
    accounts = data.get("accounts") or {}
    ard      = accounts.get("accounting_reference_date") or {}
    last     = accounts.get("last_accounts") or {}
    return {
        "id":               f"chs-{raw_id}" if not str(raw_id).startswith("chs-") else raw_id,
        "name":             data.get("name") or data.get("company_name", ""),
        "source":           "companies_house",
        "status":           data.get("status"),
        "entity_type":      map_ch_entity_type(data.get("entity_type")),
        "jurisdiction":     data.get("jurisdiction"),
        "date_of_creation": data.get("date_of_creation"),
        "date_of_cessation": data.get("date_of_cessation"),
        "registered_address": addr or None,
        "tickers":          [],
        "exchanges":        [],
        "sic_codes":        data.get("sic_codes", []),
        "sic_description":  data.get("sic_description"),
        "fiscal_year_end":  format_fiscal_year_end_from_parts(ard.get("month"), ard.get("day")),
        "filer_category":   None,
        "ein":              None,
        "phone":            None,
        "accounts": {
            "next_filing_due":        accounts.get("next_due"),
            "filing_overdue":         accounts.get("overdue"),
            "latest_financial_report": last.get("made_up_to"),
        } if accounts else None,
        "has_charges":           data.get("has_charges"),
        "has_insolvency_history": data.get("has_insolvency_history"),
    }


def normalise_financials(data: dict, source: str) -> dict:
    """Wrap both Edgar and CH financials in a unified envelope."""
    if source == "edgar":
        return {
            "company_id":        f"sec-{data.get('cik', '')}",
            "company_name":      data.get("name", ""),
            "source":            "edgar",
            "report_id":         data.get("accession_id", ""),
            "fiscal_year":       data.get("fiscal_year"),
            "period_end":        data.get("period_end", ""),
            "filed_date":        data.get("filed_date", ""),
            "form":              data.get("form", ""),
            "filing_standard":   data.get("filing_standard", "GAAP"),
            "reporting_currency": data.get("reporting_currency", "USD"),
            "values_unit":       "millions",
            "income_statement":  data.get("income_statement"),
            "balance_sheet":     data.get("balance_sheet"),
            "cash_flow":         data.get("cash_flow"),
        }
    # companies_house
    return {
        "company_id":        f"chs-{data.get('company_number', '')}",
        "company_name":      data.get("company_name", ""),
        "source":            "companies_house",
        "report_id":         data.get("transaction_id", ""),
        "fiscal_year":       int(data["period_end"][:4]) if data.get("period_end") else None,
        "period_end":        data.get("period_end", ""),
        "filed_date":        data.get("filed_date", ""),
        "form":              data.get("form", ""),
        "filing_standard":   data.get("filing_standard"),
        "reporting_currency": data.get("reporting_currency"),
        "values_unit":       "millions",
        "view_url":          f"https://find-and-update.company-information.service.gov.uk/company/{data.get('company_number', '')}/filing-history",
        "income_statement":  data.get("income_statement"),
        "balance_sheet":     data.get("balance_sheet"),
        "cash_flow":         data.get("cash_flow"),
        **({"parse_note": data["parse_note"]} if data.get("parse_note") else {}),
    }
