"""
Accuracy metrics for ground truth comparison.

All values are in the same currency-millions as the filing.
Relative error = |actual - expected| / |expected|
"""

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional

# Relative-error thresholds
EXACT       = 0.01   # < 1%
CLOSE       = 0.05   # < 5%
ACCEPTABLE  = 0.15   # < 15%


@dataclass
class FieldResult:
    name:           str
    expected:       float
    actual:         Optional[float]
    rel_error:      Optional[float]   # None if actual is missing
    status:         str               # "exact" | "close" | "acceptable" | "fail" | "missing"

    def passed(self) -> bool:
        return self.status in ("exact", "close", "acceptable")

    def label(self) -> str:
        if self.status == "missing":
            return "MISSING"
        if self.status == "exact":
            return f"OK    ({self.rel_error * 100:5.2f}%)"
        if self.status == "close":
            return f"CLOSE ({self.rel_error * 100:5.2f}%)"
        if self.status == "acceptable":
            return f"ACCPT ({self.rel_error * 100:5.2f}%)"
        return     f"FAIL  ({self.rel_error * 100:5.2f}%)"


@dataclass
class CompanyResult:
    company_name:   str
    source:         str
    company_id:     str
    report_id:      str
    api_error:      Optional[str]     # None on success
    fields:         list[FieldResult] = field(default_factory=list)

    def total(self)    -> int:  return len(self.fields)
    def passed(self)   -> int:  return sum(1 for f in self.fields if f.passed())
    def missing(self)  -> int:  return sum(1 for f in self.fields if f.status == "missing")
    def score(self)    -> float:
        t = self.total() - self.missing()
        return self.passed() / t if t > 0 else 0.0
    def overall(self)  -> str:
        if self.api_error:
            return "ERROR"
        if not self.fields:
            return "NODATA"
        s = self.score()
        if s >= 0.95:
            return "PASS"
        if s >= 0.70:
            return "PARTIAL"
        return "FAIL"


def compare_field(name: str, expected: float, actual: Optional[float]) -> FieldResult:
    if actual is None:
        return FieldResult(name, expected, None, None, "missing")
    if expected == 0:
        # exact zero — treat as pass if within 0.1 absolute
        diff = abs(actual - expected)
        status = "exact" if diff < 0.1 else ("close" if diff < 1.0 else "fail")
        return FieldResult(name, expected, actual, 0.0 if diff == 0 else None, status)
    rel = abs(actual - expected) / abs(expected)
    if rel < EXACT:
        status = "exact"
    elif rel < CLOSE:
        status = "close"
    elif rel < ACCEPTABLE:
        status = "acceptable"
    else:
        status = "fail"
    return FieldResult(name, expected, actual, rel, status)


# Fields to compare, in display order. Each entry: (section, field_name)
COMPARE_FIELDS = [
    ("income_statement", "revenue"),
    ("income_statement", "cost_of_revenue"),
    ("income_statement", "gross_profit"),
    ("income_statement", "operating_income"),
    ("income_statement", "income_before_tax"),
    ("income_statement", "income_tax"),
    ("income_statement", "net_income"),
    ("income_statement", "depreciation_amortization"),
    ("income_statement", "ebitda"),
    ("balance_sheet",    "cash_and_equivalents"),
    ("balance_sheet",    "total_assets"),
    ("balance_sheet",    "total_equity"),
    ("cash_flow",        "operating_cash_flow"),
    ("cash_flow",        "investing_cash_flow"),
    ("cash_flow",        "financing_cash_flow"),
    ("cash_flow",        "capex"),
    ("cash_flow",        "free_cash_flow"),
]


def compare_filing(gt: dict, api: dict) -> list[FieldResult]:
    """
    Compare all COMPARE_FIELDS between a ground truth dict and API response dict.
    Only fields with a non-null value in the GT are tested.
    """
    results = []
    for section, fname in COMPARE_FIELDS:
        gt_sec = gt.get(section) or {}
        if gt_sec is None:
            continue
        expected = gt_sec.get(fname)
        if expected is None:
            continue

        api_sec = api.get(section) or {}
        actual  = api_sec.get(fname) if api_sec else None
        results.append(compare_field(f"{section}.{fname}", expected, actual))
    return results


def print_company_result(r: CompanyResult) -> None:
    overall = r.overall()
    flag = "✓" if overall == "PASS" else ("~" if overall == "PARTIAL" else "✗")
    print(f"\n  {flag} [{overall:7s}] {r.company_name}  ({r.source})")
    print(f"    {r.company_id} / {r.report_id}")
    if r.api_error:
        print(f"    ERROR: {r.api_error}")
        return
    if not r.fields:
        print("    No comparable fields returned")
        return
    for f in r.fields:
        sym = "✓" if f.passed() else ("?" if f.status == "missing" else "✗")
        exp_str = f"{f.expected:>14,.2f}"
        act_str = f"{f.actual:>14,.2f}" if f.actual is not None else f"{'—':>14}"
        print(f"    {sym} {f.name:<40} gt={exp_str}  api={act_str}  {f.label()}")
    passed = r.passed()
    total  = r.total() - r.missing()
    print(f"    ── {passed}/{total} fields within tolerance  (score: {r.score():.0%})")


def print_summary(results: list[CompanyResult]) -> None:
    print(f"\n{'═'*70}")
    print("  SUMMARY")
    print(f"{'═'*70}")
    for r in results:
        overall = r.overall()
        flag = "✓" if overall == "PASS" else ("~" if overall == "PARTIAL" else "✗")
        score_str = f"{r.score():.0%}" if not r.api_error else "ERR"
        print(f"  {flag} {overall:7s}  {score_str:>4}  {r.company_name}  ({r.source})")
    print()
    total_ok    = sum(1 for r in results if r.overall() == "PASS")
    total_part  = sum(1 for r in results if r.overall() == "PARTIAL")
    total_fail  = sum(1 for r in results if r.overall() in ("FAIL","ERROR","NODATA"))
    print(f"  {total_ok} PASS  |  {total_part} PARTIAL  |  {total_fail} FAIL/ERROR")

    # Per-field aggregate
    from collections import defaultdict
    field_pass  = defaultdict(int)
    field_total = defaultdict(int)
    for r in results:
        for f in r.fields:
            if f.status != "missing":
                field_total[f.name] += 1
                if f.passed():
                    field_pass[f.name] += 1
    if field_total:
        print(f"\n  Per-field pass rates:")
        for fname in sorted(field_total):
            t = field_total[fname]
            p = field_pass[fname]
            bar = "█" * p + "░" * (t - p)
            print(f"    {fname:<45}  {p}/{t}  {bar}")
