"""
Auto-expansion concept patterns for IFRS fields.

All filer counts in the IFRS taxonomy are 0 (EDGAR does not track usage for 20-F filers),
so min_fc is always 0 here. Tags are discovered by name patterns alone.

IFRS naming conventions differ from US-GAAP:
  - British spelling: "Amortisation", "Recognised", "Organisation"
  - Finance Costs/Income (not Interest Expense/Income)
  - Borrowings (not Long-Term Debt)
  - ProfitLoss (not NetIncomeLoss)
  - CashFlowsFromUsedIn (not NetCashProvidedByUsedIn)
"""

CONCEPT_PATTERNS: dict[str, dict] = {

    # ── Income Statement ─────────────────────────────────────────────────────

    "revenue": {
        "include": ["Revenue", "RevenueFromContracts", "RevenueFromSale", "RevenueFromRenderingOf"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Disclosure",
            "Member", "Domain", "Axis", "TextBlock",
            "Cost", "Deferred", "Remain", "Acquir", "ProForma",
            "Disaggregat", "Insurance", "Interest", "Circulat",
            "Description", "Percentage", "Receipts", "Tax",
            "Cumulative", "CatchupAdjustments", "OfAcquiree", "OfCombined",
            "ContractLiability", "ContractAsset", "Recognised",
        ],
        "min_fc": 0,
    },

    "cost_of_revenue": {
        "include": ["CostOfSales", "CostOfMerchandiseSold", "CostOfRevenue"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Insurance"],
        "min_fc": 0,
    },

    "gross_profit": {
        "include": ["GrossProfit"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory"],
        "min_fc": 0,
    },

    "operating_income": {
        "include": [
            "ProfitLossFromOperatingActivities",
            "OperatingProfitLoss",
            "ProfitLossBeforeFinancingCostsAndIncomeTax",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Adjustments", "Share", "DisposalGroup",
        ],
        "min_fc": 0,
    },

    "interest_expense": {
        "include": [
            "FinanceCosts",
            "InterestExpenseOnBorrowings",
            "InterestExpense",
            "AdjustmentsForFinanceCosts",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Insurance", "Policy", "Description",
            "DefinedBenefit", "FairValue", "Deposits", "Banks",
            "LeaseLiabilit", "Bonds",
        ],
        "min_fc": 0,
    },

    "interest_income": {
        "include": [
            "FinanceIncome",
            "InterestIncome",
            "InterestRevenueCalculatedUsingEffectiveInterestMethod",
            "AdjustmentsForFinanceIncome",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Insurance", "Policy", "Description",
            "DefinedBenefit", "FairValue",
        ],
        "min_fc": 0,
    },

    "income_before_tax": {
        "include": [
            "ProfitLossBeforeTax",
            "ProfitLossFromContinuingOperationsBeforeTax",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "income_tax": {
        "include": [
            "IncomeTaxExpenseContinuingOperations",
            "CurrentAndDeferredTaxRelatingToProfitLoss",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "net_income": {
        "include": [
            "ProfitLossAttributableToOwnersOfParent",
            "ProfitLossAttributableToOrdinaryEquityHoldersOfParentEntity",
            "ProfitLoss",
            "ProfitLossFromContinuingOperations",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Noncontrolling", "Share", "PerShare", "Dilutive",
            "Insurance", "Regulatory", "OfAcquiree", "OfCombined",
            "RetainedEarnings", "Selling",
        ],
        "min_fc": 0,
    },

    "depreciation_amortization": {
        "include": [
            "DepreciationAndAmortisationExpense",
            "DepreciationAmortisationAndImpairmentLoss",
            "AdjustmentsForDepreciationAndAmortisationExpense",
            "AdjustmentsForDepreciationExpense",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Reversal", "Impairment", "BiologicalAssets", "Investment",
            "Method",
        ],
        "min_fc": 0,
    },

    "stock_based_compensation": {
        "include": [
            "SharebasedPaymentExpense",
            "AdjustmentsForSharebasedPayments",
            "ExpenseFromSharebasedPaymentTransactions",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "eps_basic": {
        "include": ["BasicEarningsLossPerShare", "EarningsLossPerShare"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Diluted", "Continuing", "Discontinued",
        ],
        "min_fc": 0,
    },

    "eps_diluted": {
        "include": ["DilutedEarningsLossPerShare"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "dividends_per_share": {
        "include": [
            "DividendsRecognisedAsDistributionsToOwnersPerShare",
            "DividendsPaidPerShare",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "shares_outstanding": {
        "include": ["WeightedAverageShares", "WeightedAverageNumberOfSharesOutstandingBasic"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "shares_diluted": {
        "include": [
            "WeightedAverageNumberOfDilutedSharesOutstanding",
            "AdjustedWeightedAverageShares",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    # ── Balance Sheet — Current Assets ──────────────────────────────────────

    "cash_and_equivalents": {
        "include": ["CashAndCashEquivalents", "CashAndBankBalances"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Restricted", "Period", "Increase", "Decrease", "Change",
        ],
        "min_fc": 0,
    },

    "accounts_receivable": {
        "include": [
            "TradeAndOtherCurrentReceivables",
            "TradeReceivables",
            "CurrentTradeReceivables",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member", "Allowance"],
        "min_fc": 0,
    },

    "inventory": {
        "include": ["Inventories"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "WriteDown", "Increase", "Decrease",
        ],
        "min_fc": 0,
    },

    "other_current_assets": {
        "include": ["OtherCurrentAssets", "OtherCurrentNonfinancialAssets"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "current_assets": {
        "include": ["CurrentAssets"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Other", "Trade", "Financial", "Biological", "Disposal",
        ],
        "min_fc": 0,
    },

    # ── Balance Sheet — Non-current Assets ──────────────────────────────────

    "property_plant_equipment_net": {
        "include": ["PropertyPlantAndEquipment"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Gross", "Accumulated", "Depreciation", "Useful", "Ratio",
            "RightofuseAssets",
        ],
        "min_fc": 0,
    },

    "goodwill": {
        "include": ["Goodwill"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Impairment", "Acquired", "Recognised", "Increase", "Decrease",
        ],
        "min_fc": 0,
    },

    "intangible_assets": {
        "include": ["IntangibleAssetsOtherThanGoodwill", "OtherIntangibleAssets"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Gross", "Accumulated",
        ],
        "min_fc": 0,
    },

    "deferred_tax_assets": {
        "include": ["DeferredTaxAssets"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "other_noncurrent_assets": {
        "include": ["OtherNoncurrentAssets", "OtherNoncurrentNonfinancialAssets"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Proceeds", "Purchase", "Gains", "Losses", "Disposal", "Additions",
        ],
        "min_fc": 0,
    },

    "noncurrent_assets": {
        "include": ["NoncurrentAssets"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Other", "Property", "Intangible", "Goodwill", "Deferred",
            "Right", "Investment",
        ],
        "min_fc": 0,
    },

    # total_assets intentionally omitted — "Assets" is the only valid tag in IFRS,
    # already covered by the curated map. Auto-expansion would add hundreds of
    # false positives (CurrentAssets, NoncurrentAssets, etc.).

    # ── Balance Sheet — Current Liabilities ─────────────────────────────────

    "accounts_payable": {
        "include": [
            "TradeAndOtherCurrentPayables",
            "TradePayables",
            "CurrentTradePayables",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "accrued_liabilities": {
        "include": [
            "CurrentAccruedExpensesAndOtherCurrentLiabilities",
            "OtherCurrentLiabilities",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "short_term_borrowings": {
        "include": [
            "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings",
            "ShorttermBorrowings",
            "CurrentPortionOfLongtermBorrowings",
            "CurrentBorrowings",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "deferred_revenue_current": {
        "include": ["ContractLiabilities", "CurrentContractLiabilities"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "other_current_liabilities": {
        "include": ["OtherCurrentLiabilities", "OtherShorttermProvisions"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "current_liabilities": {
        "include": ["CurrentLiabilities"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Other", "Trade", "Financial", "Disposal", "Biological",
        ],
        "min_fc": 0,
    },

    # ── Balance Sheet — Non-current Liabilities ──────────────────────────────

    "long_term_debt": {
        "include": [
            "NoncurrentPortionOfNoncurrentBorrowings",
            "LongtermBorrowings",
            "NoncurrentBorrowings",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Current", "Undiscounted", "FairValue", "ContractualMaturities",
            "Description", "InterestRate",
        ],
        "min_fc": 0,
    },

    "deferred_tax_liabilities": {
        "include": ["DeferredTaxLiabilities"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "other_noncurrent_liabilities": {
        "include": ["OtherNoncurrentLiabilities", "OtherLongtermProvisions"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "noncurrent_liabilities": {
        "include": ["NoncurrentLiabilities"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Other", "Trade", "Financial", "Deferred", "Insurance",
        ],
        "min_fc": 0,
    },

    # total_liabilities intentionally omitted — "Liabilities" is the only valid tag,
    # already in the curated map. Pattern would match hundreds of sub-liability tags.

    "total_debt": {
        "include": ["Borrowings", "BorrowingsByName"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "InterestRate", "Maturity", "Currency", "AdjustmentTo",
            "Undiscounted", "FairValue", "Description", "ContractualMaturities",
            "Recognised", "OfSubsidiary",
        ],
        "min_fc": 0,
    },

    # ── Balance Sheet — Equity ───────────────────────────────────────────────

    "retained_earnings": {
        "include": ["RetainedEarnings", "RetainedEarningsDeficit"],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Excluding", "ProfitLoss",
        ],
        "min_fc": 0,
    },

    "total_equity": {
        "include": [
            "EquityAttributableToOwnersOfParent",
            "Equity",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Other", "Increase", "Decrease", "Method", "AccountedFor",
            "Insurance", "Instrument",
        ],
        "min_fc": 0,
    },

    "total_liabilities_and_equity": {
        "include": ["EquityAndLiabilities"],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    # ── Cash Flow — Operating ────────────────────────────────────────────────

    "operating_cash_flow": {
        "include": [
            "CashFlowsFromUsedInOperatingActivities",
            "NetCashFlowsFromOperatingActivities",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "ContinuingOperations", "DiscontinuedOperations",
        ],
        "min_fc": 0,
    },

    "depreciation_amortization_cf": {
        "include": [
            "AdjustmentsForDepreciationAndAmortisationExpense",
            "AdjustmentsForDepreciationExpense",
            "DepreciationAndAmortisationExpense",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Reversal", "Impairment",
        ],
        "min_fc": 0,
    },

    "stock_based_comp_cf": {
        "include": [
            "AdjustmentsForSharebasedPayments",
            "SharebasedPaymentExpense",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    # ── Cash Flow — Investing ────────────────────────────────────────────────

    "investing_cash_flow": {
        "include": [
            "CashFlowsFromUsedInInvestingActivities",
            "NetCashFlowsFromInvestingActivities",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "ContinuingOperations", "DiscontinuedOperations",
        ],
        "min_fc": 0,
    },

    "capex": {
        "include": [
            "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
            "PurchaseOfPropertyPlantAndEquipment",
            "AcquisitionOfPropertyPlantAndEquipment",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "Intangible", "Other", "Investment",
        ],
        "min_fc": 0,
    },

    "acquisitions": {
        "include": [
            "AcquisitionsOfSubsidiariesNetOfCashAcquiredClassifiedAsInvestingActivities",
            "AcquisitionOfSubsidiariesNetOfCashAcquired",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    # ── Cash Flow — Financing ────────────────────────────────────────────────

    "financing_cash_flow": {
        "include": [
            "CashFlowsFromUsedInFinancingActivities",
            "NetCashFlowsFromFinancingActivities",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "ContinuingOperations", "DiscontinuedOperations",
        ],
        "min_fc": 0,
    },

    "dividends_paid": {
        "include": [
            "DividendsPaidClassifiedAsFinancingActivities",
            "DividendsPaidToOwnersOfParentClassifiedAsFinancingActivities",
            "DividendsPaid",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member", "Minority"],
        "min_fc": 0,
    },

    "debt_proceeds": {
        "include": [
            "ProceedsFromBorrowingsClassifiedAsFinancingActivities",
            "ProceedsFromNoncurrentBorrowings",
            "ProceedsFromBorrowings",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "debt_repayments": {
        "include": [
            "RepaymentsOfBorrowingsClassifiedAsFinancingActivities",
            "RepaymentsOfNoncurrentBorrowings",
            "RepaymentsOfBorrowings",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "stock_repurchases": {
        "include": [
            "PaymentsToAcquireOrRedeemEntitysShares",
            "PurchaseOfTreasuryShares",
            "RepurchaseOfTreasuryShares",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "stock_issuance_proceeds": {
        "include": [
            "ProceedsFromIssuingShares",
            "ProceedsFromIssuingOrdinaryShares",
        ],
        "exclude": ["Abstract", "LineItems", "Table", "Explanatory", "Member"],
        "min_fc": 0,
    },

    "net_change_in_cash": {
        "include": [
            "IncreaseDecreaseInCashAndCashEquivalents",
            "IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges",
        ],
        "exclude": [
            "Abstract", "LineItems", "Table", "Explanatory", "Member",
            "DiscontinuedOperations",
        ],
        "min_fc": 0,
    },
}
