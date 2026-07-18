"""
Flat structured-output schema for the Financial Extraction / Review agents.

Deliberately NOT nested (no separate BalanceSheet/IncomeStatement/CashFlowStatement
sub-models) — a nested version of this schema produced reproducible, disconnected-
from-the-source placeholder output from Gemini's structured-output path. A flat
schema (matching the proven-working companies_house_service ExtractedFinancials
shape) does not have this problem.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class FlatFinancialStatements(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # ── Metadata ─────────────────────────────────────────────────────────────
    statement_type: Optional[str] = Field(None, description="Annual, Quarterly or Interim report.")
    fiscal_year: Optional[int] = Field(None, description="Fiscal year.")
    fiscal_period: Optional[str] = Field(None, description="FY, Q1, Q2, Q3, Q4, H1 or H2.")
    period_end: Optional[str] = Field(None, description="Reporting period end date.")
    filing_date: Optional[str] = Field(None, description="Date the report was filed.")
    reporting_entity: Optional[str] = Field(None, description="Legal reporting entity.")
    country: Optional[str] = Field(None, description="Country of the reporting entity.")
    currency: Optional[str] = Field(None, description="ISO 4217 currency code.")
    accounting_standard: Optional[str] = Field(None, description="IFRS, US GAAP, Ind AS, FRS 102, etc.")
    reported_scale: Optional[str] = Field(None, description="Scale used in the source document: units, thousands, millions, billions, lakh or crore.")
    normalized_units: Optional[str] = Field(None, description="Unit convention of the returned values (set to base_currency_units).")
    consolidated: Optional[bool] = Field(None, description="Whether the report is consolidated.")

    # ── Balance sheet ────────────────────────────────────────────────────────
    cash_and_equivalents: Optional[float] = Field(None, description="Cash and cash equivalents.")
    restricted_cash: Optional[float] = Field(None, description="Restricted cash.")
    short_term_investments: Optional[float] = Field(None, description="Short-term investments.")
    accounts_receivable: Optional[float] = Field(None, description="Trade receivables.")
    notes_receivable: Optional[float] = Field(None, description="Notes receivable.")
    inventory: Optional[float] = Field(None, description="Inventory.")
    assets_held_for_sale: Optional[float] = Field(None, description="Assets held for sale.")
    prepaid_expenses: Optional[float] = Field(None, description="Prepaid expenses.")
    other_current_assets: Optional[float] = Field(None, description="Other current assets.")
    total_current_assets: Optional[float] = Field(None, description="Total current assets.")
    property_plant_equipment: Optional[float] = Field(None, description="Property, plant and equipment.")
    right_of_use_assets: Optional[float] = Field(None, description="Right-of-use assets.")
    investment_property: Optional[float] = Field(None, description="Investment property.")
    goodwill: Optional[float] = Field(None, description="Goodwill.")
    intangible_assets: Optional[float] = Field(None, description="Intangible assets excluding goodwill.")
    long_term_investments: Optional[float] = Field(None, description="Long-term investments.")
    deferred_tax_assets: Optional[float] = Field(None, description="Deferred tax assets.")
    other_non_current_assets: Optional[float] = Field(None, description="Other non-current assets.")
    total_non_current_assets: Optional[float] = Field(None, description="Total non-current assets.")
    total_assets: Optional[float] = Field(None, description="Total assets.")
    accounts_payable: Optional[float] = Field(None, description="Trade payables.")
    short_term_debt: Optional[float] = Field(None, description="Short-term debt.")
    current_portion_long_term_debt: Optional[float] = Field(None, description="Current portion of long-term debt.")
    lease_liabilities_current: Optional[float] = Field(None, description="Current lease liabilities.")
    accrued_liabilities: Optional[float] = Field(None, description="Accrued liabilities.")
    income_tax_payable: Optional[float] = Field(None, description="Income tax payable.")
    other_current_liabilities: Optional[float] = Field(None, description="Other current liabilities.")
    total_current_liabilities: Optional[float] = Field(None, description="Total current liabilities.")
    long_term_debt: Optional[float] = Field(None, description="Long-term debt.")
    lease_liabilities_non_current: Optional[float] = Field(None, description="Non-current lease liabilities.")
    deferred_tax_liabilities: Optional[float] = Field(None, description="Deferred tax liabilities.")
    pension_liabilities: Optional[float] = Field(None, description="Pension obligations.")
    provisions: Optional[float] = Field(None, description="Provisions.")
    other_non_current_liabilities: Optional[float] = Field(None, description="Other non-current liabilities.")
    total_non_current_liabilities: Optional[float] = Field(None, description="Total non-current liabilities.")
    total_liabilities: Optional[float] = Field(None, description="Total liabilities.")
    share_capital: Optional[float] = Field(None, description="Share capital.")
    preferred_stock: Optional[float] = Field(None, description="Preferred stock.")
    common_stock: Optional[float] = Field(None, description="Common stock.")
    additional_paid_in_capital: Optional[float] = Field(None, description="Additional paid-in capital.")
    retained_earnings: Optional[float] = Field(None, description="Retained earnings.")
    accumulated_other_comprehensive_income: Optional[float] = Field(None, description="Accumulated OCI.")
    treasury_stock: Optional[float] = Field(None, description="Treasury stock.")
    reserves: Optional[float] = Field(None, description="Reserves.")
    other_equity: Optional[float] = Field(None, description="Other equity.")
    non_controlling_interest: Optional[float] = Field(None, description="Non-controlling interest.")
    total_shareholders_equity: Optional[float] = Field(None, description="Total shareholders equity.")

    # ── Income statement ─────────────────────────────────────────────────────
    revenue: Optional[float] = Field(None, description="Revenue or turnover.")
    cost_of_sales: Optional[float] = Field(None, description="Cost of sales.")
    gross_profit: Optional[float] = Field(None, description="Gross profit.")
    research_and_development: Optional[float] = Field(None, description="R&D expense.")
    selling_general_administrative: Optional[float] = Field(None, description="SG&A expense.")
    depreciation: Optional[float] = Field(None, description="Depreciation.")
    amortization: Optional[float] = Field(None, description="Amortization.")
    share_based_compensation: Optional[float] = Field(None, description="Share-based compensation.")
    other_operating_expenses: Optional[float] = Field(None, description="Other operating expenses.")
    operating_expenses: Optional[float] = Field(None, description="Total operating expenses.")
    operating_profit: Optional[float] = Field(None, description="Operating profit (EBIT).")
    ebitda: Optional[float] = Field(None, description="EBITDA.")
    financial_income: Optional[float] = Field(None, description="Financial income.")
    financial_expense: Optional[float] = Field(None, description="Financial expense.")
    interest_income: Optional[float] = Field(None, description="Interest income.")
    interest_expense: Optional[float] = Field(None, description="Interest expense.")
    non_operating_income: Optional[float] = Field(None, description="Other non-operating income.")
    pretax_income: Optional[float] = Field(None, description="Profit before tax.")
    income_tax_expense: Optional[float] = Field(None, description="Income tax expense.")
    net_income: Optional[float] = Field(None, description="Net income.")
    other_comprehensive_income: Optional[float] = Field(None, description="OCI.")
    comprehensive_income: Optional[float] = Field(None, description="Comprehensive income.")
    net_income_to_common: Optional[float] = Field(None, description="Net income to common shareholders.")
    weighted_average_shares_basic: Optional[float] = Field(None, description="Weighted average basic shares.")
    weighted_average_shares_diluted: Optional[float] = Field(None, description="Weighted average diluted shares.")
    basic_eps: Optional[float] = Field(None, description="Basic EPS.")
    diluted_eps: Optional[float] = Field(None, description="Diluted EPS.")

    # ── Cash flow statement ──────────────────────────────────────────────────
    operating_cash_flow: Optional[float] = Field(None, description="Net cash from operating activities.")
    capital_expenditure: Optional[float] = Field(None, description="Capital expenditure.")
    acquisitions: Optional[float] = Field(None, description="Cash paid for acquisitions.")
    asset_disposals: Optional[float] = Field(None, description="Proceeds from asset disposals.")
    investment_purchases: Optional[float] = Field(None, description="Purchases of investments.")
    investment_sales: Optional[float] = Field(None, description="Proceeds from sale of investments.")
    investing_cash_flow: Optional[float] = Field(None, description="Net cash from investing activities.")
    debt_issued: Optional[float] = Field(None, description="Proceeds from debt issuance.")
    debt_repaid: Optional[float] = Field(None, description="Repayment of debt.")
    equity_issued: Optional[float] = Field(None, description="Proceeds from issuing equity.")
    share_buybacks: Optional[float] = Field(None, description="Share repurchases.")
    dividends_paid: Optional[float] = Field(None, description="Dividends paid.")
    financing_cash_flow: Optional[float] = Field(None, description="Net cash from financing activities.")
    free_cash_flow: Optional[float] = Field(None, description="Free cash flow.")
    effect_of_exchange_rate: Optional[float] = Field(None, description="Effect of exchange rate changes on cash.")
    net_change_in_cash: Optional[float] = Field(None, description="Net change in cash.")
    beginning_cash: Optional[float] = Field(None, description="Cash at beginning of period.")
    ending_cash: Optional[float] = Field(None, description="Cash at end of period.")


# ── Field grouping ────────────────────────────────────────────────────────────
# The schema is flat for LLM reliability (a nested schema produces disconnected
# placeholder output from Gemini). These groups let the output layer regroup the
# flat fields back into logical statements. The assertion below guarantees the
# grouping never drifts out of sync with the model.

METADATA_FIELDS = (
    "statement_type", "fiscal_year", "fiscal_period", "period_end", "filing_date",
    "reporting_entity", "country", "currency", "accounting_standard",
    "reported_scale", "normalized_units", "consolidated",
)

BALANCE_SHEET_FIELDS = (
    "cash_and_equivalents", "restricted_cash", "short_term_investments",
    "accounts_receivable", "notes_receivable", "inventory", "assets_held_for_sale",
    "prepaid_expenses", "other_current_assets", "total_current_assets",
    "property_plant_equipment", "right_of_use_assets", "investment_property",
    "goodwill", "intangible_assets", "long_term_investments", "deferred_tax_assets",
    "other_non_current_assets", "total_non_current_assets", "total_assets",
    "accounts_payable", "short_term_debt", "current_portion_long_term_debt",
    "lease_liabilities_current", "accrued_liabilities", "income_tax_payable",
    "other_current_liabilities", "total_current_liabilities", "long_term_debt",
    "lease_liabilities_non_current", "deferred_tax_liabilities", "pension_liabilities",
    "provisions", "other_non_current_liabilities", "total_non_current_liabilities",
    "total_liabilities", "share_capital", "preferred_stock", "common_stock",
    "additional_paid_in_capital", "retained_earnings",
    "accumulated_other_comprehensive_income", "treasury_stock", "reserves",
    "other_equity", "non_controlling_interest", "total_shareholders_equity",
)

INCOME_STATEMENT_FIELDS = (
    "revenue", "cost_of_sales", "gross_profit", "research_and_development",
    "selling_general_administrative", "depreciation", "amortization",
    "share_based_compensation", "other_operating_expenses", "operating_expenses",
    "operating_profit", "ebitda",
    "financial_income", "financial_expense", "interest_income", "interest_expense",
    "non_operating_income", "pretax_income", "income_tax_expense", "net_income",
    "other_comprehensive_income", "comprehensive_income", "net_income_to_common",
    "weighted_average_shares_basic", "weighted_average_shares_diluted",
    "basic_eps", "diluted_eps",
)

CASH_FLOW_FIELDS = (
    "operating_cash_flow", "capital_expenditure", "acquisitions", "asset_disposals",
    "investment_purchases", "investment_sales", "investing_cash_flow", "debt_issued",
    "debt_repaid", "equity_issued", "share_buybacks", "dividends_paid",
    "financing_cash_flow", "free_cash_flow", "effect_of_exchange_rate",
    "net_change_in_cash", "beginning_cash", "ending_cash",
)

_ALL_GROUPED = METADATA_FIELDS + BALANCE_SHEET_FIELDS + INCOME_STATEMENT_FIELDS + CASH_FLOW_FIELDS
assert len(_ALL_GROUPED) == len(set(_ALL_GROUPED)), "duplicate field in schema grouping"
assert set(_ALL_GROUPED) == set(FlatFinancialStatements.model_fields), (
    "schema grouping drift: "
    + str(set(FlatFinancialStatements.model_fields).symmetric_difference(_ALL_GROUPED))
)
