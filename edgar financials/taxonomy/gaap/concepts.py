"""
Auto-expansion concept patterns for US-GAAP fields.

For each field, defines:
  include  — tag substrings that qualify a tag as relevant to this concept
  exclude  — substrings that disqualify a tag (segment-level, discontinued-ops, bank-specific, etc.)
  min_fc   — minimum filer count to include an auto-discovered tag

These patterns are used by TaxonomyManager.auto_expand_field() to supplement
the curated primary list in map.py. Curated tags always take precedence.
"""

CONCEPT_PATTERNS: dict[str, dict] = {

    # ── Income Statement ─────────────────────────────────────────────────────

    "revenue": {
        "include": ["Revenues", "Revenue", "SalesRevenue", "NetRevenue"],
        "exclude": [
            "TextBlock", "PolicyTextBlock", "Abstract", "Deferred", "Acquisition",
            "ProForma", "Acquir", "Recognized", "Brokerage", "Future",
            "RelatedParties", "FromRelated", "ByGeographic", "Disaggregation",
            "RemainingPerformance", "ExternalCustomers", "Cost", "Unearned",
            "DisposalGroup", "DiscontinuedOperation",
        ],
        "min_fc": 200,
    },

    "cost_of_revenue": {
        "include": ["CostOfRevenue", "CostOfGoods", "CostOfServices", "CostOfSales"],
        "exclude": [
            "TextBlock", "Abstract", "Gross", "Net", "Excluding",
            "DisposalGroup", "DiscontinuedOperation", "Capitalized",
        ],
        "min_fc": 100,
    },

    "gross_profit": {
        "include": ["GrossProfit"],
        "exclude": ["TextBlock", "Abstract", "Margin", "DisposalGroup"],
        "min_fc": 50,
    },

    "operating_income": {
        "include": [
            "OperatingIncomeLoss",
            "IncomeLossFromContinuingOperationsBeforeInterest",
        ],
        "exclude": ["TextBlock", "Abstract", "Equity", "DisposalGroup", "Discontinued"],
        "min_fc": 100,
    },

    "operating_expenses": {
        "include": ["OperatingExpenses"],
        "exclude": ["TextBlock", "Abstract", "Other", "DisposalGroup"],
        "min_fc": 100,
    },

    "nonoperating_income": {
        "include": ["NonoperatingIncome", "OtherNonoperatingIncome"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 50,
    },

    "interest_expense": {
        "include": ["InterestExpense", "InterestAndDebtExpense", "FinancingInterestExpense"],
        "exclude": [
            "TextBlock", "PolicyTextBlock", "Abstract", "Deposit", "Federal",
            "Tax", "Unrecognized", "Prepetition", "Savings",
            "LiabilityForFuturePolicyBenefit", "MarketRiskBenefit",
            "RepurchaseAgreements", "DisposalGroup", "DiscontinuedOperation",
            "Examination", "IncomeTax", "Penalties", "RevenuesNet",
        ],
        "min_fc": 30,
    },

    "interest_income": {
        "include": ["InterestIncome", "InvestmentIncomeInterest", "InterestAndInvestment"],
        "exclude": [
            "TextBlock", "Abstract", "Tax", "Loan", "Mortgage",
            "DisposalGroup", "DiscontinuedOperation", "Expense",
        ],
        "min_fc": 100,
    },

    "income_before_tax": {
        "include": [
            "IncomeLossFromContinuingOperationsBeforeIncomeTax",
            "IncomeLossFromContinuingOperationsBeforeIncomeTaxes",
        ],
        "exclude": ["TextBlock", "Abstract", "Equity", "DisposalGroup"],
        "min_fc": 100,
    },

    "income_tax": {
        "include": ["IncomeTaxExpenseBenefit"],
        "exclude": ["TextBlock", "Abstract", "Rate", "Reconciliation", "DisposalGroup"],
        "min_fc": 100,
    },

    "net_income": {
        "include": [
            "NetIncomeLoss", "ProfitLoss",
            "IncomeLossFromContinuingOperations",
            "NetIncomeLossAvailableToCommonStockholders",
        ],
        "exclude": [
            "TextBlock", "Abstract", "Equity", "Noncontrolling",
            "DisposalGroup", "DiscontinuedOperation", "Attributable",
            "PerShare", "Diluted", "Basic",
        ],
        "min_fc": 100,
    },

    "depreciation_amortization": {
        "include": [
            "DepreciationDepletionAndAmortization",
            "DepreciationAndAmortization",
            "Depreciation",
        ],
        "exclude": [
            "TextBlock", "Abstract", "Accumulated", "Property", "Depletion",
            "DisposalGroup", "DiscontinuedOperation", "CostOfGoods", "Nonproduction",
            "ExpenseOnReclassified",
        ],
        "min_fc": 200,
    },

    "amortization_of_intangibles": {
        "include": ["AmortizationOfIntangibleAssets", "AmortizationOfIntangibles"],
        "exclude": ["TextBlock", "Abstract", "FinancingCosts"],
        "min_fc": 100,
    },

    "research_and_development": {
        "include": ["ResearchAndDevelopment"],
        "exclude": ["TextBlock", "Abstract", "Acquired", "InProcess", "DisposalGroup"],
        "min_fc": 100,
    },

    "selling_general_administrative": {
        "include": ["SellingGeneralAndAdministrativeExpense"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 100,
    },

    "selling_and_marketing": {
        "include": ["SellingAndMarketing", "SellingExpense", "MarketingExpense"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 50,
    },

    "general_and_administrative": {
        "include": ["GeneralAndAdministrativeExpense"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 100,
    },

    "advertising_expense": {
        "include": ["AdvertisingExpense"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "stock_based_compensation": {
        "include": ["ShareBasedCompensation", "AllocatedShareBasedCompensation", "StockBasedCompensation"],
        "exclude": ["TextBlock", "Abstract", "Award", "Arrangement"],
        "min_fc": 100,
    },

    "eps_basic": {
        "include": ["EarningsPerShareBasic"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 100,
    },

    "eps_diluted": {
        "include": ["EarningsPerShareDiluted"],
        "exclude": ["TextBlock", "Abstract", "DisposalGroup"],
        "min_fc": 100,
    },

    "dividends_per_share": {
        "include": ["CommonStockDividendsPerShare", "DividendsPerShare"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "shares_outstanding": {
        "include": ["CommonStockSharesOutstanding", "WeightedAverageNumberOfSharesOutstandingBasic"],
        "exclude": ["TextBlock", "Abstract", "Authorized", "Issued"],
        "min_fc": 100,
    },

    "shares_diluted": {
        "include": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    # ── Balance Sheet — Current Assets ──────────────────────────────────────

    "cash_and_equivalents": {
        "include": ["CashAndCashEquivalents", "CashCashEquivalents"],
        "exclude": [
            "TextBlock", "Abstract", "Restricted", "Period",
            "Increase", "Decrease", "FairValue", "AtFairValue",
        ],
        "min_fc": 200,
    },

    "short_term_investments": {
        "include": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesCurrent"],
        "exclude": ["TextBlock", "Abstract", "Gross", "Unrealized", "Amortized"],
        "min_fc": 50,
    },

    "accounts_receivable": {
        "include": ["AccountsReceivableNet", "ReceivablesNetCurrent"],
        "exclude": ["TextBlock", "Abstract", "Allowance", "Related"],
        "min_fc": 100,
    },

    "inventory": {
        "include": ["InventoryNet", "Inventories"],
        "exclude": ["TextBlock", "Abstract", "Finished", "RawMaterial", "WorkInProcess", "WriteDown"],
        "min_fc": 200,
    },

    "other_current_assets": {
        "include": ["OtherAssetsCurrent", "PrepaidExpenseAndOtherAssets"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "current_assets": {
        "include": ["AssetsCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 200,
    },

    # ── Balance Sheet — Non-current Assets ──────────────────────────────────

    "property_plant_equipment_net": {
        "include": ["PropertyPlantAndEquipmentNet", "PropertyPlantAndEquipmentAndFinanceLease"],
        "exclude": ["TextBlock", "Abstract", "Gross", "Accumulated", "Depreciation"],
        "min_fc": 200,
    },

    "operating_lease_rou_asset": {
        "include": ["OperatingLeaseRightOfUseAsset"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "goodwill": {
        "include": ["Goodwill"],
        "exclude": [
            "TextBlock", "Abstract", "Acquired", "Impaired", "WrittenOff",
            "Impairment", "Period", "Increase", "Decrease", "Additions",
        ],
        "min_fc": 200,
    },

    "intangible_assets": {
        "include": ["IntangibleAssetsNet", "FiniteLivedIntangibleAssetsNet"],
        "exclude": ["TextBlock", "Abstract", "Gross", "Accumulated", "Amortization"],
        "min_fc": 100,
    },

    "deferred_tax_assets": {
        "include": ["DeferredIncomeTaxAssetsNet", "DeferredTaxAssetsNet"],
        "exclude": ["TextBlock", "Abstract", "Gross", "Valuation", "Component"],
        "min_fc": 100,
    },

    "marketable_securities_noncurrent": {
        "include": ["MarketableSecuritiesNoncurrent", "LongTermInvestments"],
        "exclude": ["TextBlock", "Abstract", "Gross"],
        "min_fc": 50,
    },

    "other_noncurrent_assets": {
        "include": ["OtherAssetsNoncurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "noncurrent_assets": {
        "include": ["AssetsNoncurrent", "NoncurrentAssets"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "total_assets": {
        "include": ["Assets"],
        "exclude": [
            "TextBlock", "Abstract", "Current", "Noncurrent", "Fair", "Net",
            "Property", "Lease", "Operating", "Financial", "Goodwill",
            "Intangible", "Deferred", "Other", "Total", "LiabilitiesAnd",
        ],
        "min_fc": 500,
    },

    # ── Balance Sheet — Current Liabilities ─────────────────────────────────

    "accounts_payable": {
        "include": ["AccountsPayableCurrent", "AccountsPayable"],
        "exclude": ["TextBlock", "Abstract", "Related", "Accrued"],
        "min_fc": 200,
    },

    "accrued_liabilities": {
        "include": [
            "AccruedLiabilitiesCurrent", "EmployeeRelatedLiabilitiesCurrent",
            "OtherAccruedLiabilities",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "accrued_income_taxes": {
        "include": ["AccruedIncomeTaxesCurrent", "TaxesPayableCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "deferred_revenue_current": {
        "include": ["ContractWithCustomerLiabilityCurrent", "DeferredRevenueCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "commercial_paper": {
        "include": ["CommercialPaper"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "short_term_borrowings": {
        "include": ["ShortTermBorrowings", "DebtCurrent", "NotesPayableCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "long_term_debt_current": {
        "include": [
            "LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "operating_lease_liability_current": {
        "include": ["OperatingLeaseLiabilityCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "other_current_liabilities": {
        "include": ["OtherLiabilitiesCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "current_liabilities": {
        "include": ["LiabilitiesCurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 200,
    },

    # ── Balance Sheet — Non-current Liabilities ──────────────────────────────

    "long_term_debt": {
        "include": [
            "LongTermDebtNoncurrent", "LongTermDebt",
            "LongTermNotesPayable", "LongTermDebtAndCapitalLeaseObligations",
        ],
        "exclude": [
            "TextBlock", "Abstract", "Current", "Maturities", "Fair",
            "Convertible", "Unamortized",
        ],
        "min_fc": 100,
    },

    "operating_lease_liability_noncurrent": {
        "include": ["OperatingLeaseLiabilityNoncurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "finance_lease_liability": {
        "include": ["FinanceLeaseLiabilityNoncurrent", "FinanceLeaseLiability"],
        "exclude": ["TextBlock", "Abstract", "Current", "Payments"],
        "min_fc": 50,
    },

    "deferred_tax_liabilities": {
        "include": ["DeferredIncomeTaxLiabilities", "DeferredTaxLiabilitiesNet"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "other_noncurrent_liabilities": {
        "include": ["OtherLiabilitiesNoncurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "noncurrent_liabilities": {
        "include": ["LiabilitiesNoncurrent"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "total_liabilities": {
        "include": ["Liabilities"],
        "exclude": [
            "TextBlock", "Abstract", "Current", "Noncurrent", "And",
            "Long", "Short", "Lease", "Operating", "Finance", "Deferred",
            "Other", "Fair",
            # exclude cash flow movement tags
            "IncreaseDecrease", "Payments", "Proceeds", "Change", "Accrued",
            "Payable", "Contingent", "Employer", "Pension", "Benefit",
            "Assumed", "Stockholders", "Employee",
        ],
        "min_fc": 500,
    },

    "total_debt": {
        "include": [
            "DebtLongtermAndShorttermCombinedAmount",
            "DebtAndCapitalLeaseObligations",
            "LongTermDebtAndCapitalLeaseObligations",
            "LongTermDebt",
        ],
        "exclude": [
            "TextBlock", "Abstract", "Current", "Noncurrent", "Maturities",
            "Fair", "Unamortized",
        ],
        "min_fc": 100,
    },

    # ── Balance Sheet — Equity ───────────────────────────────────────────────

    "retained_earnings": {
        "include": ["RetainedEarningsAccumulatedDeficit"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "total_equity": {
        "include": [
            "StockholdersEquity",
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        ],
        "exclude": ["TextBlock", "Abstract", "Other", "Increase", "Decrease"],
        "min_fc": 200,
    },

    "total_liabilities_and_equity": {
        "include": ["LiabilitiesAndStockholdersEquity"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    # ── Cash Flow — Operating ────────────────────────────────────────────────

    "operating_cash_flow": {
        "include": ["NetCashProvidedByUsedInOperatingActivities"],
        "exclude": ["TextBlock", "Abstract", "ContinuingOperations"],
        "min_fc": 200,
    },

    "net_income_cf": {
        "include": ["NetIncomeLoss", "ProfitLoss"],
        "exclude": [
            "TextBlock", "Abstract", "Noncontrolling", "Attributable",
            "PerShare", "Available", "DisposalGroup",
        ],
        "min_fc": 200,
    },

    "depreciation_amortization_cf": {
        "include": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"],
        "exclude": ["TextBlock", "Abstract", "Accumulated", "Discontinued"],
        "min_fc": 200,
    },

    "stock_based_comp_cf": {
        "include": ["ShareBasedCompensation", "AllocatedShareBasedCompensation"],
        "exclude": ["TextBlock", "Abstract", "Award"],
        "min_fc": 100,
    },

    "deferred_income_tax_cf": {
        "include": ["DeferredIncomeTaxExpenseBenefit"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    # ── Cash Flow — Investing ────────────────────────────────────────────────

    "investing_cash_flow": {
        "include": ["NetCashProvidedByUsedInInvestingActivities"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 200,
    },

    "capex": {
        "include": [
            "PaymentsToAcquirePropertyPlantAndEquipment",
            "PaymentsToAcquireProductiveAssets",
            "PaymentsForCapitalImprovements",
        ],
        "exclude": ["TextBlock", "Abstract", "Capitalized", "Incurred"],
        "min_fc": 100,
    },

    "acquisitions": {
        "include": [
            "PaymentsToAcquireBusinessesNetOfCashAcquired",
            "BusinessAcquisitionCostOfAcquiredEntity",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "purchases_of_investments": {
        "include": [
            "PaymentsToAcquireAvailableForSaleSecurities",
            "PaymentsToAcquireInvestments",
            "PaymentsToAcquireMarketableSecurities",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "proceeds_from_investments": {
        "include": [
            "ProceedsFromSaleAndMaturityOfAvailableForSaleSecurities",
            "ProceedsFromSaleAndMaturityOfMarketableSecurities",
            "ProceedsFromMaturitiesPrepaymentsAndCallsOfAvailableForSaleSecurities",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    # ── Cash Flow — Financing ────────────────────────────────────────────────

    "financing_cash_flow": {
        "include": ["NetCashProvidedByUsedInFinancingActivities"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 200,
    },

    "stock_repurchases": {
        "include": [
            "PaymentsForRepurchaseOfCommonStock",
            "PaymentsToAcquireOrRedeemEntitysShares",
            "TreasuryStockValueAcquiredCostMethod",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },

    "dividends_paid": {
        "include": [
            "PaymentsOfDividends",
            "PaymentsOfDividendsCommonStock",
            "DividendsCommonStockCash",
        ],
        "exclude": ["TextBlock", "Abstract", "Minority", "Preferred"],
        "min_fc": 100,
    },

    "debt_proceeds": {
        "include": [
            "ProceedsFromIssuanceOfLongTermDebt",
            "ProceedsFromLongTermLinesOfCredit",
            "ProceedsFromBorrowings",
        ],
        "exclude": ["TextBlock", "Abstract", "ShortTerm", "Common", "Preferred"],
        "min_fc": 100,
    },

    "debt_repayments": {
        "include": [
            "RepaymentsOfLongTermDebt",
            "RepaymentsOfDebt",
            "RepaymentsOfLongTermLinesOfCredit",
        ],
        "exclude": ["TextBlock", "Abstract", "ShortTerm", "Common", "Preferred"],
        "min_fc": 100,
    },

    "stock_issuance_proceeds": {
        "include": ["ProceedsFromIssuanceOfCommonStock"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "tax_withholding_on_equity_awards": {
        "include": ["PaymentsRelatedToTaxWithholdingForShareBasedCompensation"],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 50,
    },

    "net_change_in_cash": {
        "include": [
            "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecrease",
            "IncreaseDecreaseInCashAndCashEquivalents",
            "CashAndCashEquivalentsPeriodIncreaseDecrease",
        ],
        "exclude": ["TextBlock", "Abstract"],
        "min_fc": 100,
    },
}
