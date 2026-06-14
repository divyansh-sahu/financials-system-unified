"""Quick live test against 5 real UK companies."""

import json
from ch.service import ChService

COMPANIES = [
    ("09040529", "Ihsan Investments Ltd"),
    ("10842140", "Bulb Energy Ltd"),
    ("08811613", "Funding Circle Ltd"),
    ("11961146", "Checkout.com Ltd"),
    ("11375021", "The Boutique Unique Ltd"),
]

svc = ChService()


def fmt(val, prefix="£"):
    if val is None:
        return "N/A"
    if abs(val) >= 1_000_000_000:
        return f"{prefix}{val/1e9:.2f}B"
    if abs(val) >= 1_000_000:
        return f"{prefix}{val/1e6:.2f}M"
    return f"{prefix}{val:,.0f}"


for number, label in COMPANIES:
    print(f"\n{'='*60}")
    print(f"  {label}  ({number})")
    print("="*60)

    try:
        profile = svc.get_company(number)
        print(f"  Status : {profile.company_status}  |  Type: {profile.company_type}")
        addr = profile.registered_office_address
        if addr:
            print(f"  Address: {addr.locality or ''}, {addr.postal_code or ''}")
        print(f"  SIC    : {', '.join(profile.sic_codes)}")
    except Exception as e:
        print(f"  [profile error] {e}")

    try:
        fin = svc.get_latest_financials(number)
        if fin:
            print(f"  Period : {fin.period_end}  |  Standard: {fin.filing_standard}  |  Currency: {fin.reporting_currency}")
            if fin.income_statement:
                i = fin.income_statement
                print(f"  Revenue         : {fmt(i.revenue)}")
                print(f"  Gross Profit    : {fmt(i.gross_profit)}")
                print(f"  Operating Income: {fmt(i.operating_income)}")
                print(f"  Net Income      : {fmt(i.net_income)}")
            else:
                print("  [no income statement extracted]")
            if fin.balance_sheet:
                b = fin.balance_sheet
                print(f"  Total Assets    : {fmt(b.total_assets)}")
                print(f"  Total Equity    : {fmt(b.total_equity)}")
            if fin.cash_flow:
                c = fin.cash_flow
                print(f"  Operating CF    : {fmt(c.operating_cash_flow)}")
                print(f"  Free Cash Flow  : {fmt(c.free_cash_flow)}")
        else:
            print("  [no financials found]")
    except Exception as e:
        print(f"  [financials error] {e}")
