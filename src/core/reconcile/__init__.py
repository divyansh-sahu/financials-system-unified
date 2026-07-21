"""LLM reconciliation plugin — a safety net for the deterministic sources (SEC, France).

The deterministic path (map → scale → validate) is fast, free and exact for the vast
majority of filings. This plugin only runs when that path's *validator* fails: it hands
the LLM our attempt, the exact checks that failed, and the raw structured source data,
and asks it to correct only the broken/missing fields. The result is then **re-validated**.

Guarantees (the whole point of keeping this a plugin, not inline LLM calls):
  - Off by default — enable with ENABLE_LLM_RECONCILE=1. The deterministic path is untouched.
  - Non-destructive — the LLM may only fill nulls or overwrite the fields implicated by a
    failed check; values that already reconcile are never touched.
  - Never fabricates a pass — if the corrected output still fails validation, the caller
    returns NEEDS_REVIEW with no numbers, never a confident-wrong SUCCESS.

Source-agnostic by design: a source calls ``reconcile(flat, validation, source, raw)``
with whatever raw structured data it already has (SEC = XBRL facts, France = liasse codes).
The engine never imports source code, so a new country plugs in for free.
"""

from .base import ReconcileResult
from .engine import enabled, reconcile

__all__ = ["ReconcileResult", "enabled", "reconcile"]
