"""Data contract for the reconcile plugin — kept separate so the engine's dependencies
stay tiny (schema + validators only), making this package portable to other projects."""

from __future__ import annotations

from dataclasses import dataclass, field

from core.schema import FlatFinancialStatements
from core.validators import ValidationResult


@dataclass
class ReconcileResult:
    """Outcome of one reconciliation attempt.

    ``attempted``  — the LLM actually ran (False when disabled or on an internal error).
    ``resolved``   — the corrected extraction passed re-validation. Only if this is True
                     may the caller ship the numbers; otherwise → NEEDS_REVIEW, no numbers.
    ``flat``       — the (possibly corrected) statements. Equals the input when not resolved.
    ``validation`` — the re-run validation for ``flat``.
    ``changed_fields`` — which fields the LLM actually altered, for auditability.
    """

    attempted: bool
    resolved: bool
    flat: FlatFinancialStatements
    validation: ValidationResult
    changed_fields: list[str] = field(default_factory=list)
    error: str | None = None
