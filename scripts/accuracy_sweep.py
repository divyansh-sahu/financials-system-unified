#!/usr/bin/env python3
"""Accuracy sweep — extract a batch of real trading companies and eyeball the numbers.

Resolves each name to its latest accounts filing, runs extraction, and prints
status + key figures so we can spot-check correctness across many companies (not just
one or two). Run from repo root: python scripts/accuracy_sweep.py
"""
import os, sys, tempfile, logging
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))
_gcp = os.environ.get("GCP_CREDENTIALS_JSON")
if _gcp and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
    _t = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w"); _t.write(_gcp); _t.close()
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _t.name
logging.getLogger("companies_house_agentic").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

from companies_house_service.service import ChService
from comapnies_house_agentic_service import extract

NAMES = ["greggs", "hotel chocolat", "bloom and wild", "fever-tree", "gousto",
         "innocent drinks", "brewdog", "pizza express"]


def fmt(v):
    return f"{v/1e6:>9.1f}M" if isinstance(v, (int, float)) else f"{'—':>10}"


def main():
    svc = ChService()
    print(f"{'company':22} {'pp':>4} {'status':>8} {'revenue':>10} {'net_inc':>10} {'assets':>10} valid")
    print("-" * 82)
    for name in NAMES:
        try:
            res = svc.search(name, 1)
            if not res:
                print(f"{name:22} (no search result)"); continue
            r0 = res[0]
            num = (r0.id if hasattr(r0, "id") else r0.get("id", "")).replace("chs-", "")
            cname = (r0.name if hasattr(r0, "name") else r0.get("name", ""))[:20]
            fils = svc.get_accounts_filings(num)
            if not fils:
                print(f"{cname:22} (no accounts)"); continue
            fil = fils[0]
            pages, _ = svc.get_filing_size(num, fil.transaction_id)
            pdf = svc._ep.document_pdf(fil.document_id)
            r = extract(pdf, company_name=cname, period_end=fil.period_end or "")
            f = r.financials
            rev = f["IncomeStatement"]["Revenue"].get("revenue")
            ni = f["IncomeStatement"]["Earnings"].get("net_income")
            ta = f["BalanceSheet"]["Assets"].get("total_assets")
            print(f"{cname:22} {str(pages or '?'):>4} {r.status:>8} {fmt(rev)} {fmt(ni)} {fmt(ta)} {r.validation.passed}")
        except Exception as e:
            print(f"{name:22} ERROR: {str(e)[:40]}")


if __name__ == "__main__":
    main()
