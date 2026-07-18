"""PDF page scanner: native text first, OCR only when necessary.

This module deliberately does not infer financial values.  It creates a
searchable, page-preserving document index for downstream extraction systems.
"""

from __future__ import annotations

import io
import re

import fitz
import pytesseract
from PIL import Image
from pytesseract import Output

from .schemas import DocumentIndex, PageIndex, Word


_NUMERIC_TOKEN = re.compile(r"(?<!\w)[(\-]?\d[\d,.]*(?:\))?(?!\w)")
def _usable_native_text(text: str) -> bool:
    """Avoid OCR for genuine text PDFs but reject empty/garbled extraction."""
    words = re.findall(r"[A-Za-z]{2,}", text)
    return len(text.strip()) >= 80 and len(words) >= 12


class DocumentScanner:
    """Create a reusable page index from a PDF byte stream."""

    def __init__(self, render_scale: float = 1.25):
        self._matrix = fitz.Matrix(render_scale, render_scale)

    def scan_pdf(
        self,
        pdf_bytes: bytes,
        include_words: bool = False,
        page_start: int = 1,
        page_end: int | None = None,
    ) -> DocumentIndex:
        if not pdf_bytes:
            raise ValueError("PDF body is empty")

        try:
            document = fitz.open(stream=pdf_bytes, filetype="pdf")
        except Exception as exc:
            raise ValueError("Request body is not a readable PDF") from exc

        total_pages = len(document)
        if page_start < 1 or page_start > total_pages:
            document.close()
            raise ValueError(f"page_start must be between 1 and {total_pages}")
        selected_end = min(page_end or total_pages, total_pages)
        if selected_end < page_start:
            document.close()
            raise ValueError("page_end must be greater than or equal to page_start")

        pages: list[PageIndex] = []
        native_count = 0
        ocr_count = 0
        try:
            for page_number in range(page_start, selected_end + 1):
                page = document[page_number - 1]
                native_text = page.get_text("text").strip()
                if _usable_native_text(native_text):
                    native_count += 1
                    words = self._native_words(page) if include_words else None
                    pages.append(self._page_index(
                        page_number, native_text, "native", None,
                        int(page.rect.width), int(page.rect.height), words,
                    ))
                else:
                    ocr_count += 1
                    text, confidence, width, height, words = self._ocr_page(page, include_words)
                    pages.append(self._page_index(
                        page_number, text, "ocr", confidence, width, height, words,
                    ))
        finally:
            document.close()

        return DocumentIndex(
            document_page_count=total_pages,
            page_count=len(pages),
            native_text_pages=native_count,
            ocr_pages=ocr_count,
            pages=pages,
        )

    def _page_index(
        self,
        page_number: int,
        text: str,
        source: str,
        confidence: float | None,
        width: int,
        height: int,
        words: list[Word] | None,
    ) -> PageIndex:
        return PageIndex(
            page_number=page_number,
            text=text,
            text_source=source,
            ocr_confidence=confidence,
            width=width,
            height=height,
            numeric_token_count=len(_NUMERIC_TOKEN.findall(text)),
            words=words,
        )

    def _native_words(self, page: fitz.Page) -> list[Word]:
        return [
            Word(text=text, x=int(x0), y=int(y0), width=int(x1 - x0), height=int(y1 - y0))
            for x0, y0, x1, y1, text, *_ in page.get_text("words")
            if text.strip()
        ]

    def _ocr_page(self, page: fitz.Page, include_words: bool) -> tuple[str, float | None, int, int, list[Word] | None]:
        pixmap = page.get_pixmap(matrix=self._matrix, colorspace=fitz.csRGB, alpha=False)
        image = Image.open(io.BytesIO(pixmap.tobytes("png")))
        data = pytesseract.image_to_data(image, output_type=Output.DICT, config="--oem 3 --psm 6")

        text_parts: list[str] = []
        confidences: list[float] = []
        words: list[Word] | None = [] if include_words else None
        for index, raw in enumerate(data["text"]):
            token = raw.strip()
            if not token:
                continue
            confidence = self._parse_confidence(data["conf"][index])
            text_parts.append(token)
            if confidence is not None:
                confidences.append(confidence)
            if words is not None:
                words.append(Word(
                    text=token,
                    x=int(data["left"][index]),
                    y=int(data["top"][index]),
                    width=int(data["width"][index]),
                    height=int(data["height"][index]),
                    confidence=confidence,
                ))

        mean_confidence = sum(confidences) / len(confidences) if confidences else None
        return " ".join(text_parts), mean_confidence, image.width, image.height, words

    @staticmethod
    def _parse_confidence(value: str | int | float) -> float | None:
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            return None
        return parsed if parsed >= 0 else None
