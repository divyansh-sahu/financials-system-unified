"""Public contract for the document-processing service."""

from typing import Literal

from pydantic import BaseModel, Field


class Word(BaseModel):
    """A word and its bounding box in page-image pixels."""

    text: str
    x: int
    y: int
    width: int
    height: int
    confidence: float | None = None


class PageIndex(BaseModel):
    page_number: int
    text: str
    text_source: Literal["native", "ocr"]
    ocr_confidence: float | None = None
    width: int
    height: int
    numeric_token_count: int
    words: list[Word] | None = None


class DocumentIndex(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    document_page_count: int = Field(description="Total pages in the source PDF.")
    page_count: int
    native_text_pages: int
    ocr_pages: int
    pages: list[PageIndex]


class ServiceHealth(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["document-processor"] = "document-processor"
