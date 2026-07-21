"""The reconciliation engine — source-agnostic.

Flow: build a prompt from (our extraction + the failed checks + the raw source data) →
one structured-output LLM call → non-destructive merge → RE-VALIDATE → return.

Depends only on core.schema + core.validators (+ the local config/prompts), so it can be
lifted into another project unchanged. It never imports anything under sources/.
"""

from __future__ import annotations

import json
import os

from core.schema import FlatFinancialStatements
from core.validators import ValidationResult, validate

from .base import ReconcileResult
from .prompts import SYSTEM_PROMPT

# Fields that must not be overwritten by the LLM unless the failed check directly implicates
# them. A validator finding names a single "anchor" field (e.g. total_assets); the real fix
# often lives in that identity's components, so each anchor expands to the fields it depends
# on. Anything not listed here can still be *filled* when null, but never overwritten.
_IMPLICATED: dict[str, tuple[str, ...]] = {
    "total_assets": (
        "total_assets", "total_current_assets", "total_non_current_assets",
        "total_liabilities", "total_shareholders_equity",
    ),
    "total_liabilities": (
        "total_liabilities", "total_current_liabilities", "total_non_current_liabilities",
    ),
    "total_current_assets": ("total_current_assets", "total_assets"),
    "total_current_liabilities": ("total_current_liabilities", "total_liabilities"),
    "gross_profit": ("gross_profit", "revenue", "cost_of_sales"),
    "reporting_entity": ("reporting_entity",),
}
# The completeness check reports field="(multiple)"; let the LLM touch any core field then.
_CORE_FIELDS = (
    "revenue", "net_income", "total_assets", "total_liabilities", "total_shareholders_equity",
)


def enabled() -> bool:
    """Whether the plugin is switched on. Off unless ENABLE_LLM_RECONCILE is truthy."""
    return os.environ.get("ENABLE_LLM_RECONCILE", "").strip().lower() in ("1", "true", "yes", "on")


def _overwritable(validation: ValidationResult) -> set[str]:
    """Fields the LLM is allowed to *overwrite* (already-populated), derived from the failures."""
    allowed: set[str] = set()
    for issue in validation.issues:
        if issue.field == "(multiple)":
            allowed.update(_CORE_FIELDS)
        else:
            allowed.update(_IMPLICATED.get(issue.field, (issue.field,)))
    return allowed


def _merge(original: FlatFinancialStatements,
           proposed: FlatFinancialStatements,
           overwritable: set[str]) -> tuple[FlatFinancialStatements, list[str]]:
    """Non-destructive merge: take a proposed value only when the original field is null
    (fill a gap) or the field is one the failed checks put in play. Returns (merged, changed)."""
    orig = original.model_dump()
    prop = proposed.model_dump()
    changed: list[str] = []
    for field_name, new_val in prop.items():
        if new_val is None:
            continue
        old_val = orig.get(field_name)
        if old_val is None or (field_name in overwritable and new_val != old_val):
            if new_val != old_val:
                orig[field_name] = new_val
                changed.append(field_name)
    return FlatFinancialStatements(**orig), changed


def _present(flat: FlatFinancialStatements) -> dict:
    """Only the non-null fields — a compact view of what the mapper actually found."""
    return {k: v for k, v in flat.model_dump().items() if v is not None}


def reconcile(flat: FlatFinancialStatements,
              validation: ValidationResult,
              source: str,
              raw: dict,
              company_name: str = "") -> ReconcileResult:
    """Attempt to fix a failed deterministic extraction using the raw structured source data.

    Returns a ReconcileResult; the caller ships numbers ONLY when ``resolved`` is True.
    Any failure (disabled, LLM error, still-invalid output) is returned safely, never raised.
    """
    if not enabled():
        return ReconcileResult(attempted=False, resolved=False, flat=flat, validation=validation)

    try:
        from .config import build_llm

        user_payload = {
            "source": source,
            "company_name": company_name,
            "current_extraction": _present(flat),
            "failed_checks": [{"field": i.field, "detail": i.message} for i in validation.issues],
            "raw_source_data": raw,
        }
        llm = build_llm().with_structured_output(FlatFinancialStatements)
        proposed = llm.invoke([
            ("system", SYSTEM_PROMPT),
            ("user", json.dumps(user_payload, ensure_ascii=False, default=str)),
        ])
    except Exception as exc:  # noqa: BLE001 — any LLM/transport error must degrade, not crash
        return ReconcileResult(attempted=False, resolved=False, flat=flat,
                               validation=validation, error=str(exc))

    merged, changed = _merge(flat, proposed, _overwritable(validation))
    new_validation = validate(merged, expected_company_name=company_name)
    return ReconcileResult(
        attempted=True,
        resolved=new_validation.passed,
        flat=merged,
        validation=new_validation,
        changed_fields=changed,
    )
