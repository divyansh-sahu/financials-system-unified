"""
Edgar (SEC) input models — the shape EdgarService produces, before
normalisation into the unified API response (models/responses.py).
"""

from pydantic import BaseModel
from typing import Optional
from models.financials import IncomeStatement, BalanceSheet, CashFlow


class RegisteredAddress(BaseModel):
    line_1: Optional[str] = None
    line_2: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None


class CompanyProfile(BaseModel):
    """Edgar-shaped company profile — normalised into models.responses.CompanyProfile."""
    id: str                                    # CIK
    source: str                                # "edgar"
    name: str

    # Status & type
    status: Optional[str] = None              # "active", "operating", "dissolved"
    entity_type: Optional[str] = None
    date_of_creation: Optional[str] = None
    date_of_cessation: Optional[str] = None
    jurisdiction: Optional[str] = None        # state of incorporation

    # Market
    tickers: list[str] = []
    exchanges: list[str] = []

    # Industry
    sic_codes: list[str] = []
    sic_description: Optional[str] = None

    # Financials meta
    fiscal_year_end: Optional[str] = None
    filer_category: Optional[str] = None      # SEC filer category

    # Identifiers
    ein: Optional[str] = None

    # Contact
    phone: Optional[str] = None
    website: Optional[str] = None

    # Address
    registered_address: Optional[RegisteredAddress] = None

    # Unused on the Edgar side — present so the shape lines up with CH's
    accounts: Optional[dict] = None
    has_charges: Optional[bool] = None
    has_insolvency_history: Optional[bool] = None


class CompanyFinancials(BaseModel):
    cik: str
    ticker: str
    name: str
    sic: Optional[str] = None
    sic_description: Optional[str] = None
    income_statements: list[IncomeStatement] = []
    balance_sheets: list[BalanceSheet] = []
    cash_flows: list[CashFlow] = []


class FilingInfo(BaseModel):
    """One entry in a company's filing history."""
    accession_id: str              # e.g. 0000320193-25-000079
    form: str                      # 10-K, 10-K/A
    fiscal_year: Optional[int] = None
    period_end: str                # reporting period end date
    filed_date: str                # date filed with SEC
    primary_document: Optional[str] = None   # e.g. aapl-20250927.htm
    has_xbrl: bool = False         # whether structured financial data is available


class FilingFinancials(BaseModel):
    """Structured financials for one specific filing (one accession ID)."""
    cik: str
    name: str
    accession_id: str
    fiscal_year: Optional[int]
    period_end: str
    filed_date: str
    form: str
    filing_standard: str = "GAAP"      # "GAAP" or "IFRS"
    reporting_currency: str = "USD"    # ISO 4217 currency code
    income_statement: Optional[IncomeStatement] = None
    balance_sheet: Optional[BalanceSheet] = None
    cash_flow: Optional[CashFlow] = None
