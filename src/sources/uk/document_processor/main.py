"""Standalone HTTP service for PDF text extraction and conditional OCR."""

from fastapi import FastAPI, HTTPException, Query, Request

from .scanner import DocumentScanner
from .schemas import DocumentIndex, ServiceHealth


_MAX_PDF_BYTES = 50 * 1024 * 1024
_scanner = DocumentScanner()

app = FastAPI(
    title="Document Processor API",
    version="1.0.0",
    description="Page-preserving native-text and OCR indexer for PDF documents.",
)


@app.get("/health", response_model=ServiceHealth, include_in_schema=False)
def health() -> ServiceHealth:
    return ServiceHealth()


@app.post("/v1/documents/scan", response_model=DocumentIndex)
async def scan_document(
    request: Request,
    include_words: bool = Query(False, description="Include word-level bounding boxes in the response."),
    page_start: int = Query(1, ge=1, description="First PDF page to scan (one-indexed)."),
    page_end: int | None = Query(None, ge=1, description="Last PDF page to scan, inclusive."),
) -> DocumentIndex:
    """Scan a raw application/pdf request body into a page-level text index."""
    content_type = request.headers.get("content-type", "").split(";", 1)[0].lower()
    if content_type and content_type != "application/pdf":
        raise HTTPException(status_code=415, detail="Send the PDF as an application/pdf request body.")

    pdf_bytes = await request.body()
    if len(pdf_bytes) > _MAX_PDF_BYTES:
        raise HTTPException(status_code=413, detail="PDF exceeds the 50 MB service limit.")
    try:
        return _scanner.scan_pdf(
            pdf_bytes,
            include_words=include_words,
            page_start=page_start,
            page_end=page_end,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
