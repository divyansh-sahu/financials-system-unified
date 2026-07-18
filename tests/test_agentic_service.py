"""Unit tests for the deterministic parts of comapnies_house_agentic_service.

No LLM / network / API key required — these cover scaling, the flat→nested mapper,
the validator, derived metrics and the result builder. Run from src/:

    cd src && python -m unittest discover -s ../tests -p "test_agentic_service.py"
"""

import unittest

from financials_core.schema import FlatFinancialStatements
from financials_core.canonical import structure_financials
from financials_core.scaling import apply_scale, MONETARY_FIELDS
from financials_core.validators import validate
from financials_core.metrics import derive
from financials_core.output import build_result, FinancialExtractionResult
from comapnies_house_agentic_service.main import extract


def _leaves(d: dict) -> dict:
    """Flatten a nested dict to {leaf_key: value}."""
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_leaves(v))
        else:
            out[k] = v
    return out


# ── Scaling ───────────────────────────────────────────────────────────────────

class ScalingTest(unittest.TestCase):
    def test_thousands_to_base_units(self):
        flat = FlatFinancialStatements(revenue=2201937, total_assets=716557, reported_scale="thousands")
        apply_scale(flat)
        self.assertEqual(flat.revenue, 2201937000)
        self.assertEqual(flat.total_assets, 716557000)
        self.assertEqual(flat.normalized_units, "base_currency_units")

    def test_millions_and_case_insensitive(self):
        flat = FlatFinancialStatements(revenue=2300.584, reported_scale="Millions")
        apply_scale(flat)
        self.assertAlmostEqual(flat.revenue, 2300584000.0)

    def test_eps_and_shares_not_scaled(self):
        flat = FlatFinancialStatements(basic_eps=1.23, weighted_average_shares_basic=1000,
                                       revenue=100, reported_scale="thousands")
        apply_scale(flat)
        self.assertEqual(flat.basic_eps, 1.23)             # per-share — unscaled
        self.assertEqual(flat.weighted_average_shares_basic, 1000)  # share count — unscaled
        self.assertEqual(flat.revenue, 100000)             # monetary — scaled

    def test_unknown_scale_left_as_reported(self):
        flat = FlatFinancialStatements(revenue=100, reported_scale=None)
        apply_scale(flat)
        self.assertEqual(flat.revenue, 100)
        self.assertEqual(flat.normalized_units, "as_reported")

    def test_eps_excluded_from_monetary_fields(self):
        for f in ("basic_eps", "diluted_eps", "weighted_average_shares_basic",
                  "weighted_average_shares_diluted"):
            self.assertNotIn(f, MONETARY_FIELDS)


# ── Flat → nested mapper ────────────────────────────────────────────────────────

# reported_scale is internal plumbing (used to normalise units) and intentionally
# not exposed in the nested output — every other flat field maps to exactly one leaf.
_INTERNAL_ONLY = {"reported_scale"}


class MapperTest(unittest.TestCase):
    def test_lossless_every_field_maps_once(self):
        # Fixed schema (exclude_none off): every flat field except internal-only ones
        # appears exactly once as a leaf.
        flat = FlatFinancialStatements()
        nested = structure_financials(flat)
        leaf_keys = list(_leaves(nested).keys())
        expected = set(FlatFinancialStatements.model_fields) - _INTERNAL_ONLY
        self.assertEqual(set(leaf_keys), expected)
        self.assertEqual(len(leaf_keys), len(set(leaf_keys)))  # no duplicates

    def test_fixed_schema_all_keys_present_when_empty(self):
        nested = structure_financials(FlatFinancialStatements())
        expected = len(FlatFinancialStatements.model_fields) - len(_INTERNAL_ONLY)
        self.assertEqual(len(_leaves(nested)), expected)

    def test_values_land_in_correct_paths(self):
        flat = FlatFinancialStatements(revenue=5.0, total_assets=9.0, dividends_paid=-3.0,
                                       total_shareholders_equity=6.0)
        n = structure_financials(flat)
        self.assertEqual(n["IncomeStatement"]["Revenue"]["revenue"], 5.0)
        self.assertEqual(n["BalanceSheet"]["Assets"]["total_assets"], 9.0)
        self.assertEqual(n["CashFlowStatement"]["FinancingActivities"]["dividends_paid"], -3.0)
        self.assertEqual(n["BalanceSheet"]["ShareholdersEquity"]["total_shareholders_equity"], 6.0)

    def test_pascalcase_structural_keys(self):
        n = structure_financials(FlatFinancialStatements())
        for key in ("Metadata", "BalanceSheet", "IncomeStatement", "CashFlowStatement"):
            self.assertIn(key, n)
        self.assertIn("CurrentAssets", n["BalanceSheet"]["Assets"])
        self.assertIn("OperatingExpenses", n["IncomeStatement"])


# ── Validator ───────────────────────────────────────────────────────────────────

# Realistic base-currency-unit magnitudes (the validator's tolerance floor is one
# reporting unit, so toy values like 1000 sit inside tolerance).
_M = 1_000_000


def _balanced() -> FlatFinancialStatements:
    return FlatFinancialStatements(
        revenue=1000 * _M, net_income=100 * _M,
        total_current_assets=400 * _M, total_non_current_assets=600 * _M, total_assets=1000 * _M,
        total_current_liabilities=300 * _M, total_non_current_liabilities=100 * _M, total_liabilities=400 * _M,
        total_shareholders_equity=600 * _M, reporting_entity="ACME LTD",
    )


class ValidatorTest(unittest.TestCase):
    def test_balanced_passes(self):
        self.assertTrue(validate(_balanced(), "ACME LTD").passed)

    def test_asset_split_mismatch_flagged(self):
        s = _balanced(); s.total_non_current_assets = 500 * _M  # 400M+500M != 1000M
        res = validate(s, "ACME LTD")
        self.assertFalse(res.passed)
        self.assertTrue(any("total_assets" in i.field for i in res.issues))

    def test_liability_split_mismatch_flagged(self):
        s = _balanced(); s.total_non_current_liabilities = 1 * _M  # 300M+1M != 400M
        res = validate(s, "ACME LTD")
        self.assertFalse(res.passed)
        self.assertTrue(any(i.field == "total_liabilities" for i in res.issues))

    def test_gross_profit_sign_agnostic(self):
        # cost stored negative (bracketed) still reconciles
        s = _balanced(); s.revenue = 1000 * _M; s.cost_of_sales = -600 * _M; s.gross_profit = 400 * _M
        self.assertTrue(validate(s, "ACME LTD").passed)

    def test_entity_mismatch_flagged(self):
        s = _balanced(); s.reporting_entity = "INGKA HOLDING B.V."
        res = validate(s, "IKEA LIMITED")
        self.assertTrue(any(i.field == "reporting_entity" for i in res.issues))

    def test_incomplete_extraction_flagged(self):
        res = validate(FlatFinancialStatements(revenue=1000), "ACME LTD")  # 1/5 core
        self.assertFalse(res.passed)


# ── Derived metrics ─────────────────────────────────────────────────────────────

class MetricsTest(unittest.TestCase):
    def test_reported_ebitda_wins(self):
        s = FlatFinancialStatements(ebitda=999, operating_profit=10, depreciation=5, amortization=1)
        self.assertEqual(derive(s).ebitda, 999)

    def test_ebitda_computed_when_absent(self):
        s = FlatFinancialStatements(operating_profit=10, depreciation=5, amortization=1)
        self.assertEqual(derive(s).ebitda, 16)

    def test_free_cash_flow_reported_wins_else_computed(self):
        self.assertEqual(derive(FlatFinancialStatements(free_cash_flow=42)).free_cash_flow, 42)
        s = FlatFinancialStatements(operating_cash_flow=100, capital_expenditure=30)
        self.assertEqual(derive(s).free_cash_flow, 70)

    def test_margins(self):
        s = FlatFinancialStatements(revenue=1000, gross_profit=300, net_income=100)
        m = derive(s)
        self.assertAlmostEqual(m.gross_margin, 0.3)
        self.assertAlmostEqual(m.net_margin, 0.1)


# ── Result builder ──────────────────────────────────────────────────────────────

class OutputTest(unittest.TestCase):
    def test_status_success(self):
        s = _balanced()
        res = build_result(s, validate(s, "ACME LTD"), derive(s), reviewed=False)
        self.assertEqual(res.status, "SUCCESS")
        self.assertEqual(res.confidence, 1.0)

    def test_status_failed_when_empty(self):
        s = FlatFinancialStatements()
        res = build_result(s, validate(s, ""), derive(s), reviewed=False)
        self.assertEqual(res.status, "FAILED")

    def test_output_is_serialisable(self):
        s = _balanced()
        res = build_result(s, validate(s, "ACME LTD"), derive(s), reviewed=False)
        self.assertIsInstance(res.model_dump_json(), str)


# ── Error resilience ────────────────────────────────────────────────────────────

class ResilienceTest(unittest.TestCase):
    def test_empty_pdf_returns_failed_not_raises(self):
        res = extract(b"", company_name="ACME LTD", period_end="2024-01-01")
        self.assertIsInstance(res, FinancialExtractionResult)
        self.assertEqual(res.status, "FAILED")
        self.assertTrue(res.warnings)


if __name__ == "__main__":
    unittest.main()
