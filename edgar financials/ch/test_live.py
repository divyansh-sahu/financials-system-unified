"""
Quick live test for the Companies House integration.
Run:  python3 -m ch.test_live [company_number]

Defaults to Marks & Spencer (00214436) if no argument given.
"""

import sys, json
from ch.service import ChService

number = sys.argv[1] if len(sys.argv) > 1 else "00214436"  # M&S

svc = ChService()
print(f"\n{'='*60}")
print(f"Testing company: {number}")
print(f"{'='*60}")

# 1. Profile
print("\n[1] Company profile...")
profile = svc.get_company(number)
print(f"  Name:    {profile.company_name}")
print(f"  Status:  {profile.company_status}  ({profile.company_type})")
print(f"  Created: {profile.date_of_creation}")
print(f"  SICs:    {profile.sic_codes}")
print(f"  Address: {profile.registered_office_address.postal_code if profile.registered_office_address else ''}")

# 2. Accounts filings
print("\n[2] Accounts filings (last 3)...")
acct_filings = svc.get_accounts_filings(number)
for f in acct_filings[:3]:
    print(f"  {f.type:6} date={f.date}  period={f.action_date}  doc_id={f.document_id}")

# 3. Officers
print("\n[3] Active officers...")
officers = svc.get_officers(number, active_only=True)
for o in officers[:5]:
    print(f"  {o.officer_role:<20} {o.name}")
if len(officers) > 5:
    print(f"  ... and {len(officers) - 5} more")

# 4. PSCs
print("\n[4] PSCs...")
pscs = svc.get_pscs(number)
for p in pscs[:5]:
    print(f"  {p.name}  —  {', '.join(p.natures_of_control[:2])}")
if not pscs:
    print("  (none)")

# 5. Financials
print("\n[5] Financials (most recent accounts)...")
fins = svc.get_financials(number, max_filings=1)
if fins:
    f = fins[0]
    print(f"  Period:   {f.period_end}")
    print(f"  Standard: {f.filing_standard}  Currency: {f.reporting_currency}")
    inc = f.income_statement
    bal = f.balance_sheet
    cf  = f.cash_flow
    if inc:
        print(f"\n  Income Statement:")
        print(f"    Revenue:           {inc.revenue:>15,.0f}" if inc.revenue else "    Revenue:           N/A")
        print(f"    Gross Profit:      {inc.gross_profit:>15,.0f}" if inc.gross_profit else "    Gross Profit:      N/A")
        print(f"    Operating Income:  {inc.operating_income:>15,.0f}" if inc.operating_income else "    Operating Income:  N/A")
        print(f"    Net Income:        {inc.net_income:>15,.0f}" if inc.net_income else "    Net Income:        N/A")
    if bal:
        print(f"\n  Balance Sheet:")
        print(f"    Total Assets:      {bal.total_assets:>15,.0f}" if bal.total_assets else "    Total Assets:      N/A")
        print(f"    Total Liabilities: {bal.total_liabilities:>15,.0f}" if bal.total_liabilities else "    Total Liabilities: N/A")
        print(f"    Total Equity:      {bal.total_equity:>15,.0f}" if bal.total_equity else "    Total Equity:      N/A")
        if bal.total_assets and bal.total_liabilities and bal.total_equity:
            imb = abs(bal.total_assets - bal.total_liabilities - bal.total_equity) / bal.total_assets * 100
            print(f"    BS imbalance:      {imb:.2f}%")
    if cf:
        print(f"\n  Cash Flow:")
        print(f"    Operating CF:      {cf.operating_cash_flow:>15,.0f}" if cf.operating_cash_flow else "    Operating CF:      N/A")
        print(f"    Capex:             {cf.capex:>15,.0f}" if cf.capex else "    Capex:             N/A")
        print(f"    Free CF:           {cf.free_cash_flow:>15,.0f}" if cf.free_cash_flow else "    Free CF:           N/A")
else:
    print("  No financial data extracted.")

print(f"\n{'='*60}\nTest complete.\n")
