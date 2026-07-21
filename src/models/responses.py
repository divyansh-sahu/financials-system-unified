"""
Output (response) models — the unified shape returned to API clients.

Every route normalises the per-source input model (schemas/input/) into one
of these before returning it. Same shape regardless of whether the data came
from Edgar or Companies House.
"""

from typing import Literal, Optional
from pydantic import BaseModel

EntityType = Literal["public", "private", "partnership", "other"]


class SearchResult(BaseModel):
    id: str
    name: str
    source: Literal["edgar", "companies_house", "france"]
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
    source: Literal["edgar", "companies_house", "france"]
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
