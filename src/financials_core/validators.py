"""Deterministic Validator — pure Python consistency checks, no LLM.

Runs after the Financial Extraction Agent produces a first-pass FinancialStatements.
Every check here is arithmetic or a name comparison — nothing here should ever need
a model call. Findings get handed to the Financial Review Agent, which decides what
to do about them (it has the source text; this module doesn't).
"""

from __future__ import annotations

from difflib import SequenceMatcher

from pydantic import BaseModel

from .schema import FlatFinancialStatements

# Reconciliation tolerance. Values are in base currency units (e.g. 2_300_584_000),
# so a relative tolerance is used rather than a fixed absolute one — a filing reported
# in thousands rounds each line to the nearest 1,000, and sums accumulate that rounding.
_REL_TOLERANCE = 0.005   # 0.5%
_ABS_TOLERANCE = 1000.0  # floor: one reporting unit for a "thousands" filing

# Reconciliation checks below silently pass when data is missing (they can't compare
# what isn't there) — the completeness check in validate() exists specifically to catch
# a mostly-empty extraction that would otherwise sail through with zero issues.
_MIN_CORE_FIELDS_PRESENT = 3


class ValidationIssue(BaseModel):
    field: str
    message: str


class ValidationResult(BaseModel):
    passed: bool
    issues: list[ValidationIssue] = []


def _close(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return True  # can't compare — not this check's job to flag missing data
    tolerance = max(_ABS_TOLERANCE, _REL_TOLERANCE * max(abs(a), abs(b)))
    return abs(a - b) <= tolerance


def _name_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.strip().lower(), b.strip().lower()).ratio()


def validate(statements: FlatFinancialStatements, expected_company_name: str = "") -> ValidationResult:
    issues: list[ValidationIssue] = []
    s = statements

    # ── Completeness check — catches a mostly-empty extraction that would otherwise ─
    # ── sail through the reconciliation checks below with zero issues ───────────────
    values_by_field = {
        "revenue": s.revenue,
        "net_income": s.net_income,
        "total_assets": s.total_assets,
        "total_liabilities": s.total_liabilities,
        "total_shareholders_equity": s.total_shareholders_equity,
    }
    present = [field for field, value in values_by_field.items() if value is not None]
    if len(present) < _MIN_CORE_FIELDS_PRESENT:
        missing = [field for field in values_by_field if field not in present]
        issues.append(ValidationIssue(
            field="(multiple)",
            message=(
                f"Only {len(present)}/{len(values_by_field)} core fields were extracted "
                f"(need at least {_MIN_CORE_FIELDS_PRESENT}). Missing: {', '.join(missing)}. "
                f"This extraction is too incomplete to trust."
            ),
        ))

    # ── Entity check — catches extracting the wrong company's figures ──────────
    if expected_company_name and s.reporting_entity:
        similarity = _name_similarity(expected_company_name, s.reporting_entity)
        if similarity < 0.5:
            issues.append(ValidationIssue(
                field="reporting_entity",
                message=(
                    f"Extracted entity {s.reporting_entity!r} doesn't look like the "
                    f"expected company {expected_company_name!r} (similarity {similarity:.2f}). "
                    f"This may be a parent/group company's figures instead of the filer's own."
                ),
            ))

    # ── Balance sheet reconciliation ────────────────────────────────────────────
    if not _close(s.total_assets, _sum(s.total_current_assets, s.total_non_current_assets)):
        issues.append(ValidationIssue(
            field="total_assets",
            message=(
                f"total_assets ({s.total_assets}) != total_current_assets + "
                f"total_non_current_assets ({_sum(s.total_current_assets, s.total_non_current_assets)})"
            ),
        ))

    # Accounting identity: assets = liabilities + equity. UK balance sheets often use the
    # "net assets" format where liabilities are shown as deductions (negatives), so the
    # model may report total_liabilities bracketed. Compare on |liabilities| (equity keeps
    # its sign — a genuine deficit is negative), so 1484 = |-858.8| + 625.2 reconciles.
    if not _close(s.total_assets, _sum(_abs(s.total_liabilities), s.total_shareholders_equity)):
        issues.append(ValidationIssue(
            field="total_assets",
            message=(
                f"total_assets ({s.total_assets}) != |total_liabilities| + "
                f"total_shareholders_equity ({_sum(_abs(s.total_liabilities), s.total_shareholders_equity)})"
            ),
        ))

    # Sign-agnostic: the model may return the current / non-current splits as negatives
    # (bracketed on the balance sheet). We know current + non-current = total liabilities,
    # so compare magnitudes — otherwise a correct extraction (total 858 vs splits summing
    # to -858) gets wrongly flagged.
    if not _close(_abs(s.total_liabilities), _sum(_abs(s.total_current_liabilities), _abs(s.total_non_current_liabilities))):
        issues.append(ValidationIssue(
            field="total_liabilities",
            message=(
                f"|total_liabilities| ({_abs(s.total_liabilities)}) != |current| + |non_current| "
                f"({_sum(_abs(s.total_current_liabilities), _abs(s.total_non_current_liabilities))})"
            ),
        ))

    # Subset-can't-exceed-whole, by magnitude (both may be bracketed negatives).
    if s.total_current_assets is not None and s.total_assets is not None:
        if abs(s.total_current_assets) > abs(s.total_assets) + _ABS_TOLERANCE:
            issues.append(ValidationIssue(
                field="total_current_assets",
                message=(
                    f"|total_current_assets| ({abs(s.total_current_assets)}) exceeds "
                    f"|total_assets| ({abs(s.total_assets)}) — impossible, a subset can't be "
                    f"bigger than the whole."
                ),
            ))

    if s.total_current_liabilities is not None and s.total_liabilities is not None:
        if abs(s.total_current_liabilities) > abs(s.total_liabilities) + _ABS_TOLERANCE:
            issues.append(ValidationIssue(
                field="total_current_liabilities",
                message=(
                    f"|total_current_liabilities| ({abs(s.total_current_liabilities)}) exceeds "
                    f"|total_liabilities| ({abs(s.total_liabilities)}) — impossible, a subset can't "
                    f"be bigger than the whole."
                ),
            ))

    # ── Income statement reconciliation ─────────────────────────────────────────
    # Sign-agnostic: the model may return cost_of_sales as a negative (bracketed on
    # the P&L) or positive expense. gross_profit = revenue - |cost_of_sales| either way.
    if not _close(s.gross_profit, _diff(s.revenue, _abs(s.cost_of_sales))):
        issues.append(ValidationIssue(
            field="gross_profit",
            message=(
                f"gross_profit ({s.gross_profit}) != revenue - |cost_of_sales| "
                f"({_diff(s.revenue, _abs(s.cost_of_sales))})"
            ),
        ))

    return ValidationResult(passed=len(issues) == 0, issues=issues)


def _sum(*values: float | None) -> float | None:
    present = [v for v in values if v is not None]
    if len(present) != len(values):
        return None
    return sum(present)


def _diff(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return a - b


def _abs(v: float | None) -> float | None:
    return abs(v) if v is not None else None
