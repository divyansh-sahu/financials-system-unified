"""Builds and runs the extraction pipeline graph.

pdf_bytes
    │
    ▼
[1] scan_document   deterministic — document_processor.DocumentScanner
    │
    ▼
[2] extract          LLM — Financial Extraction Agent → FlatFinancialStatements
    │
    ▼
[3] validate          deterministic — Deterministic Validator → ValidationResult
    │
   issues found? ──── no ──────────────┐
    │ yes                               │
    ▼                                   │
[4] review            LLM — Financial Review Agent → corrected FlatFinancialStatements
    │                                   │
    ▼                                   │
[5] derive_metrics ◄───────────────────┘   deterministic — Derived Metrics
    │
    ▼
  output
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# .env must be loaded before any local import below — .config reads LLM_PROVIDER etc.
# at import time, so loading it any later means it silently sees an empty environment
# and falls back to the "anthropic" default (with no API key configured).
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    _gcp_json = os.environ.get("GCP_CREDENTIALS_JSON")
    if _gcp_json and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        _tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w")
        _tmp.write(_gcp_json)
        _tmp.close()
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _tmp.name

import base64
import json
import logging

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph

import fitz

from document_processor.scanner import DocumentScanner
from financials_core.schema import FlatFinancialStatements
from .config import PROVIDER, build_llm
from financials_core.metrics import derive
from financials_core.output import FinancialExtractionResult, build_result, needs_review_result
from financials_core.scaling import apply_scale
from .state import ExtractionState
from financials_core.validators import ValidationIssue, ValidationResult, validate

logger = logging.getLogger("companies_house_agentic")

_PROMPTS_DIR = Path(__file__).parent / "prompts"
_MIN_USABLE_CHARS = 50
_TARGET_PAGE_THRESHOLD = 120          # above this, locate & send only the statement pages
_TARGET_SIZE_THRESHOLD = 15 * 1024 * 1024  # 15 MB
_MAX_PAGES = 1500                     # beyond this we refuse rather than grind for minutes
_MAX_SIZE = 100 * 1024 * 1024        # 100 MB hard limit
_ENABLE_REVIEW = os.environ.get("ENABLE_REVIEW", "true").lower() != "false"
_LOCATOR_MODE = os.environ.get("LOCATOR_MODE", "vision").lower()   # vision | ocr


class StatementsNotFound(Exception):
    """Raised when the locator can't find the statement pages in a large filing.

    Caught in extract() and turned into a NEEDS_REVIEW result — distinct from a crash
    (FAILED), so callers can tell "we couldn't locate the statements" apart from "the
    pipeline errored".
    """


def _load_prompt(name: str) -> str:
    return (_PROMPTS_DIR / name).read_text()


# ── [1] scan_document ───────────────────────────────────────────────────────────

def _scan_document(state: ExtractionState) -> dict:
    pdf_bytes = state["pdf_bytes"]
    page_count = _page_count(pdf_bytes)

    # Guard: refuse pathologically large filings rather than OCR for many minutes.
    if page_count > _MAX_PAGES or len(pdf_bytes) > _MAX_SIZE:
        raise ValueError(
            f"Filing too large to process ({page_count} pages, "
            f"{len(pdf_bytes) / 1_000_000:.0f} MB; limits {_MAX_PAGES} pages / "
            f"{_MAX_SIZE // 1_000_000} MB)."
        )

    # Huge filings (bank/group reports, hundreds of pages) can't be sent whole — they
    # blow past the model's size limits and hang. Locate just the statement pages and
    # send only those. Normal-sized filings take the original whole-document path.
    if page_count > _TARGET_PAGE_THRESHOLD or len(pdf_bytes) > _TARGET_SIZE_THRESHOLD:
        return _scan_large_document(pdf_bytes, page_count)

    # Classify native-vs-scanned by the *text layer only* — no OCR. A scanned filing is
    # sent to vision (the model reads the page images), so its OCR text is never used;
    # OCR'ing every page here just to classify was pure waste (~19s on a 27-page scan).
    native = _count_native_pages(pdf_bytes, page_count)
    is_scanned = native < (page_count - native)

    if is_scanned:
        # Vision path — hand the model the PDF images directly, skip OCR entirely.
        logger.info("scan_document: %d pages (native=%d) → route=pdf_vision (OCR skipped)",
                    page_count, native)
        return {"ocr_text": "", "is_scanned": True}

    # Native-text filing — reading the text layer is fast (no OCR), and cleaner than vision.
    index = DocumentScanner().scan_pdf(pdf_bytes, include_words=False)
    pages = {str(p.page_number): {"content": p.text} for p in index.pages}
    logger.info("scan_document: %d pages (native=%d) → route=text", page_count, native)
    return {"ocr_text": json.dumps(pages, ensure_ascii=False), "is_scanned": False}


def _count_native_pages(pdf_bytes: bytes, page_count: int) -> int:
    """How many pages have a real text layer — cheap classification, no OCR/rendering."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        return sum(1 for i in range(page_count)
                   if len(doc[i].get_text("text").strip()) >= _MIN_USABLE_CHARS)
    finally:
        doc.close()


def _scan_large_document(pdf_bytes: bytes, page_count: int) -> dict:
    """Locate the statement pages in a very large filing and keep only those.

    LOCATOR_MODE=vision (default) sends page thumbnails to Gemini — no OCR, so it's fast
    even on a weak CPU box. LOCATOR_MODE=ocr uses the older Tesseract-OCR + text locate.
    Either way the located pages are sent to vision for the actual figure extraction.
    """
    from .page_targeting import locate_pages_vision, page_texts, select_statement_pages, subset_pdf

    if _LOCATOR_MODE == "vision":
        selected = locate_pages_vision(pdf_bytes)
    else:
        n, texts, _ = page_texts(pdf_bytes)
        selected = select_statement_pages(texts, n)

    if not selected:
        # No statements located. Don't guess by blindly sending the first N pages — that
        # produces confident-looking garbage. Signal needs-review so the caller can retry
        # or hand off to a human. (Not cached, so a retry re-runs cleanly.)
        raise StatementsNotFound(
            f"Could not locate the financial-statement pages in this {page_count}-page filing."
        )

    # The located subset always goes to vision for extraction (the model reads the page
    # images), so we don't need any OCR text here.
    logger.info("scan_document: LARGE %d pages → located %d statement pages %s",
                page_count, len(selected), [i + 1 for i in selected])
    return {
        "ocr_text": "",
        "is_scanned": True,
        "extraction_pdf": subset_pdf(pdf_bytes, selected),
    }


def _page_count(pdf_bytes: bytes) -> int:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    try:
        return doc.page_count
    finally:
        doc.close()


# ── [2] extract ──────────────────────────────────────────────────────────────────

def _extract(state: ExtractionState) -> dict:
    prompt = _load_prompt("extraction_prompt.md").format(
        company_name=state["company_name"], period_end=state["period_end"],
    )
    chain = build_llm().with_structured_output(FlatFinancialStatements)
    messages = [SystemMessage(content=prompt), HumanMessage(content=_document_content(state))]
    result = chain.invoke(messages)
    logger.info("extract: reporting_entity=%r reported_scale=%r", result.reporting_entity, result.reported_scale)
    return {"financial_statements": result}


def _document_content(state: ExtractionState):
    """
    Choose how the document reaches the model:
      - scanned filing  → raw PDF via native vision (pytesseract OCR is too garbled)
      - text-layer PDF  → clean per-page text as JSON (cheaper, and accurate here)
    """
    ocr_text = state.get("ocr_text", "")
    if state.get("is_scanned") or len(ocr_text) < _MIN_USABLE_CHARS:
        # Use the located-pages subset if targeting trimmed a huge filing, else the full PDF.
        return _pdf_content(state.get("extraction_pdf") or state["pdf_bytes"])
    return f"Page-by-page document text (JSON):\n\n{ocr_text}"


def _pdf_content(pdf_bytes: bytes) -> list[dict]:
    pdf_b64 = base64.standard_b64encode(pdf_bytes).decode()
    if PROVIDER == "google":
        return [
            {"type": "media", "mime_type": "application/pdf", "data": pdf_b64},
            {"type": "text", "text": "Extract the financial statements from this PDF."},
        ]
    return [
        {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64}},
        {"type": "text", "text": "Extract the financial statements from this PDF."},
    ]


# ── [3] validate ─────────────────────────────────────────────────────────────────

def _validate(state: ExtractionState) -> dict:
    result = validate(state["financial_statements"], expected_company_name=state["company_name"])
    logger.info("validate: passed=%s issues=%d", result.passed, len(result.issues))
    return {"validation_result": result}


def _needs_review(state: ExtractionState) -> str:
    # The review pass is a second LLM call (~30s) that only fires on a validation failure.
    # It adds robustness but roughly doubles latency when it runs; ENABLE_REVIEW=false skips
    # it for speed (you then just get the first-pass result with its validation warnings).
    if _ENABLE_REVIEW and not state["validation_result"].passed:
        return "review"
    return "normalize"


# ── [4] review (conditional) ──────────────────────────────────────────────────────

def _review(state: ExtractionState) -> dict:
    issues_text = "\n".join(f"- {i.field}: {i.message}" for i in state["validation_result"].issues)
    prompt = _load_prompt("review_prompt.md").format(
        company_name=state["company_name"],
        period_end=state["period_end"],
        validation_issues=issues_text,
        first_pass_json=state["financial_statements"].model_dump_json(indent=2),
    )
    logger.info("review: triggered by %d validation issue(s)", len(state["validation_result"].issues))
    chain = build_llm().with_structured_output(FlatFinancialStatements)
    messages = [SystemMessage(content=prompt), HumanMessage(content=_document_content(state))]
    corrected = chain.invoke(messages)

    # Non-destructive merge. The model is unreliable at echoing back a full 100-field
    # object verbatim and tends to drop most fields — so we never let review null out
    # the first-pass. Only its non-null values (adds/corrections) are applied.
    merged_data = state["financial_statements"].model_dump()
    for field, value in corrected.model_dump().items():
        if value is not None:
            merged_data[field] = value
    merged = FlatFinancialStatements(**merged_data)
    # Re-validate against the merged result so the validation reported downstream
    # matches the data actually returned (the first-pass validation is now stale).
    revalidation = validate(merged, expected_company_name=state["company_name"])
    return {"financial_statements": merged, "validation_result": revalidation, "reviewed": True}


# ── [5] normalize — deterministic scale → base currency units ──────────────────────

def _normalize(state: ExtractionState) -> dict:
    scaled = apply_scale(state["financial_statements"])
    logger.info("normalize: reported_scale=%r → normalized_units=%r", scaled.reported_scale, scaled.normalized_units)
    return {"financial_statements": scaled}


# ── [6] derive_metrics ─────────────────────────────────────────────────────────────

def _derive_metrics(state: ExtractionState) -> dict:
    return {"derived_metrics": derive(state["financial_statements"])}


# ── Graph assembly ───────────────────────────────────────────────────────────────

def _build_graph():
    graph = StateGraph(ExtractionState)
    graph.add_node("scan_document", _scan_document)
    graph.add_node("extract", _extract)
    graph.add_node("validate", _validate)
    graph.add_node("review", _review)
    graph.add_node("normalize", _normalize)
    graph.add_node("derive_metrics", _derive_metrics)

    graph.add_edge(START, "scan_document")
    graph.add_edge("scan_document", "extract")
    graph.add_edge("extract", "validate")
    graph.add_conditional_edges("validate", _needs_review, {"review": "review", "normalize": "normalize"})
    graph.add_edge("review", "normalize")
    graph.add_edge("normalize", "derive_metrics")
    graph.add_edge("derive_metrics", END)

    return graph.compile()


_GRAPH = None


def extract(pdf_bytes: bytes, company_name: str, period_end: str = "") -> FinancialExtractionResult:
    """Extract structured financials from a filing PDF.

    Never raises for a bad document or a model/provider error — a failure returns a
    well-formed ``FinancialExtractionResult`` with ``status="FAILED"`` and the error
    captured in ``warnings``, so callers can treat every outcome uniformly.
    """
    global _GRAPH
    if not pdf_bytes:
        return _failed_result("Empty PDF: no bytes provided.")

    if _GRAPH is None:
        _GRAPH = _build_graph()

    logger.info("extract: company=%r period_end=%r (%d bytes)", company_name, period_end, len(pdf_bytes))
    try:
        final_state = _GRAPH.invoke({
            "pdf_bytes": pdf_bytes,
            "company_name": company_name,
            "period_end": period_end,
            "reviewed": False,
        })
    except StatementsNotFound as exc:  # locator couldn't find the statements — needs a human
        logger.warning("extract: %s", exc)
        return needs_review_result(str(exc))
    except Exception as exc:  # provider error, unreadable PDF, etc. — never crash the caller
        logger.exception("extract: pipeline failed for company=%r", company_name)
        return _failed_result(f"Extraction pipeline error: {exc}")

    result = build_result(
        statements=final_state["financial_statements"],
        validation=final_state["validation_result"],
        derived=final_state["derived_metrics"],
        reviewed=final_state.get("reviewed", False),
    )
    logger.info("extract: done status=%s confidence=%.2f reviewed=%s", result.status, result.confidence, result.reviewed)
    return result


def _failed_result(error: str) -> FinancialExtractionResult:
    """Build a well-formed FAILED result carrying the error message."""
    empty = FlatFinancialStatements()
    validation = ValidationResult(passed=False, issues=[ValidationIssue(field="pipeline", message=error)])
    result = build_result(statements=empty, validation=validation, derived=derive(empty), reviewed=False)
    result.warnings.insert(0, error)
    return result


# ── CLI debug entry point ─────────────────────────────────────────────────────────
#
# Run from src/, as a module (relative imports need the package context):
#   python -m comapnies_house_agentic_service.main <pdf_path> "<company_name>" [period_end]

if __name__ == "__main__":
    import argparse
    import os
    import tempfile

    from dotenv import load_dotenv

    # Explicit path — load_dotenv()'s default search is cwd-dependent and unreliable
    # when this is invoked as `python -m ...` from an arbitrary working directory.
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")

    _gcp_json = os.environ.get("GCP_CREDENTIALS_JSON")
    if _gcp_json and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
        _tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w")
        _tmp.write(_gcp_json)
        _tmp.close()
        os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _tmp.name

    parser = argparse.ArgumentParser(description="Run the Companies House agentic extractor on one PDF.")
    parser.add_argument("pdf_path")
    parser.add_argument("company_name")
    parser.add_argument("period_end", nargs="?", default="")
    args = parser.parse_args()

    with open(args.pdf_path, "rb") as f:
        pdf_bytes = f.read()

    result = extract(pdf_bytes, company_name=args.company_name, period_end=args.period_end)

    print(result.model_dump_json(indent=2))
