#!/usr/bin/env python3
"""
Ground truth accuracy tests for the financials system.

Calls the live API for each company/filing and compares against
manually-extracted ground truth values in test_suite/filings/.

Usage:
    # from project root (server must be running):
    python test_suite/run_tests.py
    python test_suite/run_tests.py --base-url http://localhost:8000
    python test_suite/run_tests.py --source sec      # SEC only
    python test_suite/run_tests.py --source ch       # CH only
    python test_suite/run_tests.py --company Apple   # substring match on name
    python test_suite/run_tests.py --no-cache        # force ?refresh=true
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

# Add project root to sys.path so metrics can be imported
_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(Path(__file__).parent))

from metrics import (
    CompanyResult,
    compare_filing,
    print_company_result,
    print_summary,
)

FILINGS_DIR = Path(__file__).parent / "filings"
DEFAULT_BASE_URL = "http://localhost:8000"
SEC_TIMEOUT = 30    # seconds; SEC uses cached XBRL, fast
CH_TIMEOUT  = 300   # seconds; CH LLM/Gemini extraction can be very slow (large PDFs)

_MILLION = 1_000_000


def canonical_to_legacy(api_data: dict) -> dict:
    """Adapt the unified canonical response (nested, base currency units) back to the
    legacy {income_statement, balance_sheet, cash_flow} shape (old field names, in
    millions) that the ground-truth fixtures and compare_filing expect.
    """
    f  = api_data.get("financials") or {}
    dm = api_data.get("derived_metrics") or {}

    def g(*path):
        cur = f
        for p in path:
            cur = (cur or {}).get(p)
            if cur is None:
                return None
        return cur

    def mm(v):
        return v / _MILLION if isinstance(v, (int, float)) else None

    return {
        "income_statement": {
            "revenue":                   mm(g("IncomeStatement", "Revenue", "revenue")),
            "cost_of_revenue":           mm(g("IncomeStatement", "Revenue", "cost_of_sales")),
            "gross_profit":              mm(g("IncomeStatement", "Revenue", "gross_profit")),
            "operating_income":          mm(g("IncomeStatement", "OperatingExpenses", "operating_profit")),
            "income_before_tax":         mm(g("IncomeStatement", "Taxation", "pretax_income")),
            "income_tax":                mm(g("IncomeStatement", "Taxation", "income_tax_expense")),
            "net_income":                mm(g("IncomeStatement", "Earnings", "net_income")),
            "depreciation_amortization": mm(g("IncomeStatement", "OperatingExpenses", "depreciation")),
            "ebitda":                    mm(dm.get("ebitda")),
        },
        "balance_sheet": {
            "cash_and_equivalents": mm(g("BalanceSheet", "Assets", "CurrentAssets", "cash_and_equivalents")),
            "total_assets":         mm(g("BalanceSheet", "Assets", "total_assets")),
            "total_equity":         mm(g("BalanceSheet", "ShareholdersEquity", "total_shareholders_equity")),
        },
        "cash_flow": {
            "operating_cash_flow": mm(g("CashFlowStatement", "OperatingActivities", "operating_cash_flow")),
            "investing_cash_flow": mm(g("CashFlowStatement", "InvestingActivities", "investing_cash_flow")),
            "financing_cash_flow": mm(g("CashFlowStatement", "FinancingActivities", "financing_cash_flow")),
            "capex":               mm(g("CashFlowStatement", "InvestingActivities", "capital_expenditure")),
            "free_cash_flow":      mm(dm.get("free_cash_flow")),
        },
    }


def load_sec_ground_truths(company_filter: str | None) -> list[dict]:
    """Load all per-filing SEC ground truth JSON files."""
    entries = []
    sec_dir = FILINGS_DIR / "sec"
    for path in sorted(sec_dir.glob("*.json")):
        if path.name == "all_sec.json":
            continue
        with path.open() as f:
            data = json.load(f)
        data["_path"] = str(path)
        data["_source"] = "sec"
        entries.append(data)
    if company_filter:
        cf = company_filter.lower()
        entries = [e for e in entries if cf in e.get("company_name", "").lower()]
    return entries


def load_ch_ground_truths(company_filter: str | None) -> list[dict]:
    """Load all CH ground truth JSON files."""
    entries = []
    ch_dir = FILINGS_DIR / "ch"
    for path in sorted(ch_dir.glob("*.json")):
        with path.open() as f:
            data = json.load(f)
        data["_path"] = str(path)
        data["_source"] = "ch"
        entries.append(data)
    if company_filter:
        cf = company_filter.lower()
        entries = [e for e in entries if cf in e.get("company_name", "").lower()]
    return entries


def call_api(base_url: str, company_id: str, report_id: str, refresh: bool, timeout: int = SEC_TIMEOUT) -> tuple[dict | None, str | None]:
    """
    Call GET /filing/{company_id}/{report_id}.
    Returns (response_dict, error_message).
    """
    params = {"refresh": "true"} if refresh else {}
    url = f"{base_url}/filing/{company_id}/{report_id}"
    try:
        resp = requests.get(url, params=params, timeout=timeout)
        if resp.status_code == 200:
            return resp.json(), None
        return None, f"HTTP {resp.status_code}: {resp.text[:200]}"
    except requests.exceptions.ConnectionError:
        return None, f"Connection refused — is the server running at {base_url}?"
    except requests.exceptions.Timeout:
        return None, f"Timeout after {timeout}s"
    except Exception as e:
        return None, str(e)


def run_sec_test(gt: dict, base_url: str, refresh: bool) -> CompanyResult:
    cik         = gt.get("cik", "").lstrip("0") or gt["cik"]
    padded_cik  = gt["cik"].zfill(10) if not gt["cik"].startswith("0") else gt["cik"]
    company_id  = f"sec-{padded_cik}"
    report_id   = gt["accession_id"]
    name        = gt.get("company_name", company_id)

    api_data, err = call_api(base_url, company_id, report_id, refresh, SEC_TIMEOUT)
    if err:
        return CompanyResult(name, "edgar", company_id, report_id, err)

    api_flat = canonical_to_legacy(api_data)
    fields = compare_filing(gt, api_flat)
    return CompanyResult(name, "edgar", company_id, report_id, None, fields)


def run_ch_test(gt: dict, base_url: str, refresh: bool) -> CompanyResult:
    company_num = gt.get("company_number", "")
    txn_id      = gt.get("transaction_id", "")
    company_id  = f"chs-{company_num}"
    report_id   = txn_id
    name        = gt.get("company_name", company_id)

    api_data, err = call_api(base_url, company_id, report_id, refresh, CH_TIMEOUT)
    if err:
        return CompanyResult(name, "companies_house", company_id, report_id, err)

    api_flat = canonical_to_legacy(api_data)
    fields = compare_filing(gt, api_flat)
    return CompanyResult(name, "companies_house", company_id, report_id, None, fields)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base-url", default=os.environ.get("API_BASE_URL", DEFAULT_BASE_URL))
    parser.add_argument("--source",   choices=["sec", "ch", "all"], default="all")
    parser.add_argument("--company",  default=None, help="Filter by company name (substring)")
    parser.add_argument("--no-cache", action="store_true", help="Pass ?refresh=true to bypass server cache")
    args = parser.parse_args()

    refresh = args.no_cache
    base    = args.base_url.rstrip("/")

    print(f"\nFinancials System — Ground Truth Test Suite")
    print(f"Base URL : {base}")
    print(f"Refresh  : {refresh}")
    if args.company:
        print(f"Filter   : {args.company!r}")
    print()

    results: list[CompanyResult] = []

    if args.source in ("sec", "all"):
        sec_gts = load_sec_ground_truths(args.company)
        print(f"─── SEC ({len(sec_gts)} filings) ───────────────────────────────")
        for gt in sec_gts:
            r = run_sec_test(gt, base, refresh)
            print_company_result(r)
            results.append(r)
            time.sleep(0.3)   # light rate-limit courtesy

    if args.source in ("ch", "all"):
        ch_gts = load_ch_ground_truths(args.company)
        print(f"\n─── Companies House ({len(ch_gts)} filings) ───────────────────")
        for gt in ch_gts:
            r = run_ch_test(gt, base, refresh)
            print_company_result(r)
            results.append(r)
            time.sleep(0.3)

    print_summary(results)

    has_fail = any(r.overall() in ("FAIL", "ERROR") for r in results)
    sys.exit(1 if has_fail else 0)


if __name__ == "__main__":
    main()
