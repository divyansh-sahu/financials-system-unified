"""
Assemble Pydantic financial models from a flat {field: value} dict.

Each function takes:
  fy    — fiscal year int
  end   — period_end date string
  form  — filing form type string
  d     — flat {field: value} dict from the extractor

Returns the model or None if no fields were found.
"""

from typing import Optional
from models.financials import IncomeStatement, BalanceSheet, CashFlow
from config import EDGAR


def _m(v):
    """Raw EDGAR dollars → millions. None-safe."""
    return round(v / 1_000_000, 4) if v is not None else None

_INCOME_FIELDS   = EDGAR["income_fields"]
_BALANCE_FIELDS  = EDGAR["balance_fields"]
_CASHFLOW_FIELDS = EDGAR["cashflow_fields"]


def build_income_statement(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[IncomeStatement]:
    if not any(f in d for f in _INCOME_FIELDS):
        return None

    rev  = _m(d.get("revenue"))
    cogs = _m(d.get("cost_of_revenue"))
    gp   = _m(d.get("gross_profit")) or (
        (rev - cogs) if rev is not None and cogs is not None else None
    )
    ebit  = _m(d.get("operating_income"))
    # prefer cash-flow D&A (more complete — includes amortisation of turnaround costs etc.)
    da    = _m(d.get("depreciation_amortization_cf")) or _m(d.get("depreciation_amortization"))
    ni    = _m(d.get("net_income"))
    ie    = _m(d.get("interest_expense"))
    ii    = _m(d.get("interest_income"))
    tax   = _m(d.get("income_tax"))

    return IncomeStatement(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        revenue=rev,
        cost_of_revenue=cogs,
        gross_profit=gp,
        research_and_development=_m(d.get("research_and_development")),
        selling_general_administrative=_m(d.get("selling_general_administrative")),
        selling_and_marketing=_m(d.get("selling_and_marketing")),
        general_and_administrative=_m(d.get("general_and_administrative")),
        advertising_expense=_m(d.get("advertising_expense")),
        operating_expenses=_m(d.get("operating_expenses")),
        operating_income=ebit,
        nonoperating_income=_m(d.get("nonoperating_income")),
        interest_expense=_m(d.get("interest_expense")),
        interest_income=_m(d.get("interest_income")),
        income_before_tax=_m(d.get("income_before_tax")),
        income_tax=_m(d.get("income_tax")),
        net_income=ni,
        eps_basic=d.get("eps_basic"),
        eps_diluted=d.get("eps_diluted"),
        dividends_per_share=d.get("dividends_per_share"),
        shares_outstanding=_m(d.get("shares_outstanding")),
        shares_diluted=_m(d.get("shares_diluted")),
        depreciation_amortization=da,
        amortization_of_intangibles=_m(d.get("amortization_of_intangibles")),
        stock_based_compensation=_m(d.get("stock_based_compensation")),
        ebitda=(
            ni
            + (ie or 0)
            - (ii or 0)
            + (tax or 0)
            + (da or 0)
        ) if ni is not None and da is not None else (
            (ebit + da) if ebit is not None and da is not None else None
        ),
        gross_margin=(gp / rev)   if gp   is not None and rev           else None,
        operating_margin=(ebit / rev) if ebit is not None and rev       else None,
        net_margin=(ni / rev)     if ni   is not None and rev           else None,
    )


def build_balance_sheet(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[BalanceSheet]:
    if not any(f in d for f in _BALANCE_FIELDS):
        return None

    stb     = _m(d.get("short_term_borrowings"))
    ltd_cur = _m(d.get("long_term_debt_current"))
    ltd_non = _m(d.get("long_term_debt"))
    total_debt = _m(d.get("total_debt")) or (
        (stb or 0) + (ltd_cur or 0) + (ltd_non or 0)
        if any(x is not None for x in (stb, ltd_cur, ltd_non)) else None
    )

    return BalanceSheet(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        cash_and_equivalents=_m(d.get("cash_and_equivalents")),
        short_term_investments=_m(d.get("short_term_investments")),
        accounts_receivable=_m(d.get("accounts_receivable")),
        inventory=_m(d.get("inventory")),
        other_current_assets=_m(d.get("other_current_assets")),
        current_assets=_m(d.get("current_assets")),
        property_plant_equipment_net=_m(d.get("property_plant_equipment_net")),
        operating_lease_rou_asset=_m(d.get("operating_lease_rou_asset")),
        goodwill=_m(d.get("goodwill")),
        intangible_assets=_m(d.get("intangible_assets")),
        marketable_securities_noncurrent=_m(d.get("marketable_securities_noncurrent")),
        deferred_tax_assets=_m(d.get("deferred_tax_assets")),
        other_noncurrent_assets=_m(d.get("other_noncurrent_assets")),
        noncurrent_assets=_m(d.get("noncurrent_assets")),
        total_assets=_m(d.get("total_assets")),
        accounts_payable=_m(d.get("accounts_payable")),
        accrued_liabilities=_m(d.get("accrued_liabilities")),
        accrued_income_taxes=_m(d.get("accrued_income_taxes")),
        deferred_revenue_current=_m(d.get("deferred_revenue_current")),
        commercial_paper=_m(d.get("commercial_paper")),
        long_term_debt_current=ltd_cur,
        operating_lease_liability_current=_m(d.get("operating_lease_liability_current")),
        other_current_liabilities=_m(d.get("other_current_liabilities")),
        current_liabilities=_m(d.get("current_liabilities")),
        short_term_borrowings=stb,
        long_term_debt=ltd_non,
        operating_lease_liability_noncurrent=_m(d.get("operating_lease_liability_noncurrent")),
        finance_lease_liability=_m(d.get("finance_lease_liability")),
        deferred_tax_liabilities=_m(d.get("deferred_tax_liabilities")),
        other_noncurrent_liabilities=_m(d.get("other_noncurrent_liabilities")),
        noncurrent_liabilities=_m(d.get("noncurrent_liabilities")),
        total_liabilities=_m(d.get("total_liabilities")),
        total_debt=total_debt,
        retained_earnings=_m(d.get("retained_earnings")),
        total_equity=_m(d.get("total_equity")),
        total_liabilities_and_equity=_m(d.get("total_liabilities_and_equity")),
    )


def build_cash_flow(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[CashFlow]:
    if not any(f in d for f in _CASHFLOW_FIELDS):
        return None

    ocf   = _m(d.get("operating_cash_flow"))
    capex = abs(_m(d["capex"])) if d.get("capex") is not None else None

    return CashFlow(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        operating_cash_flow=ocf,
        net_income_cf=_m(d.get("net_income_cf")),
        depreciation_amortization_cf=_m(d.get("depreciation_amortization_cf")),
        stock_based_comp_cf=_m(d.get("stock_based_comp_cf")),
        deferred_income_tax_cf=_m(d.get("deferred_income_tax_cf")),
        changes_in_working_capital=_m(d.get("changes_in_working_capital")),
        investing_cash_flow=_m(d.get("investing_cash_flow")),
        capex=capex,
        acquisitions=_m(d.get("acquisitions")),
        purchases_of_investments=_m(d.get("purchases_of_investments")),
        proceeds_from_investments=_m(d.get("proceeds_from_investments")),
        financing_cash_flow=_m(d.get("financing_cash_flow")),
        stock_repurchases=_m(d.get("stock_repurchases")),
        dividends_paid=_m(d.get("dividends_paid")),
        debt_proceeds=_m(d.get("debt_proceeds")),
        debt_repayments=_m(d.get("debt_repayments")),
        stock_issuance_proceeds=_m(d.get("stock_issuance_proceeds")),
        tax_withholding_on_equity_awards=_m(d.get("tax_withholding_on_equity_awards")),
        free_cash_flow=(ocf - capex) if ocf is not None and capex is not None else None,
        net_change_in_cash=_m(d.get("net_change_in_cash")),
    )
