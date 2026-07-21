"""Deterministic scale normalisation — pure Python, no LLM.

The LLM extracts monetary values exactly as printed in the document (no conversion)
and reports the document's scale in `reported_scale`. This step multiplies every
monetary field by that scale's factor, uniformly, so the returned values are in base
currency units. Doing the arithmetic here rather than in the model eliminates the
whole class of scale bugs (mixed scale, 1000x errors).

Per-share and share-count fields are NOT scaled — EPS is a per-share figure and share
counts are not expressed in the statement's monetary scale.
"""

from __future__ import annotations

from .schema import (
    BALANCE_SHEET_FIELDS,
    CASH_FLOW_FIELDS,
    INCOME_STATEMENT_FIELDS,
    FlatFinancialStatements,
)

_SCALE_FACTORS: dict[str, int] = {
    "units": 1, "unit": 1,
    "thousands": 1_000, "thousand": 1_000,
    "millions": 1_000_000, "million": 1_000_000,
    "billions": 1_000_000_000, "billion": 1_000_000_000,
    "lakh": 100_000, "lakhs": 100_000,
    "crore": 10_000_000, "crores": 10_000_000,
}

# Numeric fields that are NOT in the statement's monetary scale.
_NON_SCALED = {
    "basic_eps", "diluted_eps",
    "weighted_average_shares_basic", "weighted_average_shares_diluted",
}

MONETARY_FIELDS = tuple(
    f for f in (BALANCE_SHEET_FIELDS + CASH_FLOW_FIELDS + INCOME_STATEMENT_FIELDS)
    if f not in _NON_SCALED
)

# Assets and liabilities are always positive amounts — but UK balance sheets often use
# the "net assets" format where liabilities are shown as deductions (bracketed negatives),
# and the model faithfully reports them negative. We *know* the sign, so force these to
# magnitude: the output is consistent (never -858 one call, +858 the next) and the
# reconciliation identities hold. Equity, profits and cash flows are left alone — those
# can genuinely be negative (deficits, losses, outflows).
_ALWAYS_POSITIVE = (
    # assets
    "cash_and_equivalents", "restricted_cash", "short_term_investments", "accounts_receivable",
    "notes_receivable", "inventory", "assets_held_for_sale", "prepaid_expenses",
    "other_current_assets", "total_current_assets", "property_plant_equipment",
    "right_of_use_assets", "investment_property", "goodwill", "intangible_assets",
    "long_term_investments", "deferred_tax_assets", "other_non_current_assets",
    "total_non_current_assets", "total_assets",
    # liabilities
    "accounts_payable", "short_term_debt", "current_portion_long_term_debt",
    "lease_liabilities_current", "accrued_liabilities", "income_tax_payable",
    "other_current_liabilities", "total_current_liabilities", "long_term_debt",
    "lease_liabilities_non_current", "deferred_tax_liabilities", "pension_liabilities",
    "provisions", "other_non_current_liabilities", "total_non_current_liabilities",
    "total_liabilities",
)


def apply_scale(flat: FlatFinancialStatements) -> FlatFinancialStatements:
    """Scale monetary fields to base currency units, in place. Returns the same model.

    If the reported scale is missing or unrecognised, values are left exactly as
    extracted and `normalized_units` records that they were not normalised.
    """
    # Sign-normalise assets/liabilities to magnitude (runs regardless of scale).
    for field in _ALWAYS_POSITIVE:
        value = getattr(flat, field)
        if value is not None:
            setattr(flat, field, abs(value))

    scale = (flat.reported_scale or "").lower().strip()
    factor = _SCALE_FACTORS.get(scale)

    if factor is None:
        flat.normalized_units = "as_reported"  # scale undetermined — left as printed
        return flat

    if factor != 1:
        for field in MONETARY_FIELDS:
            value = getattr(flat, field)
            if value is not None:
                setattr(flat, field, value * factor)

    flat.normalized_units = "base_currency_units"
    return flat
