"""Structured output — wraps the extraction in the nested canonical form plus a
deterministic status/confidence assessment.

The LLM extraction schema (schema.py) is flat for reliability. This module is the
presentation layer: it maps the flat fields into the nested canonical statements
(canonical.structure_financials) and adds status, confidence, missing fields and
warnings — all computed in Python, never self-reported by the model.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from . import schema
from .canonical import structure_financials
from .metrics import DerivedMetrics
from .schema import FlatFinancialStatements
from .validators import ValidationIssue, ValidationResult

# The handful of fields that make an extraction meaningful. Confidence and status
# are judged against these, not against all 100 fields (most are legitimately absent
# from any given filing).
_CORE_FIELDS = (
    "revenue", "net_income", "total_assets", "total_liabilities",
    "total_shareholders_equity",
)
# Important-but-not-core fields we surface in `missing_fields` when absent.
_IMPORTANT_FIELDS = _CORE_FIELDS + (
    "gross_profit", "operating_profit", "total_current_assets",
    "total_current_liabilities", "operating_cash_flow",
)
_MIN_CORE_FOR_PARTIAL = 3


class FinancialExtractionResult(BaseModel):
    # NEEDS_REVIEW: the pipeline couldn't reliably do its job (e.g. the statement pages
    # in a large scanned filing couldn't be located) — distinct from FAILED (an error)
    # and from PARTIAL (we extracted, but some fields are missing). A human should look.
    status: Literal["SUCCESS", "PARTIAL", "FAILED", "NEEDS_REVIEW"]
    confidence: float = Field(description="Fraction of core fields extracted, 0.0–1.0.")
    reviewed: bool = Field(description="Whether the review agent revised the first pass.")
    reconciled: bool = Field(default=False, description="Whether the LLM reconcile plugin corrected a failed deterministic extraction.")
    reconciled_fields: list[str] = Field(default_factory=list, description="Fields the reconcile plugin changed.")
    financials: dict = Field(default_factory=dict, description="Nested canonical statements.")
    derived_metrics: DerivedMetrics
    validation: ValidationResult
    missing_fields: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


def build_result(
    statements: FlatFinancialStatements,
    validation: ValidationResult,
    derived: DerivedMetrics,
    reviewed: bool,
    reconciled: bool = False,
    reconciled_fields: list[str] | None = None,
) -> FinancialExtractionResult:
    data = statements.model_dump()

    core_present = [f for f in _CORE_FIELDS if data.get(f) is not None]
    confidence = round(len(core_present) / len(_CORE_FIELDS), 2)

    if len(core_present) < _MIN_CORE_FOR_PARTIAL:
        status = "FAILED"
    elif len(core_present) == len(_CORE_FIELDS) and validation.passed:
        status = "SUCCESS"
    else:
        status = "PARTIAL"

    missing_fields = [f for f in _IMPORTANT_FIELDS if data.get(f) is None]

    warnings: list[str] = []
    if reviewed:
        warnings.append("First-pass extraction was revised by the review agent.")
    if reconciled:
        warnings.append(
            "Deterministic extraction failed validation and was corrected by the LLM reconcile "
            f"plugin (fields: {', '.join(reconciled_fields or []) or 'none'})."
        )
    if all(data.get(f) is None for f in schema.CASH_FLOW_FIELDS):
        warnings.append("Cash flow statement was not extracted.")
    for issue in validation.issues:
        warnings.append(f"Validation: {issue.field} — {issue.message}")

    return FinancialExtractionResult(
        status=status,
        confidence=confidence,
        reviewed=reviewed,
        reconciled=reconciled,
        reconciled_fields=reconciled_fields or [],
        financials=structure_financials(statements),
        derived_metrics=derived,
        validation=validation,
        missing_fields=missing_fields,
        warnings=warnings,
    )


def build_reconciled_result(
    statements: FlatFinancialStatements,
    validation: ValidationResult,
    source: str,
    raw: dict,
    company_name: str = "",
) -> FinancialExtractionResult:
    """Deterministic result for the structured sources (SEC, France), with the LLM reconcile
    plugin as a fallback when validation fails. The single place the fallback policy lives.

    - validation passes  → normal deterministic result (no LLM, unchanged behaviour).
    - fails, plugin off   → normal result (PARTIAL) — the plugin is strictly opt-in.
    - fails, plugin fixes it → result on the corrected data, ``reconciled=True``.
    - fails, plugin can't (error or still-invalid output) → NEEDS_REVIEW, NO numbers shipped.
    """
    from .metrics import derive
    from . import reconcile as _reconcile

    if validation.passed or not _reconcile.enabled():
        return build_result(statements, validation, derive(statements), reviewed=False)

    rec = _reconcile.reconcile(statements, validation, source=source, raw=raw, company_name=company_name)
    if rec.resolved:
        return build_result(
            rec.flat, rec.validation, derive(rec.flat), reviewed=False,
            reconciled=True, reconciled_fields=rec.changed_fields,
        )

    # Corrected output still fails (or the LLM errored) — never ship unverified numbers.
    detail = f"reconcile error: {rec.error}" if rec.error else \
        "LLM reconciliation could not produce a validated result"
    issues = "; ".join(f"{i.field}: {i.message}" for i in validation.issues)
    return needs_review_result(f"Deterministic extraction failed validation; {detail}. {issues}")


def needs_review_result(reason: str) -> FinancialExtractionResult:
    """Build a well-formed NEEDS_REVIEW result — the pipeline couldn't reliably extract.

    Used instead of guessing (e.g. blindly sending the first N pages) when we can't
    locate the statements. Returns the empty canonical shape so callers see a uniform
    object, with the reason in ``warnings``.
    """
    from .metrics import derive

    empty = FlatFinancialStatements()
    validation = ValidationResult(
        passed=False, issues=[ValidationIssue(field="locator", message=reason)]
    )
    return FinancialExtractionResult(
        status="NEEDS_REVIEW",
        confidence=0.0,
        reviewed=False,
        financials=structure_financials(empty),
        derived_metrics=derive(empty),
        validation=validation,
        missing_fields=list(_IMPORTANT_FIELDS),
        warnings=[reason],
    )
