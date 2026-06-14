from typing import Literal, Optional
from pydantic import BaseModel
import calendar

EntityType = Literal["public", "private", "partnership", "other"]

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


class SearchResult(BaseModel):
    id: str
    name: str
    source: Literal["edgar", "companies_house"]
    location: Optional[str] = None
    entity_type: Optional[EntityType] = None
    latest_financial_report: Optional[str] = None


class RegisteredAddress(BaseModel):
    line_1: Optional[str] = None
    line_2: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None


class AccountsInfo(BaseModel):
    next_filing_due: Optional[str] = None
    filing_overdue: Optional[bool] = None
    latest_financial_report: Optional[str] = None


class CompanyProfile(BaseModel):
    id: str
    name: str
    source: Literal["edgar", "companies_house"]
    status: Optional[str] = None
    entity_type: Optional[EntityType] = None
    jurisdiction: Optional[str] = None
    date_of_creation: Optional[str] = None
    date_of_cessation: Optional[str] = None
    registered_address: Optional[RegisteredAddress] = None
    tickers: list[str] = []
    exchanges: list[str] = []
    sic_codes: list[str] = []
    sic_description: Optional[str] = None
    fiscal_year_end: Optional[str] = None       # "Sep 26" | "Dec 31"
    filer_category: Optional[str] = None        # Edgar only
    ein: Optional[str] = None                   # Edgar only
    phone: Optional[str] = None                 # Edgar only
    accounts: Optional[AccountsInfo] = None     # CH only
    has_charges: Optional[bool] = None          # CH only
    has_insolvency_history: Optional[bool] = None  # CH only
