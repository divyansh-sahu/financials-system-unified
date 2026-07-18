"""Locate the primary financial-statement pages in a large filing.

Big filings (bank/insurer/group reports can run to hundreds of scanned pages) can't
be sent to the model whole — too large, too slow. This module finds the pages that
actually contain the balance sheet / P&L / cash flow so the pipeline can send only
those.

Approach:
  1. Get per-page text — native text where the page has a text layer, OCR otherwise.
     OCR runs across threads (pytesseract shells out to the tesseract binary, which
     releases the GIL), so hundreds of pages take seconds, not minutes.
  2. Score each page by financial-statement keywords + numeric density.
  3. Return the top pages plus their immediate neighbours (statement tables span pages).

For scanned pages the OCR text is only used to *locate* — the actual figures are read
by the model from the page images, so garbled OCR numbers don't matter here.
"""

from __future__ import annotations

import io
import re
from concurrent.futures import ThreadPoolExecutor

import fitz
import pytesseract
from PIL import Image

_STATEMENT_KEYWORDS = (
    "balance sheet", "statement of financial position",
    "profit and loss account", "income statement",
    "statement of comprehensive income", "statement of profit or loss",
    "cash flow statement", "statement of cash flows", "statement of cash flow",
    "total assets", "total equity", "net assets", "shareholders' funds",
    "turnover", "profit before tax", "operating profit",
    "net current assets", "called up share capital", "net cash",
)
_NOTES_KEYWORDS = (
    "notes to the financial statements", "notes to the accounts",
    "accounting policies", "notes forming part",
)
_NUMBER = re.compile(r"\d[\d,.]{2,}")
_NATIVE_MIN_CHARS = 80          # below this a page is treated as scanned → OCR
_RENDER_SCALE = 1.0            # locate only needs readable titles, not fidelity
_OCR_BATCH = 48                # render+OCR in batches to bound memory
_MIN_KEYWORDS = 1
_MIN_NUMBERS = 6
_MAX_STATEMENT_PAGES = 18      # cap the primary-statement selection
_MAX_NOTES_PAGES = 12         # cap the trailing notes selection


def page_texts(pdf_bytes: bytes) -> tuple[int, dict[int, str], bool]:
    """Return (page_count, {page_index: text}, is_scanned).

    Native-text pages are read directly; scanned pages are OCR'd in parallel batches.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    n = doc.page_count
    matrix = fitz.Matrix(_RENDER_SCALE, _RENDER_SCALE)

    texts: dict[int, str] = {}
    ocr_batch: list[tuple[int, bytes]] = []
    ocr_count = 0

    def _flush(batch: list[tuple[int, bytes]]) -> None:
        if not batch:
            return
        with ThreadPoolExecutor(max_workers=8) as pool:
            for idx, txt in pool.map(_ocr_one, batch):
                texts[idx] = txt

    try:
        for i in range(n):
            native = doc[i].get_text("text")
            if len(native.strip()) >= _NATIVE_MIN_CHARS:
                texts[i] = native
                continue
            ocr_count += 1
            png = doc[i].get_pixmap(matrix=matrix, colorspace=fitz.csRGB, alpha=False).tobytes("png")
            ocr_batch.append((i, png))
            if len(ocr_batch) >= _OCR_BATCH:
                _flush(ocr_batch)
                ocr_batch = []
        _flush(ocr_batch)
    finally:
        doc.close()

    is_scanned = ocr_count > (n - ocr_count)
    return n, texts, is_scanned


def _ocr_one(item: tuple[int, bytes]) -> tuple[int, str]:
    idx, png = item
    return idx, pytesseract.image_to_string(Image.open(io.BytesIO(png)), config="--oem 3 --psm 6")


def select_statement_pages(texts: dict[int, str], page_count: int) -> list[int] | None:
    """Return the pages worth sending to the model, or None if no statements found.

    Selection = the primary-statement pages (+ their neighbours, since tables span
    pages) plus a capped run of the notes pages that follow them. Pages that mention
    "consolidated" are boosted so a group's consolidated statements win over the
    parent-only ones.
    """
    scores: dict[int, int] = {}
    for i in range(page_count):
        low = texts.get(i, "").lower()
        keywords = sum(1 for k in _STATEMENT_KEYWORDS if k in low)
        numbers = len(_NUMBER.findall(low))
        if keywords >= _MIN_KEYWORDS and numbers >= _MIN_NUMBERS:
            score = keywords * 100 + min(numbers, 60)
            if "consolidated" in low or "group" in low:
                score += 250      # prefer consolidated/group statements over parent-only
            scores[i] = score

    if not scores:
        return None

    top = sorted(scores, key=lambda i: -scores[i])[:_MAX_STATEMENT_PAGES]
    statement_pages: set[int] = set()
    for i in top:
        for j in (i - 1, i, i + 1):        # tables span pages
            if 0 <= j < page_count:
                statement_pages.add(j)

    # Notes: the numeric pages immediately following each statement break down the
    # statement lines (debt, leases, provisions). Anchor to every statement page so a
    # group's notes are caught even when consolidated and parent statements are apart.
    notes: set[int] = set()
    for s in sorted(statement_pages):
        for i in range(s + 1, min(s + 1 + 6, page_count)):
            if i in statement_pages or i in notes:
                continue
            low = texts.get(i, "").lower()
            if any(k in low for k in _NOTES_KEYWORDS) or len(_NUMBER.findall(low)) >= _MIN_NUMBERS:
                notes.add(i)
            if len(notes) >= _MAX_NOTES_PAGES:
                break
        if len(notes) >= _MAX_NOTES_PAGES:
            break

    return sorted(statement_pages | notes)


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
