"""Translate the SEC (XBRL) flat extraction into the shared canonical schema.

SEC extraction is deterministic (XBRL tags). This module only *renames* SEC's fields
to the shared `FlatFinancialStatements` names and keeps values in base currency units
(raw XBRL dollars — no division). No calculation, no LLM.

A few SEC-specific line items have no home in the shared schema and are intentionally
dropped so both sources produce one identical shape (see _DROPPED). The core figures
— revenue, profit, every asset/liability/equity total, cash flows — all map cleanly.
"""

from __future__ import annotations

from financials_core.schema import FlatFinancialStatements

# SEC extractor field name → canonical (shared) field name.
_SEC_TO_CANONICAL: dict[str, str] = {
    # ── Income statement ──
    "revenue": "revenue",
    "cost_of_revenue": "cost_of_sales",
    "gross_profit": "gross_profit",
    "research_and_development": "research_and_development",
    "selling_general_administrative": "selling_general_administrative",
    "operating_expenses": "operating_expenses",
    "operating_income": "operating_profit",
    "nonoperating_income": "non_operating_income",
    "interest_expense": "interest_expense",
    "interest_income": "interest_income",
    "income_before_tax": "pretax_income",
    "income_tax": "income_tax_expense",
    "net_income": "net_income",
    "eps_basic": "basic_eps",
    "eps_diluted": "diluted_eps",
    "shares_outstanding": "weighted_average_shares_basic",
    "shares_diluted": "weighted_average_shares_diluted",
    "depreciation_amortization": "depreciation",   # combined D&A → depreciation slot
    "stock_based_compensation": "share_based_compensation",
    "comprehensive_income": "comprehensive_income",
    "other_comprehensive_income": "other_comprehensive_income",
    "net_income_to_common": "net_income_to_common",
    # ── Balance sheet: assets ──
    "cash_and_equivalents": "cash_and_equivalents",
    "short_term_investments": "short_term_investments",
    "accounts_receivable": "accounts_receivable",
    "inventory": "inventory",
    "prepaid_expenses": "prepaid_expenses",
    "restricted_cash": "restricted_cash",
    "other_current_assets": "other_current_assets",
    "current_assets": "total_current_assets",
    "property_plant_equipment_net": "property_plant_equipment",
    "operating_lease_rou_asset": "right_of_use_assets",
    "goodwill": "goodwill",
    "intangible_assets": "intangible_assets",
    "marketable_securities_noncurrent": "long_term_investments",
    "deferred_tax_assets": "deferred_tax_assets",
    "other_noncurrent_assets": "other_non_current_assets",
    "noncurrent_assets": "total_non_current_assets",
    "total_assets": "total_assets",
    # ── Balance sheet: liabilities ──
    "accounts_payable": "accounts_payable",
    "accrued_liabilities": "accrued_liabilities",
    "accrued_income_taxes": "income_tax_payable",
    "long_term_debt_current": "current_portion_long_term_debt",
    "operating_lease_liability_current": "lease_liabilities_current",
    "other_current_liabilities": "other_current_liabilities",
    "current_liabilities": "total_current_liabilities",
    "short_term_borrowings": "short_term_debt",
    "long_term_debt": "long_term_debt",
    "operating_lease_liability_noncurrent": "lease_liabilities_non_current",
    "deferred_tax_liabilities": "deferred_tax_liabilities",
    "other_noncurrent_liabilities": "other_non_current_liabilities",
    "noncurrent_liabilities": "total_non_current_liabilities",
    "total_liabilities": "total_liabilities",
    # ── Balance sheet: equity ──
    "retained_earnings": "retained_earnings",
    "common_stock": "common_stock",
    "preferred_stock": "preferred_stock",
    "additional_paid_in_capital": "additional_paid_in_capital",
    "treasury_stock": "treasury_stock",
    "accumulated_other_comprehensive_income": "accumulated_other_comprehensive_income",
    "non_controlling_interest": "non_controlling_interest",
    "total_equity": "total_shareholders_equity",
    # ── Cash flow ──
    "operating_cash_flow": "operating_cash_flow",
    "investing_cash_flow": "investing_cash_flow",
    "capex": "capital_expenditure",
    "acquisitions": "acquisitions",
    "purchases_of_investments": "investment_purchases",
    "proceeds_from_investments": "investment_sales",
    "financing_cash_flow": "financing_cash_flow",
    "stock_repurchases": "share_buybacks",
    "dividends_paid": "dividends_paid",
    "debt_proceeds": "debt_issued",
    "debt_repayments": "debt_repaid",
    "stock_issuance_proceeds": "equity_issued",
    "net_change_in_cash": "net_change_in_cash",
    "effect_of_exchange_rate": "effect_of_exchange_rate",
    "ending_cash": "ending_cash",
}

# SEC fields with no home in the shared schema — dropped to keep one identical shape.
_DROPPED = {
    "selling_and_marketing", "general_and_administrative", "advertising_expense",
    "dividends_per_share", "amortization_of_intangibles", "deferred_revenue_current",
    "commercial_paper", "finance_lease_liability", "total_debt",
    "total_liabilities_and_equity", "net_income_cf", "depreciation_amortization_cf",
    "stock_based_comp_cf", "deferred_income_tax_cf", "changes_in_working_capital",
    "tax_withholding_on_equity_awards",
}


def to_canonical(d: dict, *, company_name: str, fiscal_year, period_end: str,
                 filed_date: str, currency: str, standard: str) -> FlatFinancialStatements:
    """SEC extracted dict (raw dollars) + metadata → canonical FlatFinancialStatements."""
    values: dict = {}
    for sec_field, value in d.items():
        if value is None or sec_field in _DROPPED or sec_field == "form":
            continue
        canonical = _SEC_TO_CANONICAL.get(sec_field)
        if canonical is not None:
            # capex is filed as a negative outflow by some filers; canonical keeps it positive.
            values[canonical] = abs(value) if canonical == "capital_expenditure" else value

    # Depreciation & amortisation: prefer the cash-flow reconciliation figure (more
    # complete — includes all D&A categories) over the income-statement line, matching
    # the legacy builder. This keeps EBITDA (operating_profit + depreciation) correct.
    da_cf = d.get("depreciation_amortization_cf")
    if da_cf is not None:
        values["depreciation"] = da_cf

    return FlatFinancialStatements(
        reporting_entity=company_name,
        fiscal_year=fiscal_year,
        fiscal_period="FY",
        period_end=period_end,
        filing_date=filed_date,
        country="US",
        currency=currency,
        accounting_standard=standard,
        statement_type="Annual",
        consolidated=True,
        reported_scale="units",                 # XBRL is already in base units
        normalized_units="base_currency_units",
        **values,
    )
