"""
US-GAAP XBRL tag mapping — field name → ordered fallback list of XBRL tags.

Rules:
  - Tags are tried in order; first one with data wins per period_end.
  - The waterfall collects from ALL tags and merges timelines — so a company that
    used SalesRevenueNet pre-2018 and Revenues post-2018 gets a complete history.
  - Most general / cross-era tag first; ASC-606 specific tags before legacy tags.
  - All tags are in the us-gaap namespace unless noted.

Ordering principle: put the tag that is correct for the MOST companies FIRST.
  - `Revenues` covers both legacy and modern filers (CAT, MSFT, JNJ always used it).
  - `RevenueFromContractWithCustomerExcludingAssessedTax` only covers 2018+ ASC-606 filers.
  - Putting Revenues first means it wins for any period where both are filed.

Coverage: SEC 10-K filings, 2009 – present. Reliable from 2013.
"""

# ── Income Statement ──────────────────────────────────────────────────────────
# Duration tags (cover a period). Period length must be ≈12 months for annual data.

REVENUE = [
    # General tag — valid across ALL eras; most large-caps file this (CAT, MSFT, JNJ, etc.)
    "Revenues",
    # ASC 606 (2018+): revenue from contracts with customers
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    # Legacy pre-ASC-606 tags (pre-2018 filings — AAPL, AMZN, etc.)
    "SalesRevenueNet",
    "SalesRevenueGoodsNet",
    # Banks / financial firms
    "RevenuesNetOfInterestExpense",
    "InterestAndDividendIncomeOperating",
    # Other
    "NetRevenues",
    "Revenue",
]

COST_OF_REVENUE = [
    # Most companies post-2018
    "CostOfRevenue",
    "CostOfGoodsAndServicesSold",
    # Legacy
    "CostOfGoodsSold",
    "CostOfServices",
    # Excludes D&A (some companies report this way)
    "CostOfGoodsAndServiceExcludingDepreciationDepletionAndAmortization",
    # Industrial / manufacturing
    "DirectOperatingCosts",
    "CostOfSales",
]

GROSS_PROFIT = [
    # Direct tag — many companies don't tag this; use revenue - cogs as fallback
    "GrossProfit",
]

RESEARCH_AND_DEVELOPMENT = [
    "ResearchAndDevelopmentExpense",
    "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost",
]

SELLING_GENERAL_ADMINISTRATIVE = [
    "SellingGeneralAndAdministrativeExpense",
]

SELLING_AND_MARKETING = [
    "SellingAndMarketingExpense",
    "SellingExpense",
    "MarketingExpense",
]

GENERAL_AND_ADMINISTRATIVE = [
    "GeneralAndAdministrativeExpense",
    "AdministrativeExpense",
]

ADVERTISING_EXPENSE = [
    "AdvertisingExpense",
]

OPERATING_EXPENSES = [
    # Total opex below gross profit (use when individual line items missing)
    "OperatingExpenses",
]

OPERATING_INCOME = [
    # Most reliable P&L tag — always consolidated, never has COGS-gap problem
    "OperatingIncomeLoss",
    # Fallback
    "IncomeLossFromContinuingOperationsBeforeInterestExpenseInterestIncomeIncomeTaxesExtraordinaryItemsNoncontrollingInterestsNet",
]

NONOPERATING_INCOME = [
    "NonoperatingIncomeExpense",
    "OtherNonoperatingIncomeExpense",
]

INTEREST_EXPENSE = [
    "InterestExpense",
    "InterestAndDebtExpense",
    # Used by companies that classify interest as non-operating (e.g. Calumet, refiners)
    "InterestExpenseNonoperating",
    "InterestExpenseDebt",
]

INTEREST_INCOME = [
    "InterestIncomeOperating",
    "InvestmentIncomeInterest",
    "InterestAndInvestmentIncome",
]

INCOME_BEFORE_TAX = [
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
    "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",
]

INCOME_TAX = [
    "IncomeTaxExpenseBenefit",
]

NET_INCOME = [
    "NetIncomeLoss",
    "NetIncomeLossAvailableToCommonStockholdersBasic",
    # Includes NCI — subtract NetIncomeLossAttributableToNoncontrollingInterest if used
    "ProfitLoss",
    "IncomeLossFromContinuingOperations",
]

DEPRECIATION_AMORTIZATION = [
    # Usually tagged in cash flow statement (add-back), not income statement
    "DepreciationDepletionAndAmortization",
    "DepreciationAndAmortization",
    "Depreciation",
    "DepreciationAmortizationAndAccretionNet",
]

AMORTIZATION_OF_INTANGIBLES = [
    "AmortizationOfIntangibleAssets",
]

STOCK_BASED_COMPENSATION = [
    "AllocatedShareBasedCompensationExpense",
    "ShareBasedCompensation",
]

EPS_BASIC = [
    "EarningsPerShareBasic",
]

EPS_DILUTED = [
    "EarningsPerShareDiluted",
]

DIVIDENDS_PER_SHARE = [
    # Declared preferred over paid — consistent cross-company (timing differs by a quarter)
    "CommonStockDividendsPerShareDeclared",
    "CommonStockDividendsPerShareCashPaid",
]

SHARES_OUTSTANDING = [
    "CommonStockSharesOutstanding",
    "WeightedAverageNumberOfSharesOutstandingBasic",
]

SHARES_DILUTED = [
    "WeightedAverageNumberOfDilutedSharesOutstanding",
    "WeightedAverageNumberOfSharesOutstandingBasic",
]


# ── Balance Sheet — Current Assets ───────────────────────────────────────────
# Instant tags (point-in-time). Match on period end date only.

CASH_AND_EQUIVALENTS = [
    "CashAndCashEquivalentsAtCarryingValue",
    # Includes restricted cash — slightly overstates pure cash
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    "Cash",
]

SHORT_TERM_INVESTMENTS = [
    "ShortTermInvestments",
    "MarketableSecuritiesCurrent",
    "AvailableForSaleSecuritiesCurrent",
]

ACCOUNTS_RECEIVABLE = [
    "AccountsReceivableNetCurrent",
    "ReceivablesNetCurrent",
    "AccountsReceivableNet",
]

INVENTORY = [
    "InventoryNet",
    "Inventories",
]

OTHER_CURRENT_ASSETS = [
    "OtherAssetsCurrent",
    "PrepaidExpenseAndOtherAssetsCurrent",
]

CURRENT_ASSETS = [
    "AssetsCurrent",
]


# ── Balance Sheet — Non-current Assets ───────────────────────────────────────

PROPERTY_PLANT_EQUIPMENT_NET = [
    "PropertyPlantAndEquipmentNet",
    # ASC 842 (2019+): includes right-of-use assets for finance leases
    "PropertyPlantAndEquipmentAndFinanceLeaseRightOfUseAssetAfterAccumulatedDepreciationAndAmortization",
]

OPERATING_LEASE_ROU_ASSET = [
    # ASC 842 (2019+)
    "OperatingLeaseRightOfUseAsset",
]

GOODWILL = [
    "Goodwill",
]

INTANGIBLE_ASSETS = [
    "IntangibleAssetsNetExcludingGoodwill",
    "FiniteLivedIntangibleAssetsNet",
]

MARKETABLE_SECURITIES_NONCURRENT = [
    "MarketableSecuritiesNoncurrent",
    "LongTermInvestments",
]

DEFERRED_TAX_ASSETS = [
    "DeferredIncomeTaxAssetsNet",
    "DeferredTaxAssetsNet",
]

OTHER_NONCURRENT_ASSETS = [
    "OtherAssetsNoncurrent",
]

NONCURRENT_ASSETS = [
    "AssetsNoncurrent",
    "NoncurrentAssets",
]

TOTAL_ASSETS = [
    # Essentially always present — no fallback needed
    "Assets",
]


# ── Balance Sheet — Current Liabilities ──────────────────────────────────────

ACCOUNTS_PAYABLE = [
    "AccountsPayableCurrent",
    "AccountsPayable",
]

ACCRUED_LIABILITIES = [
    "EmployeeRelatedLiabilitiesCurrent",
    "AccruedLiabilitiesCurrent",
    "OtherAccruedLiabilitiesCurrent",
    "AccruedExpensesAndOtherCurrentLiabilities",
]

ACCRUED_INCOME_TAXES = [
    "AccruedIncomeTaxesCurrent",
    "TaxesPayableCurrent",
]

DEFERRED_REVENUE_CURRENT = [
    # ASC 606 (2018+)
    "ContractWithCustomerLiabilityCurrent",
    "DeferredRevenueCurrent",
]

COMMERCIAL_PAPER = [
    "CommercialPaper",
]

SHORT_TERM_BORROWINGS = [
    # Short-term debt and current portion of long-term debt
    "ShortTermBorrowings",
    "DebtCurrent",
    "NotesPayableCurrent",
]

LONG_TERM_DEBT_CURRENT = [
    "LongTermDebtCurrent",
    # Includes capital lease obligations — used by companies with significant lease financing
    "LongTermDebtAndCapitalLeaseObligationsCurrent",
    "LongTermNotesPayableCurrent",
]

OPERATING_LEASE_LIABILITY_CURRENT = [
    # ASC 842 (2019+)
    "OperatingLeaseLiabilityCurrent",
]

OTHER_CURRENT_LIABILITIES = [
    "OtherLiabilitiesCurrent",
]

CURRENT_LIABILITIES = [
    "LiabilitiesCurrent",
]


# ── Balance Sheet — Non-current Liabilities ───────────────────────────────────

LONG_TERM_DEBT = [
    # Non-current portion only
    "LongTermDebtNoncurrent",
    "LongTermDebt",
    "LongTermNotesPayable",
    "LongTermDebtAndCapitalLeaseObligations",
]

OPERATING_LEASE_LIABILITY_NONCURRENT = [
    # ASC 842 (2019+)
    "OperatingLeaseLiabilityNoncurrent",
]

FINANCE_LEASE_LIABILITY = [
    "FinanceLeaseLiabilityNoncurrent",
    "FinanceLeaseLiability",
]

DEFERRED_TAX_LIABILITIES = [
    "DeferredIncomeTaxLiabilitiesNet",
    "DeferredTaxLiabilitiesNet",
    "DeferredIncomeTaxLiabilities",
]

OTHER_NONCURRENT_LIABILITIES = [
    "OtherLiabilitiesNoncurrent",
]

NONCURRENT_LIABILITIES = [
    "LiabilitiesNoncurrent",
]

TOTAL_LIABILITIES = [
    "Liabilities",
]

TOTAL_DEBT = [
    # Direct combined tag — rarely filed; usually computed from ST + LT components
    "DebtLongtermAndShorttermCombinedAmount",
    # Total debt including current portion (CLMT, lease-heavy issuers)
    "DebtAndCapitalLeaseObligations",
    # Non-current only — less preferred, builder sums components as fallback
    "LongTermDebtAndCapitalLeaseObligations",
]


# ── Balance Sheet — Equity ────────────────────────────────────────────────────

RETAINED_EARNINGS = [
    "RetainedEarningsAccumulatedDeficit",
]

TOTAL_EQUITY = [
    # Preferred: includes noncontrolling interest → balance sheet identity holds
    "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
    # Fallback: parent shareholders only (most companies have no significant NCI)
    "StockholdersEquity",
]

TOTAL_LIABILITIES_AND_EQUITY = [
    "LiabilitiesAndStockholdersEquity",
]


# ── Cash Flow — Operating ─────────────────────────────────────────────────────
# Duration tags. Same 12-month period filter as income statement.

OPERATING_CASH_FLOW = [
    # Universally present for all 10-K filers
    "NetCashProvidedByUsedInOperatingActivities",
    "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
]

NET_INCOME_CF = [
    # Starting line of indirect cash flow statement
    "NetIncomeLoss",
    "ProfitLoss",
]

DEPRECIATION_AMORTIZATION_CF = [
    "DepreciationDepletionAndAmortization",
    "DepreciationAndAmortization",
]

STOCK_BASED_COMP_CF = [
    "ShareBasedCompensation",
    "AllocatedShareBasedCompensationExpense",
]

DEFERRED_INCOME_TAX_CF = [
    "DeferredIncomeTaxExpenseBenefit",
]


# ── Cash Flow — Investing ─────────────────────────────────────────────────────

INVESTING_CASH_FLOW = [
    "NetCashProvidedByUsedInInvestingActivities",
    "NetCashProvidedByUsedInInvestingActivitiesContinuingOperations",
]

CAPEX = [
    # Primary — essentially universal for all industrial/tech companies
    "PaymentsToAcquirePropertyPlantAndEquipment",
    # Accrued capex not yet paid (some companies tag this separately)
    "CapitalExpendituresIncurredButNotYetPaid",
    "PaymentsToAcquireProductiveAssets",
    "PaymentsForCapitalImprovements",
    "AcquisitionOfPropertyPlantAndEquipment",
]

ACQUISITIONS = [
    "PaymentsToAcquireBusinessesNetOfCashAcquired",
    "BusinessAcquisitionCostOfAcquiredEntityPurchasePrice",
]

PURCHASES_OF_INVESTMENTS = [
    "PaymentsToAcquireAvailableForSaleSecurities",
    "PaymentsToAcquireInvestments",
    "PaymentsToAcquireMarketableSecurities",
]

PROCEEDS_FROM_INVESTMENTS = [
    "ProceedsFromSaleAndMaturityOfAvailableForSaleSecurities",
    "ProceedsFromSaleAndMaturityOfMarketableSecurities",
    "ProceedsFromMaturitiesPrepaymentsAndCallsOfAvailableForSaleSecurities",
]


# ── Cash Flow — Financing ─────────────────────────────────────────────────────

FINANCING_CASH_FLOW = [
    "NetCashProvidedByUsedInFinancingActivities",
    "NetCashProvidedByUsedInFinancingActivitiesContinuingOperations",
]

STOCK_REPURCHASES = [
    "PaymentsForRepurchaseOfCommonStock",
    "PaymentsToAcquireOrRedeemEntitysShares",
]

DIVIDENDS_PAID = [
    "PaymentsOfDividends",
    "PaymentsOfDividendsCommonStock",
]

DEBT_PROCEEDS = [
    "ProceedsFromIssuanceOfLongTermDebt",
    "ProceedsFromLongTermLinesOfCredit",
    "ProceedsFromBorrowings",
]

DEBT_REPAYMENTS = [
    "RepaymentsOfLongTermDebt",
    "RepaymentsOfOtherLongTermDebt",
    # Revolving credit facility repayments (used by Calumet and other revolving-heavy issuers)
    "RepaymentsOfLongTermLinesOfCredit",
    "RepaymentsOfDebt",
]

STOCK_ISSUANCE_PROCEEDS = [
    "ProceedsFromIssuanceOfCommonStock",
]

TAX_WITHHOLDING_ON_EQUITY_AWARDS = [
    "PaymentsRelatedToTaxWithholdingForShareBasedCompensation",
]

NET_CHANGE_IN_CASH = [
    # Includes effect of exchange rate changes on cash
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsPeriodIncreaseDecreaseIncludingExchangeRateEffect",
    "IncreaseDecreaseInCashAndCashEquivalents",
    "CashAndCashEquivalentsPeriodIncreaseDecrease",
]

EFFECT_OF_EXCHANGE_RATE = [
    "EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    "EffectOfExchangeRateOnCashAndCashEquivalents",
    "EffectOfExchangeRateOnCashCashEquivalentsRestrictedCashAndRestrictedCashEquivalentsContinuingOperations",
]

ENDING_CASH = [
    # Cash flow statement's period-end cash (post-2018 tag includes restricted cash)
    "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    "CashAndCashEquivalentsAtCarryingValue",
]

# ── Additional balance-sheet current assets ───────────────────────────────────
PREPAID_EXPENSES = [
    "PrepaidExpenseAndOtherAssetsCurrent",
    "PrepaidExpenseCurrent",
]

RESTRICTED_CASH = [
    "RestrictedCashCurrent",
    "RestrictedCash",
    "RestrictedCashAndCashEquivalentsAtCarryingValue",
]

# ── Equity components ─────────────────────────────────────────────────────────
COMMON_STOCK = [
    "CommonStockValue",
]

PREFERRED_STOCK = [
    "PreferredStockValue",
]

ADDITIONAL_PAID_IN_CAPITAL = [
    "AdditionalPaidInCapital",
    "AdditionalPaidInCapitalCommonStock",
]

TREASURY_STOCK = [
    "TreasuryStockValue",
    "TreasuryStockCommonValue",
]

ACCUMULATED_OCI = [
    "AccumulatedOtherComprehensiveIncomeLossNetOfTax",
]

NON_CONTROLLING_INTEREST = [
    "MinorityInterest",
]

# ── Comprehensive income ──────────────────────────────────────────────────────
COMPREHENSIVE_INCOME = [
    "ComprehensiveIncomeNetOfTax",
]

OTHER_COMPREHENSIVE_INCOME = [
    "OtherComprehensiveIncomeLossNetOfTax",
]

NET_INCOME_TO_COMMON = [
    "NetIncomeLossAvailableToCommonStockholdersBasic",
]


# ── Master map: field name → tag list ────────────────────────────────────────
# Used by TaxonomyManager and edgar.py. Field names match model attributes.

MAP = {
    # Income Statement
    "revenue":                       REVENUE,
    "cost_of_revenue":               COST_OF_REVENUE,
    "gross_profit":                  GROSS_PROFIT,
    "research_and_development":      RESEARCH_AND_DEVELOPMENT,
    "selling_general_administrative": SELLING_GENERAL_ADMINISTRATIVE,
    "selling_and_marketing":         SELLING_AND_MARKETING,
    "general_and_administrative":    GENERAL_AND_ADMINISTRATIVE,
    "advertising_expense":           ADVERTISING_EXPENSE,
    "operating_expenses":            OPERATING_EXPENSES,
    "operating_income":              OPERATING_INCOME,
    "nonoperating_income":           NONOPERATING_INCOME,
    "interest_expense":              INTEREST_EXPENSE,
    "interest_income":               INTEREST_INCOME,
    "income_before_tax":             INCOME_BEFORE_TAX,
    "income_tax":                    INCOME_TAX,
    "net_income":                    NET_INCOME,
    "eps_basic":                     EPS_BASIC,
    "eps_diluted":                   EPS_DILUTED,
    "dividends_per_share":           DIVIDENDS_PER_SHARE,
    "shares_outstanding":            SHARES_OUTSTANDING,
    "shares_diluted":                SHARES_DILUTED,
    "depreciation_amortization":     DEPRECIATION_AMORTIZATION,
    "amortization_of_intangibles":   AMORTIZATION_OF_INTANGIBLES,
    "stock_based_compensation":      STOCK_BASED_COMPENSATION,
    # Balance Sheet — Assets
    "cash_and_equivalents":          CASH_AND_EQUIVALENTS,
    "short_term_investments":        SHORT_TERM_INVESTMENTS,
    "accounts_receivable":           ACCOUNTS_RECEIVABLE,
    "inventory":                     INVENTORY,
    "other_current_assets":          OTHER_CURRENT_ASSETS,
    "prepaid_expenses":              PREPAID_EXPENSES,
    "restricted_cash":               RESTRICTED_CASH,
    "current_assets":                CURRENT_ASSETS,
    "property_plant_equipment_net":  PROPERTY_PLANT_EQUIPMENT_NET,
    "operating_lease_rou_asset":     OPERATING_LEASE_ROU_ASSET,
    "goodwill":                      GOODWILL,
    "intangible_assets":             INTANGIBLE_ASSETS,
    "marketable_securities_noncurrent": MARKETABLE_SECURITIES_NONCURRENT,
    "deferred_tax_assets":           DEFERRED_TAX_ASSETS,
    "other_noncurrent_assets":       OTHER_NONCURRENT_ASSETS,
    "noncurrent_assets":             NONCURRENT_ASSETS,
    "total_assets":                  TOTAL_ASSETS,
    # Balance Sheet — Liabilities
    "accounts_payable":              ACCOUNTS_PAYABLE,
    "accrued_liabilities":           ACCRUED_LIABILITIES,
    "accrued_income_taxes":          ACCRUED_INCOME_TAXES,
    "deferred_revenue_current":      DEFERRED_REVENUE_CURRENT,
    "commercial_paper":              COMMERCIAL_PAPER,
    "short_term_borrowings":         SHORT_TERM_BORROWINGS,
    "long_term_debt_current":        LONG_TERM_DEBT_CURRENT,
    "operating_lease_liability_current": OPERATING_LEASE_LIABILITY_CURRENT,
    "other_current_liabilities":     OTHER_CURRENT_LIABILITIES,
    "current_liabilities":           CURRENT_LIABILITIES,
    "long_term_debt":                LONG_TERM_DEBT,
    "operating_lease_liability_noncurrent": OPERATING_LEASE_LIABILITY_NONCURRENT,
    "finance_lease_liability":       FINANCE_LEASE_LIABILITY,
    "deferred_tax_liabilities":      DEFERRED_TAX_LIABILITIES,
    "other_noncurrent_liabilities":  OTHER_NONCURRENT_LIABILITIES,
    "noncurrent_liabilities":        NONCURRENT_LIABILITIES,
    "total_liabilities":             TOTAL_LIABILITIES,
    "total_debt":                    TOTAL_DEBT,
    # Balance Sheet — Equity
    "retained_earnings":             RETAINED_EARNINGS,
    "common_stock":                  COMMON_STOCK,
    "preferred_stock":               PREFERRED_STOCK,
    "additional_paid_in_capital":    ADDITIONAL_PAID_IN_CAPITAL,
    "treasury_stock":                TREASURY_STOCK,
    "accumulated_other_comprehensive_income": ACCUMULATED_OCI,
    "non_controlling_interest":      NON_CONTROLLING_INTEREST,
    "total_equity":                  TOTAL_EQUITY,
    "total_liabilities_and_equity":  TOTAL_LIABILITIES_AND_EQUITY,
    # Income Statement — comprehensive income
    "comprehensive_income":          COMPREHENSIVE_INCOME,
    "other_comprehensive_income":    OTHER_COMPREHENSIVE_INCOME,
    "net_income_to_common":          NET_INCOME_TO_COMMON,
    # Cash Flow — Operating
    "operating_cash_flow":           OPERATING_CASH_FLOW,
    "net_income_cf":                 NET_INCOME_CF,
    "depreciation_amortization_cf":  DEPRECIATION_AMORTIZATION_CF,
    "stock_based_comp_cf":           STOCK_BASED_COMP_CF,
    "deferred_income_tax_cf":        DEFERRED_INCOME_TAX_CF,
    # Cash Flow — Investing
    "investing_cash_flow":           INVESTING_CASH_FLOW,
    "capex":                         CAPEX,
    "acquisitions":                  ACQUISITIONS,
    "purchases_of_investments":      PURCHASES_OF_INVESTMENTS,
    "proceeds_from_investments":     PROCEEDS_FROM_INVESTMENTS,
    # Cash Flow — Financing
    "financing_cash_flow":           FINANCING_CASH_FLOW,
    "stock_repurchases":             STOCK_REPURCHASES,
    "dividends_paid":                DIVIDENDS_PAID,
    "debt_proceeds":                 DEBT_PROCEEDS,
    "debt_repayments":               DEBT_REPAYMENTS,
    "stock_issuance_proceeds":       STOCK_ISSUANCE_PROCEEDS,
    "tax_withholding_on_equity_awards": TAX_WITHHOLDING_ON_EQUITY_AWARDS,
    "net_change_in_cash":            NET_CHANGE_IN_CASH,
    "effect_of_exchange_rate":       EFFECT_OF_EXCHANGE_RATE,
    "ending_cash":                   ENDING_CASH,
}


# ── Tag change log ────────────────────────────────────────────────────────────
# Documents WHY fallback chains are ordered the way they are.
# Reference only — the chains above do the actual work.

TAG_CHANGES = {
    "revenue": [
        {"tag": "SalesRevenueNet",         "until": "2017-12-31", "reason": "Deprecated by ASC 606"},
        {"tag": "SalesRevenueGoodsNet",    "until": "2017-12-31", "reason": "Deprecated by ASC 606"},
        {"tag": "RevenueFromContractWithCustomerExcludingAssessedTax",
                                           "from":  "2018-01-01", "reason": "Introduced by ASC 606"},
    ],
    "lease_assets": [
        {"tag": "OperatingLeaseRightOfUseAsset",
                                           "from":  "2019-01-01", "reason": "Introduced by ASC 842"},
    ],
    "deferred_revenue": [
        {"tag": "DeferredRevenueCurrent",  "until": "2017-12-31", "reason": "Replaced by ASC 606"},
        {"tag": "ContractWithCustomerLiabilityCurrent",
                                           "from":  "2018-01-01", "reason": "Introduced by ASC 606"},
    ],
}
