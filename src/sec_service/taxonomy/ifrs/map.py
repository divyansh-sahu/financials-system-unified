"""
IFRS XBRL tag mapping — field name → ordered fallback list of ifrs-full tags.

Rules:
  - Tags are tried in order; first one with data wins.
  - All tags are in the ifrs-full namespace (EDGAR stores under company_facts["ifrs-full"]).
  - Used exclusively for 20-F filers that report under IFRS Accounting Standards.
  - IFRS allows more presentation flexibility than US-GAAP — fallback chains are
    deliberately longer to catch the many ways companies label the same concept.

Coverage: EDGAR 20-F filings with ifrs-full namespace, 2016 – present.
Major filers: BP, Shell, AstraZeneca, GSK, Unilever, LVMH, SAP, Toyota, Sony.

IFRS vs US-GAAP naming conventions:
  - British spelling: "Amortisation" not "Amortization", "Recognised" not "Recognized"
  - Finance costs / Finance income instead of Interest expense / Interest income
  - Equity = Stockholders' Equity; Borrowings = Debt
  - ProfitLoss = Net income (inclusive); use ProfitLossAttributableToOwnersOfParent
    to exclude noncontrolling interest (preferred for EPS-consistent comparisons)
"""

# ── Income Statement ──────────────────────────────────────────────────────────
# Duration tags covering a ≈12-month period. Match on accession + period_end.

REVENUE = [
    # Primary: general revenue concept applicable to all industries
    "Revenue",
    # IFRS 15 (2018+): revenue from contracts with customers
    "RevenueFromContractsWithCustomers",
    # Disaggregation tags some companies use at the top-level
    "RevenueFromSaleOfGoods",
    "RevenueFromRenderingOfServices",
    "RoyaltyIncome",
]

COST_OF_REVENUE = [
    # Standard IFRS income-statement label
    "CostOfSales",
    # Some companies use the more verbose form
    "CostOfMerchandiseSold",
    # Energy/commodity companies (BP, Shell): inventories expensed during period
    "CostOfInventoriesRecognisedAsExpenseDuringPeriod",
]

GROSS_PROFIT = [
    "GrossProfit",
]

RESEARCH_AND_DEVELOPMENT = [
    "ResearchAndDevelopmentExpense",
]

SELLING_GENERAL_ADMINISTRATIVE = [
    "SellingGeneralAndAdministrativeExpense",
    # Broken-out variants used by some filers
    "SalesExpense",
    "AdministrativeExpense",
    # BP, Shell: distribution + admin combined
    "DistributionAndAdministrativeExpense",
]

DISTRIBUTION_COSTS = [
    # IFRS uses "distribution costs" as a common P&L line (≈ selling expense in US-GAAP)
    "DistributionCosts",
]

OPERATING_INCOME = [
    # IFRS 2023+ introduced this as a required line item (IFRS 18 effective 2027)
    "ProfitLossFromOperatingActivities",
    # Some filers use the older non-standard subtotal
    "OperatingProfitLoss",
    # Includes share of associate profits
    "ProfitLossBeforeFinancingCostsAndIncomeTax",
]

INTEREST_EXPENSE = [
    # Standard IFRS label for interest and financing costs
    "FinanceCosts",
    "InterestExpense",
    "InterestExpenseOnBorrowings",
    "FinanceCostsRecognisedInProfitOrLoss",
]

INTEREST_INCOME = [
    "FinanceIncome",
    "InterestIncome",
    "InterestRevenueCalculatedUsingEffectiveInterestMethod",
    "FinanceIncomeRecognisedInProfitOrLoss",
]

INCOME_BEFORE_TAX = [
    "ProfitLossBeforeTax",
    "ProfitLossFromContinuingOperationsBeforeTax",
]

INCOME_TAX = [
    "IncomeTaxExpenseContinuingOperations",
    "CurrentAndDeferredTaxRelatingToProfitLossFromContinuingOperations",
]

NET_INCOME = [
    # Preferred: excludes noncontrolling interest (NCI) → most comparable to US-GAAP NetIncomeLoss
    "ProfitLossAttributableToOwnersOfParent",
    # Explicit EPS-consistent tag (IAS 33)
    "ProfitLossAttributableToOrdinaryEquityHoldersOfParentEntity",
    # Includes NCI — overstates if there is a significant minority stake
    "ProfitLoss",
    "ProfitLossFromContinuingOperations",
]

EPS_BASIC = [
    "BasicEarningsLossPerShare",
    "EarningsLossPerShare",
]

EPS_DILUTED = [
    # Many IFRS filers (especially UK-listed) do not separately tag this;
    # expect null for companies like BP where the XBRL filing omits it
    "DilutedEarningsLossPerShare",
    "DilutedEarningsLossPerShareFromContinuingOperations",
]

DIVIDENDS_PER_SHARE = [
    "DividendsRecognisedAsDistributionsToOwnersPerShare",
    "DividendsPaidPerShare",
    "DividendsPaidOrdinarySharesPerShare",
    "DividendsPerShare",
]

SHARES_OUTSTANDING = [
    "WeightedAverageShares",
    "WeightedAverageNumberOfSharesOutstandingBasic",
]

SHARES_DILUTED = [
    "WeightedAverageNumberOfDilutedSharesOutstanding",
    "AdjustedWeightedAverageShares",
]

DEPRECIATION_AMORTIZATION = [
    # Most common IFRS cash-flow add-back label
    "DepreciationAndAmortisationExpense",
    # Includes impairment reversals (wider concept)
    "DepreciationAmortisationAndImpairmentLossReversalOfImpairmentLossRecognisedInProfitOrLoss",
    # Tagged in cash flow (indirect method)
    "AdjustmentsForDepreciationAndAmortisationExpense",
    "AdjustmentsForDepreciationExpense",
]

STOCK_BASED_COMPENSATION = [
    "SharebasedPaymentExpense",
    "AdjustmentsForSharebasedPayments",
    "ExpenseFromSharebasedPaymentTransactionsWithEmployees",
]


# ── Balance Sheet — Current Assets ───────────────────────────────────────────
# Instant tags (point-in-time). Match on period_end date only.

CASH_AND_EQUIVALENTS = [
    "CashAndCashEquivalents",
    # Some filers combine cash, equivalents, and short-term deposits
    "CashAndBankBalancesAtCentralBanks",
]

SHORT_TERM_INVESTMENTS = [
    "CurrentFinancialAssets",
    "CurrentFinancialAssetsAtFairValueThroughProfitOrLoss",
]

ACCOUNTS_RECEIVABLE = [
    # IFRS: trade receivables are usually presented net of loss allowance
    "TradeAndOtherCurrentReceivables",
    "TradeReceivables",
    "CurrentTradeReceivables",
]

INVENTORY = [
    "Inventories",
]

OTHER_CURRENT_ASSETS = [
    "OtherCurrentAssets",
    "OtherCurrentNonfinancialAssets",
    # BP: receivables not in trade receivables
    "OtherCurrentReceivables",
    "CurrentPrepayments",
    "CurrentDerivativeFinancialAssets",
]

CURRENT_ASSETS = [
    "CurrentAssets",
]


# ── Balance Sheet — Non-current Assets ───────────────────────────────────────

PROPERTY_PLANT_EQUIPMENT_NET = [
    "PropertyPlantAndEquipment",
    "PropertyPlantAndEquipmentNet",
]

RIGHT_OF_USE_ASSETS = [
    # IFRS 16 (2019+): single ROU asset for all lease types
    "RightofuseAssets",
    "PropertyPlantAndEquipmentRightofuseAssets",
]

GOODWILL = [
    "Goodwill",
]

INTANGIBLE_ASSETS = [
    "IntangibleAssetsOtherThanGoodwill",
    "OtherIntangibleAssets",
]

INVESTMENTS_IN_ASSOCIATES = [
    "InvestmentsAccountedForUsingEquityMethod",
    "InvestmentsInSubsidiariesJointVenturesAndAssociates",
]

OTHER_NONCURRENT_ASSETS = [
    "OtherNoncurrentAssets",
    "OtherNoncurrentNonfinancialAssets",
    # BP: noncurrent receivables not in trade receivables
    "NoncurrentReceivables",
    "OtherNoncurrentReceivables",
    "NoncurrentPrepayments",
]

DEFERRED_TAX_ASSETS = [
    "DeferredTaxAssets",
]

NONCURRENT_ASSETS = [
    "NoncurrentAssets",
]

TOTAL_ASSETS = [
    "Assets",
]


# ── Balance Sheet — Current Liabilities ──────────────────────────────────────

ACCOUNTS_PAYABLE = [
    "TradeAndOtherCurrentPayables",
    "TradePayables",
    "CurrentTradePayables",
]

ACCRUED_LIABILITIES = [
    "CurrentAccruedExpensesAndOtherCurrentLiabilities",
    "OtherCurrentLiabilities",
    # BP, UK filers: accruals separately tagged
    "AccrualsClassifiedAsCurrent",
    "AccruedExpensesAndOtherCurrentLiabilities",
]

SHORT_TERM_BORROWINGS = [
    "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings",
    "ShorttermBorrowings",
    "CurrentPortionOfLongtermBorrowings",
    "CurrentBorrowings",
]

LEASE_LIABILITY_CURRENT = [
    # IFRS 16: single lease liability line (no separation of finance vs operating as in ASC 842)
    "CurrentLeaseLiabilities",
    "ShorttermLeaseLiabilities",
]

DEFERRED_REVENUE_CURRENT = [
    "ContractLiabilities",
    "CurrentContractLiabilities",
]

OTHER_CURRENT_LIABILITIES = [
    "OtherCurrentLiabilities",
    "OtherShorttermProvisions",
    # BP: payables not in trade payables
    "OtherCurrentPayables",
    "CurrentProvisions",
]

CURRENT_LIABILITIES = [
    "CurrentLiabilities",
]


# ── Balance Sheet — Non-current Liabilities ───────────────────────────────────

LONG_TERM_DEBT = [
    "NoncurrentPortionOfNoncurrentBorrowings",
    "LongtermBorrowings",
    "NoncurrentBorrowings",
    "NoncurrentPortionOfOtherNoncurrentBorrowings",
]

LEASE_LIABILITY_NONCURRENT = [
    # IFRS 16
    "NoncurrentLeaseLiabilities",
    "LongtermLeaseLiabilities",
]

DEFERRED_TAX_LIABILITIES = [
    "DeferredTaxLiabilities",
]

OTHER_NONCURRENT_LIABILITIES = [
    "OtherNoncurrentLiabilities",
    "OtherLongtermProvisions",
    # BP: noncurrent provisions (decommissioning, environmental, pensions)
    "NoncurrentProvisions",
    "NoncurrentPayables",
]

NONCURRENT_LIABILITIES = [
    "NoncurrentLiabilities",
]

TOTAL_LIABILITIES = [
    "Liabilities",
]

TOTAL_DEBT = [
    # Combined borrowings across current and non-current
    "Borrowings",
    "BorrowingsByName",
]


# ── Balance Sheet — Equity ────────────────────────────────────────────────────

RETAINED_EARNINGS = [
    "RetainedEarnings",
    "RetainedEarningsDeficit",
]

TOTAL_EQUITY = [
    # Total equity including NCI (makes BS balance: A = L + E)
    "Equity",
    # Fallback: parent-only when Equity not tagged
    "EquityAttributableToOwnersOfParent",
]

TOTAL_LIABILITIES_AND_EQUITY = [
    "EquityAndLiabilities",
    # Fallback: total assets = total liabilities + equity (balance sheet identity)
    "Assets",
]


# ── Cash Flow — Operating ─────────────────────────────────────────────────────
# Duration tags. Period filter same as income statement (≈12 months).

OPERATING_CASH_FLOW = [
    "CashFlowsFromUsedInOperatingActivities",
    "NetCashFlowsFromOperatingActivities",
]

DEPRECIATION_AMORTIZATION_CF = [
    "AdjustmentsForDepreciationAndAmortisationExpense",
    "DepreciationAndAmortisationExpense",
    "AdjustmentsForDepreciationExpense",
]

STOCK_BASED_COMP_CF = [
    "AdjustmentsForSharebasedPayments",
    "SharebasedPaymentExpense",
]

CHANGE_IN_WORKING_CAPITAL_CF = [
    "IncreaseDecreaseInWorkingCapital",
]


# ── Cash Flow — Investing ─────────────────────────────────────────────────────

INVESTING_CASH_FLOW = [
    "CashFlowsFromUsedInInvestingActivities",
    "NetCashFlowsFromInvestingActivities",
]

CAPEX = [
    # Most specific: PP&E only
    "PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
    "PurchaseOfPropertyPlantAndEquipment",
    # Some companies group PP&E + intangibles + investment property into one tag
    "PurchaseOfPropertyPlantAndEquipmentIntangibleAssetsOtherThanGoodwillInvestmentPropertyAndOtherNoncurrentAssets",
    # Widest fallback: all additions to noncurrent assets
    "AdditionsToNoncurrentAssets",
    "AcquisitionOfPropertyPlantAndEquipment",
]

ACQUISITIONS = [
    "CashFlowsFromLosingControlOfSubsidiariesOrOtherBusinessesClassifiedAsInvestingActivities",
    "AcquisitionsOfSubsidiariesNetOfCashAcquiredClassifiedAsInvestingActivities",
    "AcquisitionOfSubsidiariesNetOfCashAcquired",
]

PROCEEDS_FROM_DISPOSALS = [
    "ProceedsFromDisposalsOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",
    "ProceedsFromDisposalOfPropertyPlantAndEquipment",
    "ProceedsFromSalesOfAssets",
]


# ── Cash Flow — Financing ─────────────────────────────────────────────────────

FINANCING_CASH_FLOW = [
    "CashFlowsFromUsedInFinancingActivities",
    "NetCashFlowsFromFinancingActivities",
]

DIVIDENDS_PAID = [
    "DividendsPaidClassifiedAsFinancingActivities",
    "DividendsPaid",
    "DividendsPaidToOwnersOfParentClassifiedAsFinancingActivities",
]

DEBT_PROCEEDS = [
    "ProceedsFromBorrowingsClassifiedAsFinancingActivities",
    "ProceedsFromIssuanceOfBonds",
    "ProceedsFromBorrowings",
    # BP: noncurrent-specific borrowings tag
    "ProceedsFromNoncurrentBorrowings",
    "ProceedsFromIssuanceOfBondsNotesAndDebentures",
]

DEBT_REPAYMENTS = [
    "RepaymentsOfBorrowingsClassifiedAsFinancingActivities",
    "RepaymentsOfBorrowings",
    "RepaymentsOfDebt",
    # BP: noncurrent-specific repayment tag
    "RepaymentsOfNoncurrentBorrowings",
    "RepaymentsOfCurrentBorrowings",
]

LEASE_PAYMENTS_CF = [
    # IFRS 16: principal repayments of lease liabilities (in financing)
    "RepaymentOfLeaseLiabilitiesClassifiedAsFinancingActivities",
    "PaymentsForLeaseLiabilities",
]

SHARE_REPURCHASES = [
    "PaymentsToAcquireOrRedeemEntitysShares",
    "PurchaseOfTreasuryShares",
    "RepurchaseOfTreasuryShares",
]

SHARE_ISSUANCE_PROCEEDS = [
    "ProceedsFromIssuingShares",
    "ProceedsFromIssuingOrdinaryShares",
    # BP: proceeds from other equity instruments (e.g. hybrid/perpetual)
    "ProceedsFromIssuingOtherEquityInstruments",
]

NET_CHANGE_IN_CASH = [
    "IncreaseDecreaseInCashAndCashEquivalents",
    "IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges",
    "IncreaseDecreaseInCashAndCashEquivalentsDiscontinuedOperations",
]


# ── Fields present in GAAP output model but needing IFRS equivalents ─────────
# IFRS taxonomy uses different terminology for several concepts. These lists
# map every config field that was absent from the main IFRS sections above.

ACCRUED_INCOME_TAXES = [
    # Current tax payable (income taxes accrued but not yet paid)
    "CurrentTaxLiabilitiesCurrent",
    "CurrentTaxLiabilitiesNoncurrent",
    "CurrentTaxPayables",
]

ADVERTISING_EXPENSE = [
    # Rare in IFRS — most filers aggregate into SG&A or operating costs
    "AdvertisingExpense",
    "AdvertisingAndMarketingExpense",
]

AMORTIZATION_OF_INTANGIBLES = [
    "AmortisationIntangibleAssetsOtherThanGoodwill",
    "AmortisationOfIntangibleAssets",
    # CF indirect method add-back (some companies only tag the CF version)
    "AdjustmentsForAmortisationExpense",
]

COMMERCIAL_PAPER = [
    # Not common in IFRS filings; few companies separately tag this
    "CommercialPaperIssued",
    "CurrentBorrowingsRepayableOnDemand",
]

DEFERRED_INCOME_TAX_CF = [
    # Deferred tax adjustment in the indirect-method cash flow statement
    "AdjustmentsForDeferredTaxExpense",
    "DeferredTaxExpenseIncomeRecognisedInProfitOrLoss",
    "AdjustmentsForDeferredTaxOfPriorPeriods",
]

FINANCE_LEASE_LIABILITY = [
    # IFRS 16 (2019+): single lease liability — no separation of finance vs. operating
    # Use total LeaseLiabilities as the closest equivalent to US-GAAP finance lease liability
    "LeaseLiabilities",
    "GrossLeaseLiabilities",
]

GENERAL_AND_ADMINISTRATIVE = [
    "AdministrativeExpense",
    "GeneralAndAdministrativeExpense",
    "ManagementAndAdministrationExpense",
]

LONG_TERM_DEBT_CURRENT = [
    "CurrentPortionOfNoncurrentBorrowings",
    "CurrentPortionOfLongtermBorrowings",
    # BP: combined current borrowings + current portion of noncurrent borrowings
    "CurrentBorrowingsAndCurrentPortionOfNoncurrentBorrowings",
]

MARKETABLE_SECURITIES_NONCURRENT = [
    "OtherNoncurrentFinancialAssets",
    "NoncurrentFinancialAssets",
    "NoncurrentFinancialAssetsMeasuredAtFairValueThroughProfitOrLoss",
    "AvailableForSaleFinancialAssets",
]

NET_INCOME_CF = [
    # Starting line of the indirect cash flow statement (includes NCI)
    "ProfitLoss",
    "ProfitLossFromContinuingOperations",
    "ProfitLossAttributableToOwnersOfParent",
]

NONOPERATING_INCOME = [
    "OtherIncome",
    "OtherOperatingIncome",
    "OtherGainsLosses",
    # Equity-method income from associates/JVs (often the main non-op item for IFRS cos)
    "ShareOfProfitLossOfAssociatesAndJointVenturesAccountedForUsingEquityMethod",
    "ShareOfProfitLossOfAssociatesAccountedForUsingEquityMethod",
]

OPERATING_EXPENSES = [
    # IFRS filers using function-of-expense presentation
    "OperatingExpense",
    "SellingGeneralAndAdministrativeExpense",
    "CostOfSalesAndOperatingExpenses",
]

OPERATING_LEASE_LIABILITY_CURRENT = [
    # IFRS 16: no operating/finance split — use total current lease liabilities
    "CurrentLeaseLiabilities",
    "ShorttermLeaseLiabilities",
]

OPERATING_LEASE_LIABILITY_NONCURRENT = [
    "NoncurrentLeaseLiabilities",
    "LongtermLeaseLiabilities",
]

OPERATING_LEASE_ROU_ASSET = [
    # IFRS 16: single right-of-use asset (not split by lease type)
    "RightofuseAssets",
    "PropertyPlantAndEquipmentRightofuseAssets",
]

PROCEEDS_FROM_INVESTMENTS = [
    "ProceedsFromSaleOfFinancialInstrumentsClassifiedAsInvestingActivities",
    "ProceedsFromSaleOfFinancialInstruments",
    "CashReceiptsFromRepaymentOfAdvancesAndLoansMadeToOtherPartiesClassifiedAsInvestingActivities",
    "CashReceiptsFromRepaymentOfAdvancesAndLoansToOtherParties",
]

PURCHASES_OF_INVESTMENTS = [
    "PaymentsForPurchaseOfFinancialInstrumentsClassifiedAsInvestingActivities",
    "PaymentsForPurchaseOfFinancialInstruments",
    "PurchaseOfInterestsInJointVentures",
    "PurchaseOfInterestsInAssociates",
    "OtherCashPaymentsToAcquireInterestsInJointVenturesClassifiedAsInvestingActivities",
]

SELLING_AND_MARKETING = [
    "SellingExpense",
    "SalesExpense",
    "DistributionCosts",
    "SellingAndDistributionExpense",
    "MarketingExpense",
]

TAX_WITHHOLDING_ON_EQUITY_AWARDS = [
    # IFRS equivalent: payments relating to share-based settlement / net settlement
    "PaymentsRelatingToSharebasedPaymentArrangements",
    "PaymentsOfOtherEquityInstruments",
]


# ── Canonical-coverage fields (added to match gaap/map.py additions) ──────────
# IFRS equivalents of the extra GAAP fields. preferred_stock and
# accumulated_other_comprehensive_income are intentionally omitted — IFRS has no
# single tag for them (AOCI is fragmented across many reserve accounts).

COMPREHENSIVE_INCOME = ["ComprehensiveIncome"]
OTHER_COMPREHENSIVE_INCOME = ["OtherComprehensiveIncome"]
NET_INCOME_TO_COMMON = ["ProfitLossAttributableToOwnersOfParent"]
PREPAID_EXPENSES = [
    "CurrentPrepaymentsAndCurrentAccruedIncomeOtherThanCurrentContractAssets",
    "Prepayments",
]
RESTRICTED_CASH = ["CurrentRestrictedCashAndCashEquivalents", "RestrictedCashAndCashEquivalents"]
COMMON_STOCK = ["IssuedCapital", "IssuedCapitalOrdinaryShares"]   # IFRS issued/share capital
ADDITIONAL_PAID_IN_CAPITAL = ["SharePremium"]
TREASURY_STOCK = ["TreasuryShares"]
NON_CONTROLLING_INTEREST = ["NoncontrollingInterests"]
EFFECT_OF_EXCHANGE_RATE = ["EffectOfExchangeRateChangesOnCashAndCashEquivalents"]
ENDING_CASH = ["CashAndCashEquivalents"]


# ── Master map: field name → tag list ────────────────────────────────────────
# Field names are identical to gaap/map.py MAP keys so the same field logic
# in edgar.py works for both standards.

MAP = {
    # Income Statement
    "revenue":                        REVENUE,
    "cost_of_revenue":                COST_OF_REVENUE,
    "gross_profit":                   GROSS_PROFIT,
    "research_and_development":       RESEARCH_AND_DEVELOPMENT,
    "selling_general_administrative": SELLING_GENERAL_ADMINISTRATIVE,
    "distribution_costs":             DISTRIBUTION_COSTS,
    "operating_income":               OPERATING_INCOME,
    "interest_expense":               INTEREST_EXPENSE,
    "interest_income":                INTEREST_INCOME,
    "income_before_tax":              INCOME_BEFORE_TAX,
    "income_tax":                     INCOME_TAX,
    "net_income":                     NET_INCOME,
    "eps_basic":                      EPS_BASIC,
    "eps_diluted":                    EPS_DILUTED,
    "dividends_per_share":            DIVIDENDS_PER_SHARE,
    "shares_outstanding":             SHARES_OUTSTANDING,
    "shares_diluted":                 SHARES_DILUTED,
    "depreciation_amortization":      DEPRECIATION_AMORTIZATION,
    "stock_based_compensation":       STOCK_BASED_COMPENSATION,
    # Balance Sheet — Assets
    "cash_and_equivalents":           CASH_AND_EQUIVALENTS,
    "short_term_investments":         SHORT_TERM_INVESTMENTS,
    "accounts_receivable":            ACCOUNTS_RECEIVABLE,
    "inventory":                      INVENTORY,
    "other_current_assets":           OTHER_CURRENT_ASSETS,
    "current_assets":                 CURRENT_ASSETS,
    "property_plant_equipment_net":   PROPERTY_PLANT_EQUIPMENT_NET,
    "operating_lease_rou_asset":       OPERATING_LEASE_ROU_ASSET,
    "goodwill":                       GOODWILL,
    "intangible_assets":              INTANGIBLE_ASSETS,
    "investments_in_associates":      INVESTMENTS_IN_ASSOCIATES,
    "deferred_tax_assets":            DEFERRED_TAX_ASSETS,
    "other_noncurrent_assets":        OTHER_NONCURRENT_ASSETS,
    "noncurrent_assets":              NONCURRENT_ASSETS,
    "total_assets":                   TOTAL_ASSETS,
    # Balance Sheet — Liabilities
    "accounts_payable":               ACCOUNTS_PAYABLE,
    "accrued_liabilities":            ACCRUED_LIABILITIES,
    "short_term_borrowings":          SHORT_TERM_BORROWINGS,
    "lease_liability_current":        LEASE_LIABILITY_CURRENT,
    "operating_lease_liability_current": OPERATING_LEASE_LIABILITY_CURRENT,
    "deferred_revenue_current":       DEFERRED_REVENUE_CURRENT,
    "other_current_liabilities":      OTHER_CURRENT_LIABILITIES,
    "current_liabilities":            CURRENT_LIABILITIES,
    "long_term_debt":                 LONG_TERM_DEBT,
    "lease_liability_noncurrent":     LEASE_LIABILITY_NONCURRENT,
    "operating_lease_liability_noncurrent": OPERATING_LEASE_LIABILITY_NONCURRENT,
    "deferred_tax_liabilities":       DEFERRED_TAX_LIABILITIES,
    "other_noncurrent_liabilities":   OTHER_NONCURRENT_LIABILITIES,
    "noncurrent_liabilities":         NONCURRENT_LIABILITIES,
    "total_liabilities":              TOTAL_LIABILITIES,
    "total_debt":                     TOTAL_DEBT,
    # Balance Sheet — Equity
    "retained_earnings":              RETAINED_EARNINGS,
    "total_equity":                   TOTAL_EQUITY,
    "total_liabilities_and_equity":   TOTAL_LIABILITIES_AND_EQUITY,
    # Cash Flow — Operating
    "operating_cash_flow":            OPERATING_CASH_FLOW,
    "depreciation_amortization_cf":   DEPRECIATION_AMORTIZATION_CF,
    "stock_based_comp_cf":            STOCK_BASED_COMP_CF,
    "change_in_working_capital_cf":   CHANGE_IN_WORKING_CAPITAL_CF,
    # Cash Flow — Investing
    "investing_cash_flow":            INVESTING_CASH_FLOW,
    "capex":                          CAPEX,
    "acquisitions":                   ACQUISITIONS,
    "proceeds_from_disposals":        PROCEEDS_FROM_DISPOSALS,
    # Cash Flow — Financing
    "financing_cash_flow":            FINANCING_CASH_FLOW,
    "dividends_paid":                 DIVIDENDS_PAID,
    "debt_proceeds":                  DEBT_PROCEEDS,
    "debt_repayments":                DEBT_REPAYMENTS,
    "lease_payments_cf":              LEASE_PAYMENTS_CF,
    "stock_repurchases":              SHARE_REPURCHASES,
    "stock_issuance_proceeds":        SHARE_ISSUANCE_PROCEEDS,
    "net_change_in_cash":             NET_CHANGE_IN_CASH,
    # ── GAAP-equivalent fields with IFRS tag mappings ─────────────────────────
    "accrued_income_taxes":           ACCRUED_INCOME_TAXES,
    "advertising_expense":            ADVERTISING_EXPENSE,
    "amortization_of_intangibles":    AMORTIZATION_OF_INTANGIBLES,
    "commercial_paper":               COMMERCIAL_PAPER,
    "deferred_income_tax_cf":         DEFERRED_INCOME_TAX_CF,
    "finance_lease_liability":        FINANCE_LEASE_LIABILITY,
    "general_and_administrative":     GENERAL_AND_ADMINISTRATIVE,
    "long_term_debt_current":         LONG_TERM_DEBT_CURRENT,
    "marketable_securities_noncurrent": MARKETABLE_SECURITIES_NONCURRENT,
    "net_income_cf":                  NET_INCOME_CF,
    "nonoperating_income":            NONOPERATING_INCOME,
    "operating_expenses":             OPERATING_EXPENSES,
    "proceeds_from_investments":      PROCEEDS_FROM_INVESTMENTS,
    "purchases_of_investments":       PURCHASES_OF_INVESTMENTS,
    "selling_and_marketing":          SELLING_AND_MARKETING,
    "tax_withholding_on_equity_awards": TAX_WITHHOLDING_ON_EQUITY_AWARDS,
    # Canonical-coverage additions (IFRS equivalents)
    "comprehensive_income":           COMPREHENSIVE_INCOME,
    "other_comprehensive_income":     OTHER_COMPREHENSIVE_INCOME,
    "net_income_to_common":           NET_INCOME_TO_COMMON,
    "prepaid_expenses":               PREPAID_EXPENSES,
    "restricted_cash":                RESTRICTED_CASH,
    "common_stock":                   COMMON_STOCK,
    "additional_paid_in_capital":     ADDITIONAL_PAID_IN_CAPITAL,
    "treasury_stock":                 TREASURY_STOCK,
    "non_controlling_interest":       NON_CONTROLLING_INTEREST,
    "effect_of_exchange_rate":        EFFECT_OF_EXCHANGE_RATE,
    "ending_cash":                    ENDING_CASH,
}


# ── Key differences from US-GAAP ─────────────────────────────────────────────
# For reference — not used in code.

IFRS_VS_GAAP_NOTES = {
    "leases": (
        "IFRS 16 (2019+): single ROU asset + lease liability (no operating/finance split on balance sheet). "
        "US-GAAP ASC 842: split into operating and finance leases with separate tags."
    ),
    "revenue": (
        "IFRS 15 introduced same as ASC 606 in 2018. "
        "Primary tag Revenue is stable; RevenueFromContractsWithCustomers added post-2018."
    ),
    "net_income_nci": (
        "ProfitLoss includes NCI. Always use ProfitLossAttributableToOwnersOfParent "
        "for parent-only net income comparable to US-GAAP NetIncomeLoss."
    ),
    "interest": (
        "IFRS: interest paid can be classified as operating or financing (policy choice). "
        "Many companies include it in operating; the cash flow tags reflect this ambiguity."
    ),
    "eps_diluted": (
        "Many UK/European 20-F filers do not separately XBRL-tag diluted EPS. "
        "Expect null for companies like BP, Shell — this is a filing gap, not a data error."
    ),
}
