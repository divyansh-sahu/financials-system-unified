# `core/reconcile` — LLM reconciliation plugin

A drop-in safety net for the **deterministic** sources (SEC, France). The fast path
(`map → scale → validate`) stays exact and free for the ~all filings that pass. This
plugin runs **only when the validator fails**, hands the LLM our attempt + the exact
failed checks + the raw structured source data, and asks it to fix just the broken/missing
fields — then **re-validates**.

## Guarantees

- **Off by default.** Enable with `ENABLE_LLM_RECONCILE=1`. Disabled → deterministic path is byte-for-byte unchanged.
- **Non-destructive.** The LLM may only fill `null` fields or overwrite the fields a failed check implicates. Values that already reconcile are never touched.
- **Never fabricates a pass.** If the corrected output still fails validation (or the LLM errors), the caller returns `NEEDS_REVIEW` with **no numbers** — never a confident-wrong `SUCCESS`.

## Using it (from a source service)

```python
from core.output import build_reconciled_result

validation = validate(flat, expected_company_name=name)
result = build_reconciled_result(
    flat, validation,
    source="edgar",        # label, for the prompt
    raw=snapshot,          # whatever raw structured data you already have
    company_name=name,
)
```

`build_reconciled_result` is the one place the fallback policy lives:
`passes → normal result` · `fails + off → PARTIAL` · `fails + fixed → SUCCESS (reconciled=True)` · `fails + unfixable → NEEDS_REVIEW`.

## Files

| File | Role |
|---|---|
| `engine.py` | source-agnostic: prompt → LLM → non-destructive merge → re-validate. Depends only on `core.schema` + `core.validators`. |
| `base.py` | `ReconcileResult` data contract. |
| `config.py` | self-contained LLM factory (same env vars as the rest of the app). |
| `prompts.py` | system prompt — the anti-hallucination rules live here. |

Portable: the engine imports nothing under `sources/`, so lifting this folder into another
project needs only `core.schema` + `core.validators`.

## Output fields added

`reconciled: bool` and `reconciled_fields: list[str]` on `FinancialExtractionResult` record
whether the plugin ran and which fields it changed, for auditability.
