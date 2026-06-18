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
    revenue:                        Optional[float] = Field(None, description="Turnover / total revenue")
    cost_of_revenue:                Optional[float] = Field(None, description="Cost of sales — return as positive")
    gross_profit:                   Optional[float] = None
    research_and_development:       Optional[float] = Field(None, description="R&D expense — return as positive")
    selling_general_administrative: Optional[float] = Field(None, description="Admin expenses / distribution costs — return as positive")
    selling_and_marketing:          Optional[float] = Field(None, description="Selling / marketing expense — return as positive")
    general_and_administrative:     Optional[float] = Field(None, description="General & administrative expense — return as positive")
    advertising_expense:            Optional[float] = Field(None, description="Advertising expense — return as positive")
    operating_expenses:             Optional[float] = Field(None, description="Total operating expenses — return as positive")
    operating_income:               Optional[float] = Field(None, description="Operating profit / EBIT (can be negative)")
    nonoperating_income:            Optional[float] = Field(None, description="Other income / investment income (can be negative)")
    interest_expense:               Optional[float] = Field(None, description="Finance costs / interest payable — return as positive")
    interest_income:                Optional[float] = Field(None, description="Finance income / interest receivable")
    income_before_tax:              Optional[float] = Field(None, description="Profit before taxation (can be negative)")
    income_tax:                     Optional[float] = Field(None, description="Tax charge — return as positive")
    net_income:                     Optional[float] = Field(None, description="Profit for the year / profit after tax (can be negative)")

    # Per share & share count
    eps_basic:                      Optional[float] = Field(None, description="Basic earnings per share")
    eps_diluted:                    Optional[float] = Field(None, description="Diluted earnings per share")
    dividends_per_share:            Optional[float] = Field(None, description="Dividend per share — return as positive")
    shares_outstanding:             Optional[float] = Field(None, description="Weighted average shares basic (in millions)")
    shares_diluted:                 Optional[float] = Field(None, description="Weighted average shares diluted (in millions)")

    # Non-cash / supplemental
    depreciation_amortization:      Optional[float] = Field(None, description="D&A — return as positive")
    amortization_of_intangibles:    Optional[float] = Field(None, description="Amortisation of intangibles — return as positive")
    stock_based_compensation:       Optional[float] = Field(None, description="Share-based payments / employee share schemes — return as positive")
    ebitda:                         Optional[float] = Field(None, description="EBITDA if explicitly stated in the filing (can be negative)")

    # ── Balance Sheet — Assets ────────────────────────────────────────────────
    cash_and_equivalents:           Optional[float] = None
    short_term_investments:         Optional[float] = Field(None, description="Current investments / short-term deposits")
    accounts_receivable:            Optional[float] = Field(None, description="Trade debtors / trade receivables")
    inventory:                      Optional[float] = Field(None, description="Stock / inventories")
    other_current_assets:           Optional[float] = Field(None, description="Other debtors / prepayments")
    current_assets:                 Optional[float] = None
    property_plant_equipment_net:   Optional[float] = Field(None, description="Tangible fixed assets net")
    operating_lease_rou_asset:      Optional[float] = Field(None, description="Right-of-use assets / leased assets")
    goodwill:                       Optional[float] = None
    intangible_assets:              Optional[float] = Field(None, description="Intangible fixed assets")
    marketable_securities_noncurrent: Optional[float] = Field(None, description="Fixed asset investments / long-term investments")
    deferred_tax_assets:            Optional[float] = None
    other_noncurrent_assets:        Optional[float] = None
    noncurrent_assets:              Optional[float] = Field(None, description="Total fixed assets / total non-current assets")
    total_assets:                   Optional[float] = None

    # ── Balance Sheet — Liabilities ───────────────────────────────────────────
    accounts_payable:               Optional[float] = Field(None, description="Trade creditors / trade payables — return as positive")
    accrued_liabilities:            Optional[float] = Field(None, description="Accruals / accrued expenses — return as positive")
    accrued_income_taxes:           Optional[float] = Field(None, description="Corporation tax payable — return as positive")
    deferred_revenue_current:       Optional[float] = Field(None, description="Deferred income current — return as positive")
    commercial_paper:               Optional[float] = Field(None, description="Commercial paper — return as positive")
    short_term_borrowings:          Optional[float] = Field(None, description="Bank overdrafts / short-term borrowings — return as positive")
    long_term_debt_current:         Optional[float] = Field(None, description="Loans due within one year — return as positive")
    operating_lease_liability_current: Optional[float] = Field(None, description="Lease liabilities due within one year — return as positive")
    other_current_liabilities:      Optional[float] = Field(None, description="Other creditors current — return as positive")
    current_liabilities:            Optional[float] = Field(None, description="Creditors due within one year — return as positive")
    long_term_debt:                 Optional[float] = Field(None, description="Long-term borrowings / loans due after one year — return as positive")
    operating_lease_liability_noncurrent: Optional[float] = Field(None, description="Lease liabilities due after one year — return as positive")
    finance_lease_liability:        Optional[float] = Field(None, description="Finance lease obligations — return as positive")
    deferred_tax_liabilities:       Optional[float] = None
    other_noncurrent_liabilities:   Optional[float] = Field(None, description="Other long-term liabilities / provisions — return as positive")
    noncurrent_liabilities:         Optional[float] = Field(None, description="Creditors due after one year — return as positive")
    total_liabilities:              Optional[float] = Field(None, description="Total liabilities — return as positive")
    total_debt:                     Optional[float] = Field(None, description="Total borrowings — return as positive")

    # ── Balance Sheet — Equity ────────────────────────────────────────────────
    retained_earnings:              Optional[float] = Field(None, description="P&L reserve / retained earnings (can be negative)")
    total_equity:                   Optional[float] = Field(None, description="Shareholders' funds / net assets (can be negative)")
    total_liabilities_and_equity:   Optional[float] = None

    # ── Cash Flow ─────────────────────────────────────────────────────────────
    operating_cash_flow:            Optional[float] = Field(None, description="Net cash from operating activities (can be negative)")
    net_income_cf:                  Optional[float] = Field(None, description="Profit/loss as starting line of cash flow (can be negative)")
    depreciation_amortization_cf:   Optional[float] = Field(None, description="D&A add-back in cash flow adjustments — return as positive")
    stock_based_comp_cf:            Optional[float] = Field(None, description="Share-based payment adjustment in cash flow — return as positive")
    deferred_income_tax_cf:         Optional[float] = Field(None, description="Deferred tax adjustment in cash flow (can be negative)")
    changes_in_working_capital:     Optional[float] = Field(None, description="Net change in working capital (can be negative)")
    investing_cash_flow:            Optional[float] = Field(None, description="Net cash from investing activities (can be negative)")
    capex:                          Optional[float] = Field(None, description="Capital expenditure / purchase of tangible assets — return as positive")
    acquisitions:                   Optional[float] = Field(None, description="Acquisition of subsidiaries — return as positive")
    purchases_of_investments:       Optional[float] = Field(None, description="Purchase of investments — return as positive")
    proceeds_from_investments:      Optional[float] = Field(None, description="Sale / disposal of investments — return as positive")
    financing_cash_flow:            Optional[float] = Field(None, description="Net cash from financing activities (can be negative)")
    stock_repurchases:              Optional[float] = Field(None, description="Purchase of own shares — return as positive")
    dividends_paid:                 Optional[float] = Field(None, description="Dividends paid — return as positive")
    debt_proceeds:                  Optional[float] = Field(None, description="New loans raised / proceeds from borrowings — return as positive")
    debt_repayments:                Optional[float] = Field(None, description="Repayment of loans — return as positive")
    stock_issuance_proceeds:        Optional[float] = Field(None, description="Proceeds from share issuance — return as positive")
    tax_withholding_on_equity_awards: Optional[float] = Field(None, description="Tax paid on equity awards (can be negative)")
    free_cash_flow:                 Optional[float] = Field(None, description="Free cash flow if explicitly stated in filing (can be negative)")
    net_change_in_cash:             Optional[float] = Field(None, description="Net increase/decrease in cash (can be negative)")

    def to_flat_dict(self) -> dict:
        """Return flat dict ready for builder.py — values are already in £M."""
        skip = {"confidence", "confidence_reason", "period_end", "reporting_currency",
                "filing_standard", "scale"}
        return {
            field: value
            for field, value in self.model_dump(exclude_none=True).items()
            if field not in skip
        }
