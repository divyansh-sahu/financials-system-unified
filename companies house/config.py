import os
from dotenv import load_dotenv
load_dotenv()

COMPANIES_HOUSE = {
    "api_key":               os.environ.get("CH_API_KEY", "92e87b2b-752e-42e9-904b-77f53ce72a4f"),
    "rate_limit_per_second": 2,

    "base_url":     "https://api.company-information.service.gov.uk",
    "document_url": "https://document-api.company-information.service.gov.uk",

    "endpoints": {
        "search":         "/search/companies",
        "company":        "/company/{number}",
        "filing_history": "/company/{number}/filing-history",
        "officers":       "/company/{number}/officers",
        "pscs":           "/company/{number}/persons-with-significant-control",
        "document":       "/document/{doc_id}/content",
    },

    "accounts_types": {"AA", "AA01", "AAMD", "ACCOUNTS TYPE NOT AVAILABLE"},
}

# ── Field sets (mirrored from the EDGAR project for schema parity) ────────────

income_fields = {
    "revenue", "cost_of_revenue", "gross_profit",
    "research_and_development", "selling_general_administrative",
    "selling_and_marketing", "general_and_administrative",
    "advertising_expense", "operating_expenses",
    "operating_income", "nonoperating_income",
    "interest_expense", "interest_income",
    "income_before_tax", "income_tax", "net_income",
    "eps_basic", "eps_diluted", "dividends_per_share",
    "shares_outstanding", "shares_diluted",
    "depreciation_amortization", "amortization_of_intangibles",
    "stock_based_compensation",
}

balance_fields = {
    "cash_and_equivalents", "short_term_investments", "accounts_receivable",
    "inventory", "other_current_assets", "current_assets",
    "property_plant_equipment_net", "operating_lease_rou_asset",
    "goodwill", "intangible_assets", "marketable_securities_noncurrent",
    "deferred_tax_assets", "other_noncurrent_assets", "noncurrent_assets",
    "total_assets",
    "accounts_payable", "accrued_liabilities", "accrued_income_taxes",
    "deferred_revenue_current", "commercial_paper", "long_term_debt_current",
    "operating_lease_liability_current", "other_current_liabilities", "current_liabilities",
    "short_term_borrowings", "long_term_debt", "operating_lease_liability_noncurrent",
    "finance_lease_liability", "deferred_tax_liabilities", "other_noncurrent_liabilities",
    "noncurrent_liabilities", "total_liabilities", "total_debt",
    "retained_earnings", "total_equity", "total_liabilities_and_equity",
}

cashflow_fields = {
    "operating_cash_flow", "net_income_cf",
    "depreciation_amortization_cf", "stock_based_comp_cf", "deferred_income_tax_cf",
    "changes_in_working_capital",
    "investing_cash_flow", "capex", "acquisitions",
    "purchases_of_investments", "proceeds_from_investments",
    "financing_cash_flow", "stock_repurchases", "dividends_paid",
    "debt_proceeds", "debt_repayments", "stock_issuance_proceeds",
    "net_change_in_cash",
}

ALL_FIELDS = income_fields | balance_fields | cashflow_fields
