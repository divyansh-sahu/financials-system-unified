"""
Canonical nested financial-statement model + a flat→nested mapper.

`schema.FlatFinancialStatements` is the flat model the LLM populates (flat for
extraction reliability). This module is the canonical, nested representation used
by the rest of the application, plus a single deterministic, lossless mapper
`structure_financials` that reorganises the flat model into it.

Structural container keys are PascalCase (Metadata, BalanceSheet, CurrentAssets,
ShareholdersEquity, OperatingExpenses, ...); leaf value fields are snake_case.

The mapper does nothing but reorganise fields: no calculations, no validation,
no reflection, no dynamic attributes — every flat field is assigned to exactly
one nested field, by name, explicitly.
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel

from .schema import FlatFinancialStatements


# ── Metadata ──────────────────────────────────────────────────────────────────

class Metadata(BaseModel):
    reporting_entity: Optional[str] = None
    fiscal_year: Optional[int] = None
    fiscal_period: Optional[str] = None
    period_end: Optional[str] = None
    filing_date: Optional[str] = None
    country: Optional[str] = None
    currency: Optional[str] = None
    accounting_standard: Optional[str] = None
    statement_type: Optional[str] = None
    consolidated: Optional[bool] = None
    # Units of the values in this response. reported_scale (the scale the source
    # document used) is internal plumbing and intentionally not exposed.
    normalized_units: Optional[str] = None


# ── Balance sheet ─────────────────────────────────────────────────────────────

class CurrentAssets(BaseModel):
    cash_and_equivalents: Optional[float] = None
    restricted_cash: Optional[float] = None
    short_term_investments: Optional[float] = None
    accounts_receivable: Optional[float] = None
    notes_receivable: Optional[float] = None
    inventory: Optional[float] = None
    assets_held_for_sale: Optional[float] = None
    prepaid_expenses: Optional[float] = None
    other_current_assets: Optional[float] = None
    total_current_assets: Optional[float] = None


class NonCurrentAssets(BaseModel):
    property_plant_equipment: Optional[float] = None
    right_of_use_assets: Optional[float] = None
    investment_property: Optional[float] = None
    goodwill: Optional[float] = None
    intangible_assets: Optional[float] = None
    long_term_investments: Optional[float] = None
    deferred_tax_assets: Optional[float] = None
    other_non_current_assets: Optional[float] = None
    total_non_current_assets: Optional[float] = None


class Assets(BaseModel):
    CurrentAssets: CurrentAssets
    NonCurrentAssets: NonCurrentAssets
    total_assets: Optional[float] = None


class CurrentLiabilities(BaseModel):
    accounts_payable: Optional[float] = None
    short_term_debt: Optional[float] = None
    current_portion_long_term_debt: Optional[float] = None
    lease_liabilities_current: Optional[float] = None
    accrued_liabilities: Optional[float] = None
    income_tax_payable: Optional[float] = None
    other_current_liabilities: Optional[float] = None
    total_current_liabilities: Optional[float] = None


class NonCurrentLiabilities(BaseModel):
    long_term_debt: Optional[float] = None
    lease_liabilities_non_current: Optional[float] = None
    deferred_tax_liabilities: Optional[float] = None
    pension_liabilities: Optional[float] = None
    provisions: Optional[float] = None
    other_non_current_liabilities: Optional[float] = None
    total_non_current_liabilities: Optional[float] = None


class Liabilities(BaseModel):
    CurrentLiabilities: CurrentLiabilities
    NonCurrentLiabilities: NonCurrentLiabilities
    total_liabilities: Optional[float] = None


class ShareholdersEquity(BaseModel):
    share_capital: Optional[float] = None
    preferred_stock: Optional[float] = None
    common_stock: Optional[float] = None
    additional_paid_in_capital: Optional[float] = None
    retained_earnings: Optional[float] = None
    accumulated_other_comprehensive_income: Optional[float] = None
    treasury_stock: Optional[float] = None
    reserves: Optional[float] = None
    other_equity: Optional[float] = None
    non_controlling_interest: Optional[float] = None
    total_shareholders_equity: Optional[float] = None


class BalanceSheet(BaseModel):
    Assets: Assets
    Liabilities: Liabilities
    ShareholdersEquity: ShareholdersEquity


# ── Income statement ──────────────────────────────────────────────────────────

class Revenue(BaseModel):
    revenue: Optional[float] = None
    cost_of_sales: Optional[float] = None
    gross_profit: Optional[float] = None


class OperatingExpenses(BaseModel):
    research_and_development: Optional[float] = None
    selling_general_administrative: Optional[float] = None
    depreciation: Optional[float] = None
    amortization: Optional[float] = None
    share_based_compensation: Optional[float] = None
    other_operating_expenses: Optional[float] = None
    operating_expenses: Optional[float] = None
    operating_profit: Optional[float] = None
    ebitda: Optional[float] = None


class FinancialItems(BaseModel):
    financial_income: Optional[float] = None
    financial_expense: Optional[float] = None
    interest_income: Optional[float] = None
    interest_expense: Optional[float] = None
    non_operating_income: Optional[float] = None


class Taxation(BaseModel):
    pretax_income: Optional[float] = None
    income_tax_expense: Optional[float] = None


class Earnings(BaseModel):
    net_income: Optional[float] = None
    other_comprehensive_income: Optional[float] = None
    comprehensive_income: Optional[float] = None
    net_income_to_common: Optional[float] = None
    weighted_average_shares_basic: Optional[float] = None
    weighted_average_shares_diluted: Optional[float] = None
    basic_eps: Optional[float] = None
    diluted_eps: Optional[float] = None


class IncomeStatement(BaseModel):
    Revenue: Revenue
    OperatingExpenses: OperatingExpenses
    FinancialItems: FinancialItems
    Taxation: Taxation
    Earnings: Earnings


# ── Cash flow statement ───────────────────────────────────────────────────────

class OperatingActivities(BaseModel):
    operating_cash_flow: Optional[float] = None


class InvestingActivities(BaseModel):
    capital_expenditure: Optional[float] = None
    acquisitions: Optional[float] = None
    asset_disposals: Optional[float] = None
    investment_purchases: Optional[float] = None
    investment_sales: Optional[float] = None
    investing_cash_flow: Optional[float] = None


class FinancingActivities(BaseModel):
    debt_issued: Optional[float] = None
    debt_repaid: Optional[float] = None
    equity_issued: Optional[float] = None
    share_buybacks: Optional[float] = None
    dividends_paid: Optional[float] = None
    financing_cash_flow: Optional[float] = None


class CashReconciliation(BaseModel):
    beginning_cash: Optional[float] = None
    effect_of_exchange_rate: Optional[float] = None
    net_change_in_cash: Optional[float] = None
    ending_cash: Optional[float] = None
    free_cash_flow: Optional[float] = None


class CashFlowStatement(BaseModel):
    OperatingActivities: OperatingActivities
    InvestingActivities: InvestingActivities
    FinancingActivities: FinancingActivities
    CashReconciliation: CashReconciliation


# ── Top level ─────────────────────────────────────────────────────────────────

class FinancialStatements(BaseModel):
    Metadata: Metadata
    BalanceSheet: BalanceSheet
    IncomeStatement: IncomeStatement
    CashFlowStatement: CashFlowStatement


# ── Mapper ────────────────────────────────────────────────────────────────────

def structure_financials(flat: FlatFinancialStatements) -> dict:
    """Reorganise the flat LLM model into the nested canonical model.

    Deterministic and lossless: every field of ``FlatFinancialStatements`` is
    assigned to exactly one nested field. Nothing is computed, validated or dropped.
    """
    financials = FinancialStatements(
        Metadata=Metadata(
            reporting_entity=flat.reporting_entity,
            fiscal_year=flat.fiscal_year,
            fiscal_period=flat.fiscal_period,
            period_end=flat.period_end,
            filing_date=flat.filing_date,
            country=flat.country,
            currency=flat.currency,
            accounting_standard=flat.accounting_standard,
            statement_type=flat.statement_type,
            consolidated=flat.consolidated,
            normalized_units=flat.normalized_units,
        ),
        BalanceSheet=BalanceSheet(
            Assets=Assets(
                CurrentAssets=CurrentAssets(
                    cash_and_equivalents=flat.cash_and_equivalents,
                    restricted_cash=flat.restricted_cash,
                    short_term_investments=flat.short_term_investments,
                    accounts_receivable=flat.accounts_receivable,
                    notes_receivable=flat.notes_receivable,
                    inventory=flat.inventory,
                    assets_held_for_sale=flat.assets_held_for_sale,
                    prepaid_expenses=flat.prepaid_expenses,
                    other_current_assets=flat.other_current_assets,
                    total_current_assets=flat.total_current_assets,
                ),
                NonCurrentAssets=NonCurrentAssets(
                    property_plant_equipment=flat.property_plant_equipment,
                    right_of_use_assets=flat.right_of_use_assets,
                    investment_property=flat.investment_property,
                    goodwill=flat.goodwill,
                    intangible_assets=flat.intangible_assets,
                    long_term_investments=flat.long_term_investments,
                    deferred_tax_assets=flat.deferred_tax_assets,
                    other_non_current_assets=flat.other_non_current_assets,
                    total_non_current_assets=flat.total_non_current_assets,
                ),
                total_assets=flat.total_assets,
            ),
            Liabilities=Liabilities(
                CurrentLiabilities=CurrentLiabilities(
                    accounts_payable=flat.accounts_payable,
                    short_term_debt=flat.short_term_debt,
                    current_portion_long_term_debt=flat.current_portion_long_term_debt,
                    lease_liabilities_current=flat.lease_liabilities_current,
                    accrued_liabilities=flat.accrued_liabilities,
                    income_tax_payable=flat.income_tax_payable,
                    other_current_liabilities=flat.other_current_liabilities,
                    total_current_liabilities=flat.total_current_liabilities,
                ),
                NonCurrentLiabilities=NonCurrentLiabilities(
                    long_term_debt=flat.long_term_debt,
                    lease_liabilities_non_current=flat.lease_liabilities_non_current,
                    deferred_tax_liabilities=flat.deferred_tax_liabilities,
                    pension_liabilities=flat.pension_liabilities,
                    provisions=flat.provisions,
                    other_non_current_liabilities=flat.other_non_current_liabilities,
                    total_non_current_liabilities=flat.total_non_current_liabilities,
                ),
                total_liabilities=flat.total_liabilities,
            ),
            ShareholdersEquity=ShareholdersEquity(
                share_capital=flat.share_capital,
                preferred_stock=flat.preferred_stock,
                common_stock=flat.common_stock,
                additional_paid_in_capital=flat.additional_paid_in_capital,
                retained_earnings=flat.retained_earnings,
                accumulated_other_comprehensive_income=flat.accumulated_other_comprehensive_income,
                treasury_stock=flat.treasury_stock,
                reserves=flat.reserves,
                other_equity=flat.other_equity,
                non_controlling_interest=flat.non_controlling_interest,
                total_shareholders_equity=flat.total_shareholders_equity,
            ),
        ),
        IncomeStatement=IncomeStatement(
            Revenue=Revenue(
                revenue=flat.revenue,
                cost_of_sales=flat.cost_of_sales,
                gross_profit=flat.gross_profit,
            ),
            OperatingExpenses=OperatingExpenses(
                research_and_development=flat.research_and_development,
                selling_general_administrative=flat.selling_general_administrative,
                depreciation=flat.depreciation,
                amortization=flat.amortization,
                share_based_compensation=flat.share_based_compensation,
                other_operating_expenses=flat.other_operating_expenses,
                operating_expenses=flat.operating_expenses,
                operating_profit=flat.operating_profit,
                ebitda=flat.ebitda,
            ),
            FinancialItems=FinancialItems(
                financial_income=flat.financial_income,
                financial_expense=flat.financial_expense,
                interest_income=flat.interest_income,
                interest_expense=flat.interest_expense,
                non_operating_income=flat.non_operating_income,
            ),
            Taxation=Taxation(
                pretax_income=flat.pretax_income,
                income_tax_expense=flat.income_tax_expense,
            ),
            Earnings=Earnings(
                net_income=flat.net_income,
                other_comprehensive_income=flat.other_comprehensive_income,
                comprehensive_income=flat.comprehensive_income,
                net_income_to_common=flat.net_income_to_common,
                weighted_average_shares_basic=flat.weighted_average_shares_basic,
                weighted_average_shares_diluted=flat.weighted_average_shares_diluted,
                basic_eps=flat.basic_eps,
                diluted_eps=flat.diluted_eps,
            ),
        ),
        CashFlowStatement=CashFlowStatement(
            OperatingActivities=OperatingActivities(
                operating_cash_flow=flat.operating_cash_flow,
            ),
            InvestingActivities=InvestingActivities(
                capital_expenditure=flat.capital_expenditure,
                acquisitions=flat.acquisitions,
                asset_disposals=flat.asset_disposals,
                investment_purchases=flat.investment_purchases,
                investment_sales=flat.investment_sales,
                investing_cash_flow=flat.investing_cash_flow,
            ),
            FinancingActivities=FinancingActivities(
                debt_issued=flat.debt_issued,
                debt_repaid=flat.debt_repaid,
                equity_issued=flat.equity_issued,
                share_buybacks=flat.share_buybacks,
                dividends_paid=flat.dividends_paid,
                financing_cash_flow=flat.financing_cash_flow,
            ),
            CashReconciliation=CashReconciliation(
                beginning_cash=flat.beginning_cash,
                effect_of_exchange_rate=flat.effect_of_exchange_rate,
                net_change_in_cash=flat.net_change_in_cash,
                ending_cash=flat.ending_cash,
                free_cash_flow=flat.free_cash_flow,
            ),
        ),
    )
    # exclude_none is intentionally OFF: every field always appears (null when absent)
    # so the output schema is identical for every filing.
    return financials.model_dump(mode="json")
