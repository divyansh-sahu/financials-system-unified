"""Pydantic models for the Companies House data layer."""

from pydantic import BaseModel
from typing import Optional
from .financials import IncomeStatement, BalanceSheet, CashFlow


# ── Address ───────────────────────────────────────────────────────────────────

class Address(BaseModel):
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    locality: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    care_of: Optional[str] = None
    po_box: Optional[str] = None


# ── Company profile ───────────────────────────────────────────────────────────

class AccountsInfo(BaseModel):
    next_due: Optional[str] = None
    last_accounts: Optional[dict] = None
    accounting_reference_date: Optional[dict] = None
    overdue: Optional[bool] = None


class CompanyProfile(BaseModel):
    company_number: str
    company_name: str
    company_status: Optional[str] = None        # "active", "dissolved", etc.
    company_status_detail: Optional[str] = None
    company_type: Optional[str] = None          # "ltd", "plc", "llp", etc.
    date_of_creation: Optional[str] = None
    date_of_cessation: Optional[str] = None
    jurisdiction: Optional[str] = None
    registered_office_address: Optional[Address] = None
    sic_codes: list[str] = []
    accounts: Optional[AccountsInfo] = None
    has_charges: bool = False
    has_insolvency_history: bool = False
    registered_office_is_in_dispute: bool = False
    undeliverable_registered_office_address: bool = False


# ── Filing history ────────────────────────────────────────────────────────────

class ChFilingInfo(BaseModel):
    transaction_id: str
    type: str                           # "AA", "CS01", "TM01", etc.
    category: Optional[str] = None     # "accounts", "officers", etc.
    description: Optional[str] = None
    date: str                           # date filed
    action_date: Optional[str] = None  # date accounts made up to
    document_id: Optional[str] = None  # extracted from links
    links: dict = {}


# ── Officers ──────────────────────────────────────────────────────────────────

class DateOfBirth(BaseModel):
    month: Optional[int] = None
    year: Optional[int] = None


class OfficerInfo(BaseModel):
    name: str
    officer_role: str                   # "director", "secretary", "nominee-director"
    appointed_on: Optional[str] = None
    resigned_on: Optional[str] = None
    nationality: Optional[str] = None
    occupation: Optional[str] = None
    country_of_residence: Optional[str] = None
    date_of_birth: Optional[DateOfBirth] = None
    address: Optional[Address] = None


# ── Persons with Significant Control ─────────────────────────────────────────

class PSCInfo(BaseModel):
    name: Optional[str] = None
    kind: Optional[str] = None          # "individual-person-with-significant-control", etc.
    natures_of_control: list[str] = []
    notified_on: Optional[str] = None
    ceased_on: Optional[str] = None
    nationality: Optional[str] = None
    country_of_residence: Optional[str] = None
    date_of_birth: Optional[DateOfBirth] = None
    address: Optional[Address] = None


# ── Financials ────────────────────────────────────────────────────────────────

class ChFilingFinancials(BaseModel):
    """Structured financials for one Companies House annual accounts filing."""
    company_number: str
    company_name: str
    transaction_id: str
    period_end: str                     # accounts made up to date
    filed_date: str
    filing_type: str                    # "AA", "AA01"
    accounts_type: Optional[str] = None  # "full", "small", "micro", "group"
    filing_standard: str = "UK-GAAP"   # "UK-GAAP", "FRS-102", "FRS-101", "IFRS"
    reporting_currency: str = "GBP"
    income_statement: Optional[IncomeStatement] = None
    balance_sheet: Optional[BalanceSheet] = None
    cash_flow: Optional[CashFlow] = None


# ── Company full view ─────────────────────────────────────────────────────────

class ChCompany(BaseModel):
    """Full company data: profile + all filings."""
    profile: CompanyProfile
    filings: list[ChFilingInfo] = []
    officers: list[OfficerInfo] = []
    pscs: list[PSCInfo] = []
    financials: list[ChFilingFinancials] = []
