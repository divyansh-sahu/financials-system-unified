"""
UK taxonomy tag maps for Companies House iXBRL filings.

Covers three accounting standards — all use the same 78 output field names:
  FRS-102  — FRC Core DPL     (prefix stripped: core:Turnover → Turnover)
  UK-GAAP  — Legacy UK GAAP   (prefix stripped: uk-gaap:Turnover → Turnover)
  IFRS     — IFRS Full        (prefix stripped: ifrs-full:Revenue → Revenue)

Tag lists are ordered highest-priority first.
The extractor iterates them and stops at the first tag present in the snapshot.
"""

# ══════════════════════════════════════════════════════════════════════════════
# Income Statement
# ══════════════════════════════════════════════════════════════════════════════

REVENUE = [
    "Turnover",
    "Revenue",
    "TurnoverRevenue",
    "TotalRevenue",
    "GrossRevenue",
    "TurnoverGrossOperatingRevenue",
    "NetTurnover",
    "RevenueFromContractsWithCustomers",
    "RevenueFromSaleOfGoods",
    "RevenueFromRenderingOfServices",
]

COST_OF_REVENUE = [
    "CostOfSales",
    "CostOfGoodsSold",
    "DirectCosts",
    "CostOfTurnover",
    "CostOfInventoriesRecognisedAsExpenseDuringPeriod",
]

GROSS_PROFIT = [
    "GrossProfit",
    "GrossProfitLoss",
]

RESEARCH_AND_DEVELOPMENT = [
    "ResearchAndDevelopmentExpense",
    "DevelopmentCostsAmortisation",
]

SELLING_GENERAL_ADMINISTRATIVE = [
    "AdministrativeExpenses",
    "SellingAndDistributionCosts",
    "DistributionCosts",
    "AdministrativeCosts",
    "SellingGeneralAndAdministrativeExpense",
]

SELLING_AND_MARKETING = [
    "SellingAndMarketingExpense",
    "SellingExpenses",
    "MarketingExpense",
]

GENERAL_AND_ADMINISTRATIVE = [
    "GeneralAndAdministrativeExpense",
    "AdministrativeExpenses",
]

OPERATING_EXPENSES = [
    "OperatingExpenses",
    "TotalOperatingExpenses",
    "OtherOperatingChargesFormat2",
]

OPERATING_INCOME = [
    "OperatingProfitLoss",
    "ProfitLossFromOperatingActivities",
    "OperatingProfit",
    "OperatingProfitLossOnOrdinaryActivities",
    "OperatingProfitLossBeforeInterest",
    "ProfitFromOperations",
]

NONOPERATING_INCOME = [
    "OtherOperatingIncomeExpense",
    "OtherIncome",
    "InvestmentIncome",
    "OtherOperatingIncome",
    "ShareOfProfitLossOfAssociatesAccountedForUsingEquityMethod",
]

INTEREST_EXPENSE = [
    "InterestPayableAndSimilarCharges",
    "FinanceCosts",
    "FinanceCharges",
    "InterestExpense",
    "BorrowingCosts",
    "InterestAndSimilarExpenses",
    "FinancingCosts",
]

INTEREST_INCOME = [
    "InterestReceivableAndSimilarIncome",
    "FinanceIncome",
    "InterestIncome",
    "InvestmentIncomeInterestIncome",
]

INCOME_BEFORE_TAX = [
    "ProfitLossBeforeTax",
    "ProfitLossOnOrdinaryActivitiesBeforeTax",
    "ProfitBeforeTax",
    "ProfitBeforeIncomeTax",
]

INCOME_TAX = [
    "TaxOnProfitLoss",
    "TaxOnProfitOnOrdinaryActivities",
    "IncomeTaxExpenseContinuingOperations",
    "CurrentTaxExpense",
    "IncomeTaxExpense",
]

NET_INCOME = [
    # FRS-102 parent-attributable preferred (consistent with IFRS net_income logic)
    "ProfitLossAttributableToOwnersOfParent",
    "ProfitLossForPeriod",
    "ProfitLoss",
    "ProfitLossOnOrdinaryActivitiesAfterTax",
    "NetProfitLoss",
    # UK-GAAP legacy
    "ProfitLossForFinancialYear",
    "ProfitForYear",
    # IFRS
    "ProfitLossAttributableToOrdinaryEquityHoldersOfParentEntity",
]

EPS_BASIC = [
    "BasicEarningsLossPerShare",
    "EarningsPerShareBasic",
    "BasicEarningsPerShare",
]

EPS_DILUTED = [
    "DilutedEarningsLossPerShare",
    "EarningsPerShareDiluted",
    "DilutedEarningsPerShare",
]

DIVIDENDS_PER_SHARE = [
    "DividendPerShare",
    "DividendsPerShare",
    "DividendsPerOrdinaryShare",
]

SHARES_OUTSTANDING = [
    "WeightedAverageNumberOfSharesOutstandingBasic",
    "WeightedAverageOrdinaryShares",
    "NumberOfSharesOutstanding",
]

SHARES_DILUTED = [
    "WeightedAverageNumberOfSharesOutstandingDiluted",
    "WeightedAverageDilutedShares",
]

DEPRECIATION_AMORTIZATION = [
    "DepreciationAmortisationAndImpairmentOfAssets",
    "DepreciationAndAmortisation",
    "DepreciationAmortisationAndDepletionIncludedInProfitOrLoss",
    "Depreciation",
    "DepreciationAndAmortization",
]

AMORTIZATION_OF_INTANGIBLES = [
    "AmortisationIntangibleAssets",
    "AmortisationOfIntangibleAssets",
    "IntangibleAssetAmortisation",
]

STOCK_BASED_COMPENSATION = [
    "ShareBasedPayments",
    "ShareBasedCompensation",
    "EmployeeShareBasedPayments",
]

# ══════════════════════════════════════════════════════════════════════════════
# Balance Sheet — Assets
# ══════════════════════════════════════════════════════════════════════════════

CASH_AND_EQUIVALENTS = [
    "CashAndCashEquivalents",
    "CashAtBankAndInHand",
    "Cash",
    "CashAndBankBalances",
    "CashAndShortTermDeposits",
]

SHORT_TERM_INVESTMENTS = [
    "CurrentInvestments",
    "ShorttermInvestments",
    "ShortTermInvestments",
    "CurrentFinancialAssets",
]

ACCOUNTS_RECEIVABLE = [
    "TradeReceivables",
    "TradeAndOtherReceivables",
    "Debtors",
    "TradeDebtors",
    "CurrentTradeReceivables",
]

INVENTORY = [
    "Inventories",
    "Stocks",
    "StocksAndWorkInProgress",
    "Inventory",
]

OTHER_CURRENT_ASSETS = [
    "OtherCurrentAssets",
    "OtherReceivables",
    "PrepaymentsAndAccruedIncome",
    "OtherDebtors",
    "CurrentPrepayments",
]

CURRENT_ASSETS = [
    "CurrentAssets",
    "TotalCurrentAssets",
    "NetCurrentAssets",
]

PROPERTY_PLANT_EQUIPMENT = [
    "PropertyPlantAndEquipment",
    "TangibleAssets",
    "PropertyPlantAndEquipmentNet",
    "PropertyPlantAndEquipmentNetOfDepreciation",
    "LandAndBuildingsAndEquipment",
]

OPERATING_LEASE_ROU_ASSET = [
    "RightOfUseAssets",
    "RightofuseAssets",
    "LeasedAssets",
    "OperatingLeaseRightOfUseAsset",
]

GOODWILL = [
    "Goodwill",
    "GoodwillRecognisedAsOfAcquisitionDate",
]

INTANGIBLE_ASSETS = [
    "IntangibleAssets",
    "IntangibleAssetsOtherThanGoodwill",
    "OtherIntangibleAssets",
    "IntangibleFixedAssets",
]

MARKETABLE_SECURITIES_NONCURRENT = [
    "NoncurrentInvestments",
    "LongTermInvestments",
    "FixedAssetInvestments",
    "AvailableForSaleFinancialAssetsNoncurrent",
]

DEFERRED_TAX_ASSETS = [
    "DeferredTaxAssets",
    "DeferredTaxation",
    "DeferredTax",
]

OTHER_NONCURRENT_ASSETS = [
    "OtherNoncurrentAssets",
    "OtherInvestments",
    "OtherFixedAssets",
]

NONCURRENT_ASSETS = [
    "NoncurrentAssets",
    "TotalNoncurrentAssets",
    "FixedAssets",
    "TotalFixedAssets",
]

TOTAL_ASSETS = [
    "Assets",
    "TotalAssets",
    "TotalAssetsLessCurrentLiabilities",
]

# ══════════════════════════════════════════════════════════════════════════════
# Balance Sheet — Liabilities
# ══════════════════════════════════════════════════════════════════════════════

ACCOUNTS_PAYABLE = [
    "TradePayables",
    "TradeAndOtherPayables",
    "Creditors",
    "TradeCreditors",
    "CurrentTradePayables",
]

ACCRUED_LIABILITIES = [
    "AccruedLiabilities",
    "AccrualsAndDeferredIncome",
    "OtherCreditors",
    "AccruedExpenses",
]

ACCRUED_INCOME_TAXES = [
    "CurrentTaxLiabilities",
    "TaxationAndSocialSecurityPayable",
    "TaxationPayable",
    "CorporationTaxPayable",
]

DEFERRED_REVENUE_CURRENT = [
    "DeferredRevenue",
    "ContractLiabilities",
    "DeferredIncomeCurrent",
]

LONG_TERM_DEBT_CURRENT = [
    "CurrentPortionOfLongTermDebt",
    "BorrowingsDueWithinOneYear",
    "ObligationsUnderFinanceLeasesDueWithinOneYear",
    "CurrentBorrowings",
]

OPERATING_LEASE_LIABILITY_CURRENT = [
    "CurrentLeaseLiabilities",
    "LeaseLiabilitiesDueWithinOneYear",
    "OperatingLeaseLiabilityCurrent",
]

OTHER_CURRENT_LIABILITIES = [
    "OtherCurrentLiabilities",
    "OtherCreditorsCurrentLiabilities",
]

CURRENT_LIABILITIES = [
    "CurrentLiabilities",
    "TotalCurrentLiabilities",
    "CreditorsDueWithinOneYear",
]

SHORT_TERM_BORROWINGS = [
    "ShorttermBorrowings",
    "ShortTermBorrowings",
    "BankOverdrafts",
    "CurrentBankBorrowings",
]

LONG_TERM_DEBT = [
    "LongTermBorrowings",
    "BankLoansAndOverdraftsDueAfterOneYear",
    "BorrowingsDueAfterOneYear",
    "NoncurrentBorrowings",
    "LongTermDebt",
    "LongTermLoans",
]

OPERATING_LEASE_LIABILITY_NONCURRENT = [
    "NoncurrentLeaseLiabilities",
    "LeaseLiabilitiesDueAfterOneYear",
    "OperatingLeaseLiabilityNoncurrent",
]

FINANCE_LEASE_LIABILITY = [
    "FinanceLeaseLiabilities",
    "ObligationsUnderFinanceLeases",
    "FinanceLeaseObligations",
]

DEFERRED_TAX_LIABILITIES = [
    "DeferredTaxLiabilities",
    "DeferredTaxProvision",
]

OTHER_NONCURRENT_LIABILITIES = [
    "OtherNoncurrentLiabilities",
    "OtherLongTermLiabilities",
    "OtherProvisions",
]

NONCURRENT_LIABILITIES = [
    "NoncurrentLiabilities",
    "TotalNoncurrentLiabilities",
    "CreditorsDueAfterOneYear",
]

TOTAL_LIABILITIES = [
    "Liabilities",
    "TotalLiabilities",
    "TotalLiabilitiesAndProvisions",
]

TOTAL_DEBT = [
    "TotalDebt",
    "TotalBorrowings",
    "TotalFinancialLiabilities",
]

RETAINED_EARNINGS = [
    "RetainedEarnings",
    "RetainedProfitLoss",
    "ProfitAndLossAccount",
    "AccumulatedProfitLoss",
    "RetainedEarningsAccumulatedDeficit",
]

TOTAL_EQUITY = [
    # Total including minority interest — preferred for BS balance
    "Equity",
    "TotalEquity",
    "ShareholdersEquity",
    "EquityAttributableToOwnersOfParent",
    "NetAssets",
    "ShareholdersEquityIncludingMinorityInterests",
    "CapitalAndReserves",
]

TOTAL_LIABILITIES_AND_EQUITY = [
    "EquityAndLiabilities",
    "TotalEquityAndLiabilities",
    "Assets",
]

# ══════════════════════════════════════════════════════════════════════════════
# Cash Flow
# ══════════════════════════════════════════════════════════════════════════════

OPERATING_CASH_FLOW = [
    "NetCashGeneratedFromOperations",
    "NetCashFlowsFromOperatingActivities",
    "NetCashInflowOutflowFromOperatingActivities",
    "CashGeneratedFromOperations",
    "NetCashProvidedByOperatingActivities",
    "CashFlowFromOperations",
]

NET_INCOME_CF = [
    "ProfitLossBeforeAdjustmentsForNonCashItems",
    "ProfitLoss",
    "ProfitLossForPeriod",
]

DEPRECIATION_AMORTIZATION_CF = [
    "AdjustmentsForDepreciationAndAmortisationExpense",
    "DepreciationAmortisationAndImpairmentOfAssets",
    "DepreciationAndAmortisation",
]

STOCK_BASED_COMP_CF = [
    "AdjustmentsForShareBasedPayments",
    "ShareBasedPayments",
]

DEFERRED_INCOME_TAX_CF = [
    "AdjustmentsForDeferredTax",
    "DeferredTaxationCharge",
    "DeferredTaxExpense",
]

CHANGES_IN_WORKING_CAPITAL = [
    "ChangesInWorkingCapital",
    "IncreaseDecreaseInWorkingCapital",
    "AdjustmentsForChangesInWorkingCapital",
]

INVESTING_CASH_FLOW = [
    "NetCashFlowsFromInvestingActivities",
    "NetCashUsedInInvestingActivities",
    "CashFlowFromInvesting",
]

CAPEX = [
    "PurchaseOfPropertyPlantAndEquipment",
    "AcquisitionOfPropertyPlantAndEquipment",
    "PurchasesOfTangibleFixedAssets",
    "CapitalExpenditureOnTangibleAssets",
    "PurchaseOfTangibleAssets",
]

ACQUISITIONS = [
    "PurchaseOfSubsidiariesNetOfCashAcquired",
    "AcquisitionOfSubsidiaries",
    "PaymentsForAcquisitions",
    "PurchaseOfBusinesses",
]

PURCHASES_OF_INVESTMENTS = [
    "PurchaseOfInvestments",
    "PurchaseOfFinancialInstruments",
    "InvestmentsPurchased",
]

PROCEEDS_FROM_INVESTMENTS = [
    "ProceedsFromSaleOfInvestments",
    "ProceedsFromDisposalOfInvestments",
    "SaleOfInvestments",
]

FINANCING_CASH_FLOW = [
    "NetCashFlowsFromFinancingActivities",
    "NetCashUsedInFinancingActivities",
    "CashFlowFromFinancing",
]

STOCK_REPURCHASES = [
    "PaymentsToAcquireOwnShares",
    "RepurchaseOfOwnShares",
    "PurchaseOfOwnShares",
]

DIVIDENDS_PAID = [
    "DividendsPaid",
    "DividendsPaidToEquityHoldersOfParentEntity",
    "DividendsPaidClassifiedAsFinancingActivities",
    "EquityDividendsPaid",
]

DEBT_PROCEEDS = [
    "ProceedsFromBorrowings",
    "ProceedsFromIssuanceOfDebt",
    "NewLoansRaised",
    "ProceedsFromBankBorrowings",
]

DEBT_REPAYMENTS = [
    "RepaymentsOfBorrowings",
    "RepaymentOfDebt",
    "RepaymentOfLoans",
    "LoansRepaid",
]

SHARE_ISSUANCE_PROCEEDS = [
    "ProceedsFromIssuanceOfShares",
    "ProceedsFromShareIssuance",
    "ProceedsFromIssuanceOfOrdinaryShares",
    "CashProceedsFromIssuanceOfShares",
]

NET_CHANGE_IN_CASH = [
    "NetIncreaseDecreaseInCashAndCashEquivalents",
    "IncreaseDecreaseInCashAndCashEquivalents",
    "NetChangeInCash",
    "IncreaseDecreaseInCash",
]

# ══════════════════════════════════════════════════════════════════════════════
# Master MAP  {field_name: [tags...]}
# ══════════════════════════════════════════════════════════════════════════════

MAP: dict[str, list[str]] = {
    # Income Statement
    "revenue":                          REVENUE,
    "cost_of_revenue":                  COST_OF_REVENUE,
    "gross_profit":                     GROSS_PROFIT,
    "research_and_development":         RESEARCH_AND_DEVELOPMENT,
    "selling_general_administrative":   SELLING_GENERAL_ADMINISTRATIVE,
    "selling_and_marketing":            SELLING_AND_MARKETING,
    "general_and_administrative":       GENERAL_AND_ADMINISTRATIVE,
    "operating_expenses":               OPERATING_EXPENSES,
    "operating_income":                 OPERATING_INCOME,
    "nonoperating_income":              NONOPERATING_INCOME,
    "interest_expense":                 INTEREST_EXPENSE,
    "interest_income":                  INTEREST_INCOME,
    "income_before_tax":                INCOME_BEFORE_TAX,
    "income_tax":                       INCOME_TAX,
    "net_income":                       NET_INCOME,
    "eps_basic":                        EPS_BASIC,
    "eps_diluted":                      EPS_DILUTED,
    "dividends_per_share":              DIVIDENDS_PER_SHARE,
    "shares_outstanding":               SHARES_OUTSTANDING,
    "shares_diluted":                   SHARES_DILUTED,
    "depreciation_amortization":        DEPRECIATION_AMORTIZATION,
    "amortization_of_intangibles":      AMORTIZATION_OF_INTANGIBLES,
    "stock_based_compensation":         STOCK_BASED_COMPENSATION,
    # Balance Sheet — Assets
    "cash_and_equivalents":             CASH_AND_EQUIVALENTS,
    "short_term_investments":           SHORT_TERM_INVESTMENTS,
    "accounts_receivable":              ACCOUNTS_RECEIVABLE,
    "inventory":                        INVENTORY,
    "other_current_assets":             OTHER_CURRENT_ASSETS,
    "current_assets":                   CURRENT_ASSETS,
    "property_plant_equipment_net":     PROPERTY_PLANT_EQUIPMENT,
    "operating_lease_rou_asset":        OPERATING_LEASE_ROU_ASSET,
    "goodwill":                         GOODWILL,
    "intangible_assets":                INTANGIBLE_ASSETS,
    "marketable_securities_noncurrent": MARKETABLE_SECURITIES_NONCURRENT,
    "deferred_tax_assets":              DEFERRED_TAX_ASSETS,
    "other_noncurrent_assets":          OTHER_NONCURRENT_ASSETS,
    "noncurrent_assets":                NONCURRENT_ASSETS,
    "total_assets":                     TOTAL_ASSETS,
    # Balance Sheet — Liabilities
    "accounts_payable":                 ACCOUNTS_PAYABLE,
    "accrued_liabilities":              ACCRUED_LIABILITIES,
    "accrued_income_taxes":             ACCRUED_INCOME_TAXES,
    "deferred_revenue_current":         DEFERRED_REVENUE_CURRENT,
    "long_term_debt_current":           LONG_TERM_DEBT_CURRENT,
    "operating_lease_liability_current":OPERATING_LEASE_LIABILITY_CURRENT,
    "other_current_liabilities":        OTHER_CURRENT_LIABILITIES,
    "current_liabilities":              CURRENT_LIABILITIES,
    "short_term_borrowings":            SHORT_TERM_BORROWINGS,
    "long_term_debt":                   LONG_TERM_DEBT,
    "operating_lease_liability_noncurrent": OPERATING_LEASE_LIABILITY_NONCURRENT,
    "finance_lease_liability":          FINANCE_LEASE_LIABILITY,
    "deferred_tax_liabilities":         DEFERRED_TAX_LIABILITIES,
    "other_noncurrent_liabilities":     OTHER_NONCURRENT_LIABILITIES,
    "noncurrent_liabilities":           NONCURRENT_LIABILITIES,
    "total_liabilities":                TOTAL_LIABILITIES,
    "total_debt":                       TOTAL_DEBT,
    # Balance Sheet — Equity
    "retained_earnings":                RETAINED_EARNINGS,
    "total_equity":                     TOTAL_EQUITY,
    "total_liabilities_and_equity":     TOTAL_LIABILITIES_AND_EQUITY,
    # Cash Flow
    "operating_cash_flow":              OPERATING_CASH_FLOW,
    "net_income_cf":                    NET_INCOME_CF,
    "depreciation_amortization_cf":     DEPRECIATION_AMORTIZATION_CF,
    "stock_based_comp_cf":              STOCK_BASED_COMP_CF,
    "deferred_income_tax_cf":           DEFERRED_INCOME_TAX_CF,
    "changes_in_working_capital":       CHANGES_IN_WORKING_CAPITAL,
    "investing_cash_flow":              INVESTING_CASH_FLOW,
    "capex":                            CAPEX,
    "acquisitions":                     ACQUISITIONS,
    "purchases_of_investments":         PURCHASES_OF_INVESTMENTS,
    "proceeds_from_investments":        PROCEEDS_FROM_INVESTMENTS,
    "financing_cash_flow":              FINANCING_CASH_FLOW,
    "stock_repurchases":                STOCK_REPURCHASES,
    "dividends_paid":                   DIVIDENDS_PAID,
    "debt_proceeds":                    DEBT_PROCEEDS,
    "debt_repayments":                  DEBT_REPAYMENTS,
    "stock_issuance_proceeds":          SHARE_ISSUANCE_PROCEEDS,
    "net_change_in_cash":               NET_CHANGE_IN_CASH,
    # fields present in schema but no direct UK tags
    "commercial_paper":                 [],
    "advertising_expense":              [],
}
