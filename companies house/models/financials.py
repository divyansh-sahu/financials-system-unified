from pydantic import BaseModel
from typing import Optional


class IncomeStatement(BaseModel):
    fiscal_year: int
    period_end: str
    form: str

    revenue: Optional[float] = None
    cost_of_revenue: Optional[float] = None
    gross_profit: Optional[float] = None

    research_and_development: Optional[float] = None
    selling_general_administrative: Optional[float] = None
    selling_and_marketing: Optional[float] = None
    general_and_administrative: Optional[float] = None
    advertising_expense: Optional[float] = None
    operating_expenses: Optional[float] = None

    operating_income: Optional[float] = None
    nonoperating_income: Optional[float] = None
    interest_expense: Optional[float] = None
    interest_income: Optional[float] = None
    income_before_tax: Optional[float] = None
    income_tax: Optional[float] = None
    net_income: Optional[float] = None

    eps_basic: Optional[float] = None
    eps_diluted: Optional[float] = None
    dividends_per_share: Optional[float] = None
    shares_outstanding: Optional[float] = None
    shares_diluted: Optional[float] = None

    depreciation_amortization: Optional[float] = None
    amortization_of_intangibles: Optional[float] = None
    stock_based_compensation: Optional[float] = None

    ebitda: Optional[float] = None
    gross_margin: Optional[float] = None
    operating_margin: Optional[float] = None
    net_margin: Optional[float] = None


class BalanceSheet(BaseModel):
    fiscal_year: int
    period_end: str
    form: str

    cash_and_equivalents: Optional[float] = None
    short_term_investments: Optional[float] = None
    accounts_receivable: Optional[float] = None
    inventory: Optional[float] = None
    other_current_assets: Optional[float] = None
    current_assets: Optional[float] = None

    property_plant_equipment_net: Optional[float] = None
    operating_lease_rou_asset: Optional[float] = None
    goodwill: Optional[float] = None
    intangible_assets: Optional[float] = None
    marketable_securities_noncurrent: Optional[float] = None
    deferred_tax_assets: Optional[float] = None
    other_noncurrent_assets: Optional[float] = None
    noncurrent_assets: Optional[float] = None

    total_assets: Optional[float] = None

    accounts_payable: Optional[float] = None
    accrued_liabilities: Optional[float] = None
    accrued_income_taxes: Optional[float] = None
    deferred_revenue_current: Optional[float] = None
    commercial_paper: Optional[float] = None
    long_term_debt_current: Optional[float] = None
    operating_lease_liability_current: Optional[float] = None
    other_current_liabilities: Optional[float] = None
    current_liabilities: Optional[float] = None

    short_term_borrowings: Optional[float] = None

    long_term_debt: Optional[float] = None
    operating_lease_liability_noncurrent: Optional[float] = None
    finance_lease_liability: Optional[float] = None
    deferred_tax_liabilities: Optional[float] = None
    other_noncurrent_liabilities: Optional[float] = None
    noncurrent_liabilities: Optional[float] = None

    total_liabilities: Optional[float] = None
    total_debt: Optional[float] = None

    retained_earnings: Optional[float] = None
    total_equity: Optional[float] = None
    total_liabilities_and_equity: Optional[float] = None


class CashFlow(BaseModel):
    fiscal_year: int
    period_end: str
    form: str

    operating_cash_flow: Optional[float] = None
    net_income_cf: Optional[float] = None
    depreciation_amortization_cf: Optional[float] = None
    stock_based_comp_cf: Optional[float] = None
    deferred_income_tax_cf: Optional[float] = None
    changes_in_working_capital: Optional[float] = None

    investing_cash_flow: Optional[float] = None
    capex: Optional[float] = None
    acquisitions: Optional[float] = None
    purchases_of_investments: Optional[float] = None
    proceeds_from_investments: Optional[float] = None

    financing_cash_flow: Optional[float] = None
    stock_repurchases: Optional[float] = None
    dividends_paid: Optional[float] = None
    debt_proceeds: Optional[float] = None
    debt_repayments: Optional[float] = None
    stock_issuance_proceeds: Optional[float] = None
    tax_withholding_on_equity_awards: Optional[float] = None

    free_cash_flow: Optional[float] = None
    net_change_in_cash: Optional[float] = None
