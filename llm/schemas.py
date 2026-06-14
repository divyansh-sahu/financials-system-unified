"""Pydantic schemas for LLM structured output."""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class ReportingScale(str, Enum):
    UNITS     = "units"      # values as-is
    THOUSANDS = "thousands"  # multiply by 1,000
    MILLIONS  = "millions"   # multiply by 1,000,000


class ExtractionConfidence(str, Enum):
    SUFFICIENT    = "sufficient"     # extracted pages contain all three statements
    NEEDS_FULL    = "needs_full"     # key sections missing, need full PDF


class ExtractedFinancials(BaseModel):
    """Structured output schema — what Gemini returns after reading financial pages."""

    # Self-assessment (two-pass flow)
    confidence: ExtractionConfidence = Field(
        ...,
        description=(
            "sufficient if you found income statement + balance sheet + cash flow. "
            "needs_full if any primary statement is missing or truncated."
        ),
    )
    confidence_reason: Optional[str] = Field(
        None, description="One sentence explaining why data may be incomplete."
    )

    # Document metadata
    period_end:         Optional[str] = Field(None, description="Period end date YYYY-MM-DD")
    reporting_currency: Optional[str] = Field(None, description="ISO 4217 code e.g. GBP")
    filing_standard:    Optional[str] = Field(None, description="FRS-102 / FRS-101 / IFRS / UK-GAAP")
    scale: ReportingScale = Field(
        ReportingScale.MILLIONS,
        description="Always set to 'millions' — all returned values must be in £M.",
    )

    # ── Income Statement ──────────────────────────────────────────────────────
    revenue:                       Optional[float] = Field(None, description="Turnover / total revenue")
    cost_of_revenue:               Optional[float] = Field(None, description="Cost of sales")
    gross_profit:                  Optional[float] = None
    research_and_development:      Optional[float] = None
    selling_general_administrative: Optional[float] = None
    operating_expenses:            Optional[float] = None
    operating_income:              Optional[float] = Field(None, description="Operating profit / EBIT")
    interest_expense:              Optional[float] = Field(None, description="Finance costs — return as positive")
    interest_income:               Optional[float] = Field(None, description="Finance income")
    income_before_tax:             Optional[float] = Field(None, description="Profit before tax")
    income_tax:                    Optional[float] = Field(None, description="Tax charge — return as positive")
    net_income:                    Optional[float] = Field(None, description="Profit for the year")
    depreciation_amortization:     Optional[float] = Field(None, description="D&A — return as positive")

    # ── Balance Sheet — Assets ────────────────────────────────────────────────
    cash_and_equivalents:          Optional[float] = None
    short_term_investments:        Optional[float] = None
    accounts_receivable:           Optional[float] = Field(None, description="Trade debtors / trade receivables")
    inventory:                     Optional[float] = Field(None, description="Stock / inventories")
    other_current_assets:          Optional[float] = None
    current_assets:                Optional[float] = None
    property_plant_equipment_net:  Optional[float] = Field(None, description="Tangible fixed assets net")
    goodwill:                      Optional[float] = None
    intangible_assets:             Optional[float] = None
    deferred_tax_assets:           Optional[float] = None
    other_noncurrent_assets:       Optional[float] = None
    noncurrent_assets:             Optional[float] = Field(None, description="Total fixed assets")
    total_assets:                  Optional[float] = None

    # ── Balance Sheet — Liabilities ───────────────────────────────────────────
    accounts_payable:              Optional[float] = Field(None, description="Trade creditors / trade payables")
    accrued_liabilities:           Optional[float] = None
    long_term_debt_current:        Optional[float] = Field(None, description="Current portion of borrowings")
    other_current_liabilities:     Optional[float] = None
    current_liabilities:           Optional[float] = None
    long_term_debt:                Optional[float] = Field(None, description="Long-term borrowings")
    deferred_tax_liabilities:      Optional[float] = None
    other_noncurrent_liabilities:  Optional[float] = None
    noncurrent_liabilities:        Optional[float] = None
    total_liabilities:             Optional[float] = None
    total_debt:                    Optional[float] = None

    # ── Balance Sheet — Equity ────────────────────────────────────────────────
    retained_earnings:             Optional[float] = Field(None, description="P&L reserve / retained earnings")
    total_equity:                  Optional[float] = Field(None, description="Shareholders' funds / total equity")
    total_liabilities_and_equity:  Optional[float] = None

    # ── Cash Flow ─────────────────────────────────────────────────────────────
    operating_cash_flow:           Optional[float] = Field(None, description="Net cash from operating activities")
    capex:                         Optional[float] = Field(None, description="Capital expenditure — return as positive")
    investing_cash_flow:           Optional[float] = Field(None, description="Net cash from investing activities")
    dividends_paid:                Optional[float] = Field(None, description="Dividends paid — return as positive")
    debt_proceeds:                 Optional[float] = None
    debt_repayments:               Optional[float] = Field(None, description="Loan repayments — return as positive")
    financing_cash_flow:           Optional[float] = Field(None, description="Net cash from financing activities")
    net_change_in_cash:            Optional[float] = None

    def to_flat_dict(self) -> dict:
        """Return flat dict ready for builder.py — values are already in £M."""
        skip = {"confidence", "confidence_reason", "period_end", "reporting_currency",
                "filing_standard", "scale"}
        return {
            field: value
            for field, value in self.model_dump(exclude_none=True).items()
            if field not in skip
        }
