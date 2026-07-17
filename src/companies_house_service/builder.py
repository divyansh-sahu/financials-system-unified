"""Assemble Pydantic financial models from a flat {field: value} dict."""

from typing import Optional
from models.financials import IncomeStatement, BalanceSheet, CashFlow
from config import income_fields, balance_fields, cashflow_fields


def build_income_statement(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[IncomeStatement]:
    if not any(f in d for f in income_fields):
        return None

    rev  = d.get("revenue")
    cogs = d.get("cost_of_revenue")
    gp   = d.get("gross_profit") or (
        (rev - cogs) if rev is not None and cogs is not None else None
    )
    ebit = d.get("operating_income")
    # Prefer IS D&A; fall back to CF reconciliation D&A when IS is absent
    da   = d.get("depreciation_amortization") or d.get("depreciation_amortization_cf")
    ni   = d.get("net_income")
    ie   = d.get("interest_expense")
    ii   = d.get("interest_income")
    tax  = d.get("income_tax")

    return IncomeStatement(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        revenue=rev,
        cost_of_revenue=cogs,
        gross_profit=gp,
        research_and_development=d.get("research_and_development"),
        selling_general_administrative=d.get("selling_general_administrative"),
        selling_and_marketing=d.get("selling_and_marketing"),
        general_and_administrative=d.get("general_and_administrative"),
        advertising_expense=d.get("advertising_expense"),
        operating_expenses=d.get("operating_expenses"),
        operating_income=ebit,
        nonoperating_income=d.get("nonoperating_income"),
        interest_expense=d.get("interest_expense"),
        interest_income=d.get("interest_income"),
        income_before_tax=d.get("income_before_tax"),
        income_tax=d.get("income_tax"),
        net_income=ni,
        eps_basic=d.get("eps_basic"),
        eps_diluted=d.get("eps_diluted"),
        dividends_per_share=d.get("dividends_per_share"),
        shares_outstanding=d.get("shares_outstanding"),
        shares_diluted=d.get("shares_diluted"),
        depreciation_amortization=da,
        amortization_of_intangibles=d.get("amortization_of_intangibles"),
        stock_based_compensation=d.get("stock_based_compensation"),
        # Prefer computed ebit+da (operating EBITDA); fall back to ni-based; last resort: extracted
        ebitda=(
            (ebit + da) if ebit is not None and da is not None else (
                (ni + (ie or 0) - (ii or 0) + (tax or 0) + (da or 0))
                if ni is not None and da is not None else d.get("ebitda")
            )
        ),
        gross_margin=(gp / rev)   if gp   is not None and rev          else None,
        operating_margin=(ebit / rev) if ebit is not None and rev      else None,
        net_margin=(ni / rev)     if ni   is not None and rev          else None,
    )


def build_balance_sheet(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[BalanceSheet]:
    if not any(f in d for f in balance_fields):
        return None

    stb     = d.get("short_term_borrowings")
    ltd_cur = d.get("long_term_debt_current")
    ltd_non = d.get("long_term_debt")
    total_debt = d.get("total_debt") or (
        (stb or 0) + (ltd_cur or 0) + (ltd_non or 0)
        if any(x is not None for x in (stb, ltd_cur, ltd_non)) else None
    )

    return BalanceSheet(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        cash_and_equivalents=d.get("cash_and_equivalents"),
        short_term_investments=d.get("short_term_investments"),
        accounts_receivable=d.get("accounts_receivable"),
        inventory=d.get("inventory"),
        other_current_assets=d.get("other_current_assets"),
        current_assets=d.get("current_assets"),
        property_plant_equipment_net=d.get("property_plant_equipment_net"),
        operating_lease_rou_asset=d.get("operating_lease_rou_asset"),
        goodwill=d.get("goodwill"),
        intangible_assets=d.get("intangible_assets"),
        marketable_securities_noncurrent=d.get("marketable_securities_noncurrent"),
        deferred_tax_assets=d.get("deferred_tax_assets"),
        other_noncurrent_assets=d.get("other_noncurrent_assets"),
        noncurrent_assets=d.get("noncurrent_assets"),
        total_assets=d.get("total_assets"),
        accounts_payable=d.get("accounts_payable"),
        accrued_liabilities=d.get("accrued_liabilities"),
        accrued_income_taxes=d.get("accrued_income_taxes"),
        deferred_revenue_current=d.get("deferred_revenue_current"),
        commercial_paper=d.get("commercial_paper"),
        long_term_debt_current=ltd_cur,
        operating_lease_liability_current=d.get("operating_lease_liability_current"),
        other_current_liabilities=d.get("other_current_liabilities"),
        current_liabilities=d.get("current_liabilities"),
        short_term_borrowings=stb,
        long_term_debt=ltd_non,
        operating_lease_liability_noncurrent=d.get("operating_lease_liability_noncurrent"),
        finance_lease_liability=d.get("finance_lease_liability"),
        deferred_tax_liabilities=d.get("deferred_tax_liabilities"),
        other_noncurrent_liabilities=d.get("other_noncurrent_liabilities"),
        noncurrent_liabilities=d.get("noncurrent_liabilities"),
        total_liabilities=d.get("total_liabilities"),
        total_debt=total_debt,
        retained_earnings=d.get("retained_earnings"),
        total_equity=d.get("total_equity"),
        total_liabilities_and_equity=d.get("total_liabilities_and_equity"),
    )


def build_cash_flow(
    fy: Optional[int], end: str, form: str, d: dict
) -> Optional[CashFlow]:
    if not any(f in d for f in cashflow_fields):
        return None

    ocf   = d.get("operating_cash_flow")
    capex = abs(d["capex"]) if d.get("capex") is not None else None

    return CashFlow(
        fiscal_year=fy or 0,
        period_end=end,
        form=form,
        operating_cash_flow=ocf,
        net_income_cf=d.get("net_income_cf"),
        depreciation_amortization_cf=d.get("depreciation_amortization_cf"),
        stock_based_comp_cf=d.get("stock_based_comp_cf"),
        deferred_income_tax_cf=d.get("deferred_income_tax_cf"),
        changes_in_working_capital=d.get("changes_in_working_capital"),
        investing_cash_flow=d.get("investing_cash_flow"),
        capex=capex,
        acquisitions=d.get("acquisitions"),
        purchases_of_investments=d.get("purchases_of_investments"),
        proceeds_from_investments=d.get("proceeds_from_investments"),
        financing_cash_flow=d.get("financing_cash_flow"),
        stock_repurchases=d.get("stock_repurchases"),
        dividends_paid=d.get("dividends_paid"),
        debt_proceeds=d.get("debt_proceeds"),
        debt_repayments=d.get("debt_repayments"),
        stock_issuance_proceeds=d.get("stock_issuance_proceeds"),
        tax_withholding_on_equity_awards=d.get("tax_withholding_on_equity_awards"),
        free_cash_flow=(
            (ocf - capex) if ocf is not None and capex is not None
            else d.get("free_cash_flow")
        ),
        net_change_in_cash=d.get("net_change_in_cash"),
    )
