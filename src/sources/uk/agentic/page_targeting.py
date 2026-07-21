"""Locate the primary financial-statement pages in a large filing.

Big filings (bank/insurer/group reports can run to hundreds of scanned pages) can't
be sent to the model whole — too large, too slow. This module finds the pages that
actually contain the balance sheet / P&L / cash flow so the pipeline can send only
those.

Approach:
  1. Get per-page text — native text where the page has a text layer, OCR otherwise.
     OCR runs across threads (pytesseract shells out to the tesseract binary, which
     releases the GIL), so hundreds of pages take seconds, not minutes.
  2. Ask the model which pages hold the primary statements. Keyword/number scoring is
     too brittle on scanned filings — OCR mangles the number tables, so the real
     statement pages score low and get missed. The model reads the page text in context
     (titles, headers, structure) and identifies the statements reliably, garbled numbers
     and all. It's one cheap text-only call.
  3. Return those pages plus their immediate neighbours (statement tables span pages).

For scanned pages the OCR text is only used to *locate* — the actual figures are read
by the model from the page images, so garbled OCR numbers don't matter here.
"""

from __future__ import annotations

import base64
import io
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor

import fitz
import pytesseract
from PIL import Image
from pydantic import BaseModel, Field

logger = logging.getLogger("companies_house_agentic")

# OCR threads per job. Low by default so the queue can run 2 jobs at once on 1 GB RAM.
_OCR_THREADS = max(1, int(os.environ.get("OCR_THREADS", "4")))

_NATIVE_MIN_CHARS = 80          # below this a page is treated as scanned → OCR
# Locate-pass render scale. The locate OCR only needs to read page *titles/headings* to
# pick the statement pages — the actual figures are read at full quality by Gemini vision
# on the selected pages, not from this OCR. So render smaller: OCR is CPU-bound and this
# is the single biggest speed lever on a weak box (2-3x faster). Tune with RENDER_SCALE.
_RENDER_SCALE = float(os.environ.get("RENDER_SCALE", "0.6"))
_OCR_BATCH = 48                # render+OCR in batches to bound memory
_SNIPPET_CHARS = 400          # per-page text sent to the locator model (title/header lives up top)
_MAX_SELECTED = 30            # cap total pages sent on to vision extraction

_LOCATOR_SYSTEM = """You are given the OCR'd text of every page of a UK company's annual report. \
The numbers are often garbled by OCR — ignore that; use the page titles, headings and structure.

Identify the pages that contain the PRIMARY FINANCIAL STATEMENTS of the reporting company:
- Balance Sheet / Statement of Financial Position
- Income Statement / Profit and Loss Account / Statement of Comprehensive Income
- Cash Flow Statement
- Statement of Changes in Equity

Also include the pages of NOTES to the financial statements that break those lines down
(debt, leases, provisions, tax, segment analysis) — up to ~12 note pages.

If the report has both CONSOLIDATED / GROUP statements and PARENT-COMPANY-ONLY statements,
include the consolidated/group ones (and prefer them).

Return the 1-indexed page numbers only. Do not include the contents page, auditor's report,
directors' report, or strategic report unless a primary statement is printed on that page."""


class _StatementPages(BaseModel):
    """Page numbers (1-indexed) of the primary financial statements and their notes."""
    pages: list[int] = Field(default_factory=list)


def page_texts(pdf_bytes: bytes) -> tuple[int, dict[int, str], bool]:
    """Return (page_count, {page_index: text}, is_scanned).

    Native-text pages are read directly; scanned pages are OCR'd in parallel batches.
    Logs a render/OCR timing breakdown — the locate pass is the slow part on a weak box.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    n = doc.page_count
    matrix = fitz.Matrix(_RENDER_SCALE, _RENDER_SCALE)

    texts: dict[int, str] = {}
    ocr_batch: list[tuple[int, bytes]] = []
    ocr_count = 0
    render_s = 0.0
    ocr_s = 0.0

    def _flush(batch: list[tuple[int, bytes]]) -> None:
        nonlocal ocr_s
        if not batch:
            return
        t = time.perf_counter()
        # Kept modest (not 8) so two jobs can OCR concurrently without OOM on a 1 GB box.
        # Tune with OCR_THREADS.
        with ThreadPoolExecutor(max_workers=_OCR_THREADS) as pool:
            for idx, txt in pool.map(_ocr_one, batch):
                texts[idx] = txt
        ocr_s += time.perf_counter() - t

    try:
        for i in range(n):
            native = doc[i].get_text("text")
            if len(native.strip()) >= _NATIVE_MIN_CHARS:
                texts[i] = native
                continue
            ocr_count += 1
            t = time.perf_counter()
            png = doc[i].get_pixmap(matrix=matrix, colorspace=fitz.csRGB, alpha=False).tobytes("png")
            render_s += time.perf_counter() - t
            ocr_batch.append((i, png))
            if len(ocr_batch) >= _OCR_BATCH:
                _flush(ocr_batch)
                ocr_batch = []
        _flush(ocr_batch)
    finally:
        doc.close()

    per_page = (ocr_s / ocr_count) if ocr_count else 0.0
    logger.info("page_texts: %d pages (native=%d, ocr=%d) | render=%.1fs ocr=%.1fs (%.2fs/pg) scale=%.2f threads=%d",
                n, n - ocr_count, ocr_count, render_s, ocr_s, per_page, _RENDER_SCALE, _OCR_THREADS)
    is_scanned = ocr_count > (n - ocr_count)
    return n, texts, is_scanned


def _ocr_one(item: tuple[int, bytes]) -> tuple[int, str]:
    idx, png = item
    return idx, pytesseract.image_to_string(Image.open(io.BytesIO(png)), config="--oem 3 --psm 6")


def select_statement_pages(texts: dict[int, str], page_count: int) -> list[int] | None:
    """Ask the model which pages hold the primary statements. None if it finds none.

    Returns the located pages plus their immediate neighbours (tables span pages),
    0-indexed, capped at ``_MAX_SELECTED``. Raises nothing the caller must handle —
    on any locator error it returns None so the caller can decide (we treat "couldn't
    locate" as needs-review rather than guessing).
    """
    from langchain_core.messages import HumanMessage, SystemMessage
    from .config import build_llm

    # One compact line per page: "[p12] <first 400 chars>". The statement title and
    # column headers live at the top of the page, so the head is enough to identify it.
    lines = []
    for i in range(page_count):
        snippet = " ".join(texts.get(i, "").split())[:_SNIPPET_CHARS]
        lines.append(f"[p{i + 1}] {snippet}")
    document = "\n".join(lines)

    try:
        t = time.perf_counter()
        chain = build_llm().with_structured_output(_StatementPages)
        located = chain.invoke([
            SystemMessage(content=_LOCATOR_SYSTEM),
            HumanMessage(content=document),
        ])
        logger.info("select_statement_pages: locate LLM call %.1fs → %d pages",
                    time.perf_counter() - t, len(located.pages))
    except Exception:
        logger.exception("select_statement_pages: locator LLM call failed")
        return None

    # Model returns 1-indexed page numbers → 0-indexed, keep only valid ones.
    pages = {p - 1 for p in located.pages if 1 <= p <= page_count}
    if not pages:
        return None

    # Neighbours: a statement table or its column of figures can spill onto the next page.
    selected: set[int] = set()
    for p in pages:
        for j in (p - 1, p, p + 1):
            if 0 <= j < page_count:
                selected.add(j)

    return sorted(selected)[:_MAX_SELECTED]


# ── Vision locator ────────────────────────────────────────────────────────────────
# Instead of OCR'ing every page (CPU-bound, ~20x slower on the weak VM) and feeding the
# text to a locate LLM, render low-res page thumbnails and ask Gemini vision directly
# which pages are the statements. One network call replaces OCR + the text locate call;
# on the VM this is ~295s → ~60s, and it reads the pages instead of garbled OCR text.
_VISION_LOCATE_SCALE = float(os.environ.get("VISION_LOCATE_SCALE", "0.35"))  # thumbnail size
_VISION_LOCATE_BATCH = int(os.environ.get("VISION_LOCATE_BATCH", "100"))     # images per call

_LOCATOR_VISION_SYSTEM = """You are shown low-resolution thumbnails of the pages of a UK company's annual report, each preceded by a label "PAGE n".

Return the page numbers that contain the PRIMARY FINANCIAL STATEMENTS of the reporting company:
- Balance Sheet / Statement of Financial Position
- Income Statement / Profit and Loss Account / Statement of Comprehensive Income
- Cash Flow Statement
- Statement of Changes in Equity

Also include the pages of NOTES to the financial statements that break those lines down
(debt, leases, provisions, tax, segment analysis) — up to ~12 note pages.

If the report has both CONSOLIDATED / GROUP and PARENT-COMPANY-ONLY statements, include the
consolidated/group ones (and prefer them). Do not include the contents page, auditor's or
directors' report unless a primary statement is printed on it.

Return the 1-indexed PAGE numbers only."""


def _render_thumbnails(pdf_bytes: bytes, scale: float) -> list[bytes]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    matrix = fitz.Matrix(scale, scale)
    try:
        return [doc[i].get_pixmap(matrix=matrix, colorspace=fitz.csRGB, alpha=False).tobytes("jpeg")
                for i in range(doc.page_count)]
    finally:
        doc.close()


def locate_pages_vision(pdf_bytes: bytes) -> list[int] | None:
    """Locate statement pages by sending page thumbnails to Gemini vision. None if none.

    Returns 0-indexed pages (+ neighbours), capped at ``_MAX_SELECTED``. No OCR — the
    heavy work is the network call, so it's fast even on a weak CPU box.
    """
    from langchain_core.messages import HumanMessage, SystemMessage
    from .config import PROVIDER, build_llm

    t = time.perf_counter()
    imgs = _render_thumbnails(pdf_bytes, _VISION_LOCATE_SCALE)
    n = len(imgs)
    render_s = time.perf_counter() - t

    chain = build_llm().with_structured_output(_StatementPages)
    found: set[int] = set()
    calls = 0
    t_llm = time.perf_counter()
    for start in range(0, n, _VISION_LOCATE_BATCH):
        parts: list[dict] = [{"type": "text", "text": "Identify the financial-statement pages among these thumbnails."}]
        for j, jpg in enumerate(imgs[start:start + _VISION_LOCATE_BATCH]):
            page_no = start + j + 1
            b64 = base64.standard_b64encode(jpg).decode()
            parts.append({"type": "text", "text": f"PAGE {page_no}"})
            if PROVIDER == "google":
                parts.append({"type": "media", "mime_type": "image/jpeg", "data": b64})
            else:
                parts.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}})
        try:
            res = chain.invoke([SystemMessage(content=_LOCATOR_VISION_SYSTEM), HumanMessage(content=parts)])
            found.update(p for p in res.pages if 1 <= p <= n)
            calls += 1
        except Exception:
            logger.exception("locate_pages_vision: batch at page %d failed", start + 1)

    logger.info("locate_pages_vision: %d pages → %d located | render=%.1fs vision=%.1fs (%d call%s)",
                n, len(found), render_s, time.perf_counter() - t_llm, calls, "" if calls == 1 else "s")
    if not found:
        return None

    selected: set[int] = set()
    for p in found:
        p0 = p - 1
        for k in (p0 - 1, p0, p0 + 1):
            if 0 <= k < n:
                selected.add(k)
    return sorted(selected)[:_MAX_SELECTED]


def subset_pdf(pdf_bytes: bytes, page_indices: list[int]) -> bytes:
    """Return a new PDF containing only the given pages, in order."""
    src = fitz.open(stream=pdf_bytes, filetype="pdf")
    out = fitz.open()
    try:
        for i in page_indices:
            out.insert_pdf(src, from_page=i, to_page=i)
        return out.tobytes()
    finally:
        out.close()
        src.close()
