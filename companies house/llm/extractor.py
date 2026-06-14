"""PDF financial extractor — 4-step pipeline.

Step 1: pdfplumber  → text extraction (text-selectable PDFs, free)
Step 2: OCR         → pytesseract on pymupdf-rendered images (scanned PDFs)
Step 3: Classify    → tag each page as income_stmt / balance_sheet / cash_flow / notes
Step 4: LLM         → send only the 4 financial sections as text (cheap, ~10k tokens)
Fallback:           → full PDF as base64 to Claude vision (only if confidence=needs_full)
"""

import base64
import io
import re

import pdfplumber
from langchain_core.messages import HumanMessage, SystemMessage

from .config import build_llm, API_KEY, MODEL, PROVIDER
from .prompts import SYSTEM_PROMPT, extraction_user_prompt, full_doc_user_prompt
from .schemas import ExtractedFinancials, ExtractionConfidence


# ── Section classifiers ───────────────────────────────────────────────────────

# Section title must appear as its own standalone line in OCR output.
# This rules out auditor/directors reports which reference "Income Statement"
# embedded in prose sentences — those are never standalone lines.
_TITLE_PATTERNS: dict[str, list[str]] = {
    "income_stmt": [
        "income statement",
        "profit and loss account",
        "statement of comprehensive income",
        "statement of profit",
    ],
    "balance_sheet": [
        "balance sheet",
        "statement of financial position",
        "statement of changes in equity",   # has dividends_paid, equity movements
        "statement of change in equity",
    ],
    "cash_flow": [
        "cash flow statement",
        "statement of cash flows",
        "statement of cash flow",
    ],
    "notes": [
        "notes to the financial statements",
        "notes to the accounts",
        "notes to financial statements",
    ],
}

# Fallback body-match: keyword anywhere, but ALSO requires table-like numeric density.
# Used when OCR is too noisy to produce clean line breaks.
_BODY_PATTERNS: dict[str, list[str]] = {
    "income_stmt": ["profit before tax", "income tax expense", "employee costs"],
    "balance_sheet": ["total assets", "total equity", "shareholders' funds", "net assets"],
    "cash_flow": ["cash flows from operating", "net cash generated"],
    "notes": ["accounting policies", "significant accounting policies"],
}

# Max note pages to include (notes can run 10+ pages; cap to keep tokens down)
_MAX_NOTE_PAGES = 6

_NUMBER_RE = re.compile(r"\b\d[\d,]+\b")


def _has_numeric_density(text: str, min_numbers: int = 5) -> bool:
    """True if the page looks like a financial table (enough distinct numbers)."""
    return len(_NUMBER_RE.findall(text)) >= min_numbers


def _classify_page(text: str) -> str | None:
    """
    Return section label for a page, or None if not a financial statement page.

    Primary: section title appears as a standalone line (e.g. 'INCOME STATEMENT').
    Fallback: keyword anywhere in body + table-like numeric content.
    """
    lower = text.lower()
    lines = [ln.strip() for ln in lower.split("\n") if ln.strip()]

    # Primary — section header as its own line
    for section, patterns in _TITLE_PATTERNS.items():
        for line in lines:
            if any(line == p or line.startswith(p) for p in patterns):
                return section

    # Fallback — keyword in body + numeric density (catches noisy OCR pages)
    if _has_numeric_density(text):
        for section, patterns in _BODY_PATTERNS.items():
            if any(p in lower for p in patterns):
                return section

    return None


class PdfFinancialExtractor:

    def __init__(self):
        self._chain = build_llm().with_structured_output(ExtractedFinancials)

    def extract(self, pdf_bytes: bytes, period_end: str = "") -> ExtractedFinancials:
        # Step 1: pdfplumber text extraction
        pages = self._extract_text_pages(pdf_bytes)

        total_chars = sum(len(p["text"]) for p in pages)

        # Scanned PDF — send directly to LLM (no OCR, it reads PDFs natively)
        if total_chars < 200:
            return self._call_full_pdf(pdf_bytes, full_doc_user_prompt(period_end))

        # Step 2: classify pages into financial sections
        sections = self._classify_pages(pages)

        # Step 3: send focused text to LLM
        focused_text = self._build_section_text(sections)
        result = self._call_text(focused_text, extraction_user_prompt(period_end))

        # Fallback: send full PDF if LLM needs more context
        if result.confidence == ExtractionConfidence.NEEDS_FULL:
            result = self._call_full_pdf(pdf_bytes, full_doc_user_prompt(period_end))

        return result

    # ── Private ───────────────────────────────────────────────────────────────

    def _extract_text_pages(self, pdf_bytes: bytes) -> list[dict]:
        pages = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for i, page in enumerate(pdf.pages):
                pages.append({
                    "idx": i,
                    "page": i + 1,
                    "text": page.extract_text() or "",
                })
        return pages

    def _classify_pages(self, pages: list[dict]) -> dict[str, list[dict]]:
        """
        Tag each page with a section label.
        Returns dict: section → list of page dicts, in document order.
        """
        sections: dict[str, list[dict]] = {
            "income_stmt": [],
            "balance_sheet": [],
            "cash_flow": [],
            "notes": [],
        }
        for p in pages:
            label = _classify_page(p["text"])
            if label:
                # Include adjacent page for context (tables often span pages)
                sections[label].append(p)

        # Deduplicate while preserving order
        for label in sections:
            seen: set[int] = set()
            deduped = []
            for p in sections[label]:
                if p["idx"] not in seen:
                    seen.add(p["idx"])
                    deduped.append(p)
            sections[label] = deduped

        # Cap notes to avoid token explosion
        sections["notes"] = sections["notes"][:_MAX_NOTE_PAGES]

        return sections

    def _build_section_text(self, sections: dict[str, list[dict]]) -> str:
        """Concatenate classified pages in a labelled, structured format."""
        headers = {
            "income_stmt":  "=== INCOME STATEMENT ===",
            "balance_sheet": "=== BALANCE SHEET ===",
            "cash_flow":    "=== CASH FLOW STATEMENT ===",
            "notes":        "=== NOTES TO FINANCIAL STATEMENTS ===",
        }
        parts: list[str] = []
        for section, label in headers.items():
            page_list = sections.get(section, [])
            if not page_list:
                continue
            block = f"{label}\n"
            for p in page_list:
                block += f"\n--- Page {p['page']} ---\n{p['text']}"
            parts.append(block)

        return "\n\n".join(parts) if parts else ""

    def _call_text(self, text: str, user_prompt: str) -> ExtractedFinancials:
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"{user_prompt}\n\n{text}"),
        ]
        return self._chain.invoke(messages)

    def _call_full_pdf(self, pdf_bytes: bytes, user_prompt: str) -> ExtractedFinancials:
        """Last resort: full PDF as base64 (vision fallback)."""
        pdf_b64 = base64.standard_b64encode(pdf_bytes).decode()
        if PROVIDER == "google":
            content = [
                {"type": "media", "mime_type": "application/pdf", "data": pdf_b64},
                {"type": "text", "text": user_prompt},
            ]
        else:
            content = [
                {
                    "type": "document",
                    "source": {"type": "base64", "media_type": "application/pdf", "data": pdf_b64},
                },
                {"type": "text", "text": user_prompt},
            ]
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=content),
        ]
        return self._chain.invoke(messages)
