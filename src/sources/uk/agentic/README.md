# Companies House Agentic Extractor

Turns a Companies House filing PDF into structured, validated financial statements in a
fixed canonical shape (base currency units), using a small LangGraph pipeline built around
Gemini. Standalone and self-contained — it only depends on `financials_core` (shared
schema/scaling/validation) and `document_processor` (page scanning).

```
pdf_bytes ──► [1] scan ──► [2] extract ──► [3] validate ──► [4] review* ──► [5] normalize ──► [6] derive ──► result
                (LLM)         (LLM)          (deterministic)   (LLM, only if      (deterministic)  (deterministic)
                                                                validation fails)
```

`extract(pdf_bytes, company_name, period_end)` runs the whole thing and always returns a
well-formed `FinancialExtractionResult` — it never raises for a bad document or model error.

---

## The pipeline (`main.py`)

Built as a LangGraph `StateGraph`. Each node is a plain function over `ExtractionState`.

| # | Node | Kind | What it does |
|---|------|------|--------------|
| 1 | `scan_document` | deterministic | Reads the PDF. Normal filings go whole; very large ones (> `_TARGET_PAGE_THRESHOLD` pages / `_TARGET_SIZE_THRESHOLD`) go through the **page locator** and only the statement pages are kept. Decides `is_scanned` (mostly-OCR pages → send images to vision, since OCR mangles figures). |
| 2 | `extract` | **LLM** | **Gemini's multimodal vision reads the actual figures.** For a scanned filing the page images go straight to Gemini (`gemini-2.5-flash`) — *Gemini is the real "OCR" for the numbers*, not Tesseract. For a text-layer PDF it reads the clean per-page text instead. Either way it fills `FlatFinancialStatements` via structured output, **as printed** — no rescaling. |
| 3 | `validate` | deterministic | Reconciliation checks (assets = liabilities + equity, gross-profit sign, entity name, ≥3/5 core fields). Produces a `ValidationResult`. |
| 4 | `review` | **LLM** | *Only runs if validation fails.* Re-asks Gemini to fix the flagged fields, then **non-destructively merges** corrections onto the first pass (never nulls out good fields). Re-validates. |
| 5 | `normalize` | deterministic | Multiplies monetary fields by the reported scale (thousands/millions/…) → **base currency units**. Sets `normalized_units`. |
| 6 | `derive_metrics` | deterministic | Computes derived values (EBITDA, margins, FCF, …) **only when they can be derived** — reported values always win; never guessed. |

`build_result()` then wraps everything into the nested canonical output with a
`status` (SUCCESS / PARTIAL / FAILED / NEEDS_REVIEW), confidence, missing fields and warnings.

---

## Page locator for large filings (`page_targeting.py`)

Bank/group reports run to hundreds of pages and can't be sent whole. The locator:

1. **`page_texts()`** — per-page text: native text where there's a text layer, else OCR
   (threaded, rendered at `RENDER_SCALE` — small, since it only needs to read titles).

   > **OCR engine:** Tesseract (open-source), via the `pytesseract` wrapper — the
   > `tesseract-ocr` system package installed in the Dockerfile. Pages are rendered to
   > images with PyMuPDF (fitz), then `pytesseract.image_to_string(img, config="--oem 3 --psm 6")`.
   > It's **local and free**, and used **only to locate** the statement pages — the actual
   > figures are read by Gemini vision from the page images, never from this OCR text. So OCR
   > accuracy on numbers is irrelevant here, which is why we render small/fast. (This OCR
   > pass is also the main CPU cost on a weak box.) A cloud OCR — AWS Textract, Google
   > Document AI — would be faster/more accurate but costs per page and adds a network hop;
   > not needed while OCR is only for locating.
2. **`select_statement_pages()`** — **an LLM call**, not keyword scoring. It sends each
   page's text snippet and asks the model which pages hold the primary statements + notes.
   (Keyword/number heuristics were too brittle on scanned filings — OCR garbles the number
   tables, so real statement pages scored too low and got missed.)
3. **`subset_pdf()`** — builds a small PDF of just those pages, sent to vision for extraction.

If no statements can be located, the pipeline returns **NEEDS_REVIEW** rather than guessing.

---

## Schema: flat in, canonical out (`financials_core/`)

- **`schema.py` — `FlatFinancialStatements`**: a flat, ~100-field model. Flat because
  Gemini fills a flat structured-output object far more reliably than a deep nested one.
- **`canonical.py` — `structure_financials()`**: losslessly maps the flat model into the
  nested canonical tree (`Metadata`, `BalanceSheet`, `IncomeStatement`, `CashFlowStatement`;
  PascalCase structural nodes, snake_case leaves). Fixed schema — every field always present,
  `null` when absent.
- **`scaling.py`**: deterministic scale → base currency units (LLM never rescales).
- **`validators.py`**: reconciliation checks with scale-aware tolerance.
- **`metrics.py`**: derived metrics; reported value wins, else derived in code, else null.
- **`output.py`**: `FinancialExtractionResult` + `build_result()` + `needs_review_result()`.

The same `financials_core` is used by the SEC path, so both registries return one identical shape.

---

## Configuration (env)

| Var | Default | Purpose |
|-----|---------|---------|
| `LLM_PROVIDER` | `anthropic` | `google` for Gemini (production) |
| `LLM_MODEL` | provider default | e.g. `gemini-2.5-flash` |
| `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION` | — | Gemini via Agent Platform |
| `RENDER_SCALE` | `0.6` | Locate-pass OCR render scale (lower = faster OCR) |
| `OCR_THREADS` | `4` | OCR threads per job (kept low for small boxes) |

The async queue that drives large filings lives in `api/queue_worker.py` +
`api/job_store.py` (Supabase-backed), with `MAX_CONCURRENT_JOBS` bounding parallelism.

---

## Running it directly

```bash
cd src
python -m comapnies_house_agentic_service.main <pdf_path> "<company_name>" [period_end]
```

Prints the full `FinancialExtractionResult` as JSON. Requires the LLM env vars above.

---

## Design notes / gotchas

- **Scanned filings use vision, not OCR text.** OCR is only for *locating* pages; the model
  reads the actual figures from page images (`pytesseract` mangles numbers on scans).
- **Review is non-destructive.** The model is unreliable at echoing a full 100-field object,
  so review only applies non-null corrections onto the first pass.
- **LLM extraction is non-deterministic.** A `?refresh=true` re-run can differ; only
  validated (SUCCESS/PARTIAL) results are cached, FAILED/NEEDS_REVIEW are not (so they retry).
- The package name is intentionally `comapnies_house_agentic_service` (typo preserved to
  avoid breaking imports).
