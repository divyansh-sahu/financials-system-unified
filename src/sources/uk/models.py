"""
Companies House input models — the shape ChService produces, before
normalisation into the unified API response (models/responses.py).
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from models.financials import IncomeStatement, BalanceSheet, CashFlow


class Address(BaseModel):
    """CH-style address — used for officers and PSCs."""
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    locality: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    care_of: Optional[str] = None
    po_box: Optional[str] = None


class RegisteredAddress(BaseModel):
    """Unified address — same schema as Edgar."""
    line_1: Optional[str] = None
    line_2: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None


class AccountsInfo(BaseModel):
    next_due: Optional[str] = None
    last_accounts: Optional[dict] = None
    accounting_reference_date: Optional[dict] = None
    overdue: Optional[bool] = None


class CompanyProfile(BaseModel):
    """Unified company profile — same schema as Edgar."""
    id: str                                    # company_number
    source: str = "companies_house"
    name: str

    status: Optional[str] = None              # company_status
    entity_type: Optional[str] = None         # company_type (ltd, plc, etc.)
    date_of_creation: Optional[str] = None
    date_of_cessation: Optional[str] = None
    jurisdiction: Optional[str] = None

    tickers: list[str] = []
    exchanges: list[str] = []

    sic_codes: list[str] = []
    sic_description: Optional[str] = None

    fiscal_year_end: Optional[str] = None
    filer_category: Optional[str] = None

    ein: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None

    registered_address: Optional[RegisteredAddress] = None

    # UK-specific
    accounts: Optional[AccountsInfo] = None
    has_charges: Optional[bool] = None
    has_insolvency_history: Optional[bool] = None


class ChFilingInfo(BaseModel):
    transaction_id: str
    form: str
    period_end: Optional[str] = None
    filed_date: str
    has_ixbrl: bool = False
    download_url: Optional[str] = None
    view_url: Optional[str] = None
    document_id: Optional[str] = Field(default=None, exclude=True)


class DateOfBirth(BaseModel):
    month: Optional[int] = None
    year: Optional[int] = None


class OfficerInfo(BaseModel):
    name: str
    officer_role: str
    appointed_on: Optional[str] = None
    resigned_on: Optional[str] = None
    nationality: Optional[str] = None
    occupation: Optional[str] = None
    country_of_residence: Optional[str] = None
    date_of_birth: Optional[DateOfBirth] = None
    address: Optional[Address] = None


class PSCInfo(BaseModel):
    name: Optional[str] = None
    kind: Optional[str] = None
    natures_of_control: list[str] = []
    notified_on: Optional[str] = None
    ceased_on: Optional[str] = None
    nationality: Optional[str] = None
    country_of_residence: Optional[str] = None
    date_of_birth: Optional[DateOfBirth] = None
    address: Optional[Address] = None


class OfficerSearchHit(BaseModel):
    """One result from the person (officer) name search."""
    officer_id: str
    name: str
    date_of_birth: Optional[DateOfBirth] = None
    address_snippet: Optional[str] = None
    appointment_count: Optional[int] = None


class OfficerAppointment(BaseModel):
    """One company an officer is/was appointed to."""
    company_number: Optional[str] = None
    company_name: Optional[str] = None
    company_status: Optional[str] = None
    officer_role: Optional[str] = None
    appointed_on: Optional[str] = None
    resigned_on: Optional[str] = None
    occupation: Optional[str] = None
    nationality: Optional[str] = None
    address: Optional[Address] = None


class OfficerAppointmentsResult(BaseModel):
    """All appointments for a single officer_id."""
    officer_id: str
    name: Optional[str] = None
    date_of_birth: Optional[DateOfBirth] = None
    total_results: Optional[int] = None
    appointments: list[OfficerAppointment] = []


class ChFilingFinancials(BaseModel):
    company_number: str
    company_name: str
    transaction_id: str
    period_end: str
    filed_date: str
    form: str
    filing_standard: Optional[str] = None
    reporting_currency: Optional[str] = None
    parse_note: Optional[str] = None
    download_url: Optional[str] = None
    view_url: Optional[str] = None
    income_statement: Optional[IncomeStatement] = None
    balance_sheet: Optional[BalanceSheet] = None
    cash_flow: Optional[CashFlow] = None


class ChCompany(BaseModel):
    profile: CompanyProfile
    filings: list[ChFilingInfo] = []
    officers: list[OfficerInfo] = []
    pscs: list[PSCInfo] = []
    financials: list[ChFilingFinancials] = []
