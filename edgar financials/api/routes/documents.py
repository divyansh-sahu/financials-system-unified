from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from api.deps import service

router = APIRouter()


@router.get("/filing/{cik}/{accession_id}/documents", tags=["Documents"])
def list_filing_documents(cik: str, accession_id: str):
    """
    List all documents inside a filing.
    Shows filename, type, description, and size for each document.
    """
    try:
        return service.get_filing_index(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/filing/{cik}/{accession_id}/download", tags=["Documents"])
def download_filing(
    cik: str,
    accession_id: str,
    format: str = Query("html", description="'html' or 'pdf'"),
):
    """
    Download the filing document.
    - format=html (default) — inline XBRL HTML exactly as filed with the SEC
    - format=pdf            — PDF if included; falls back to HTML otherwise
    """
    try:
        content, filename, media_type = service.download_document(cik, accession_id, format)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    return Response(
        content=content if isinstance(content, bytes) else content.encode("utf-8"),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/filing/{cik}/{accession_id}/document-url", tags=["Documents"])
def get_document_url(
    cik: str,
    accession_id: str,
    fmt: str = Query("html", description="'html' or 'pdf'"),
):
    """Direct URL to the filing document on SEC.gov — no download, just the link."""
    try:
        url = service.get_document_url(cik, accession_id, fmt)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not url:
        raise HTTPException(status_code=404, detail="Document URL not found")
    return {"document_url": url}


@router.get("/filing/{cik}/{accession_id}/viewer", tags=["Documents"])
def get_viewer_url(cik: str, accession_id: str):
    """Returns the SEC EDGAR filing index URL. Open in a browser to see all documents."""
    try:
        url = service.get_viewer_url(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    return {"viewer_url": url}
