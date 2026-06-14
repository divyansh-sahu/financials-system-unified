from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response, RedirectResponse
from ch.service import ChService

router   = APIRouter()
_service: ChService | None = None


def _svc() -> ChService:
    global _service
    if _service is None:
        try:
            _service = ChService()
        except ValueError as e:
            raise HTTPException(status_code=503, detail=str(e))
    return _service


# ══════════════════════════════════════════════════════════════════════════════
# Section 1 — COMPANY SEARCH & PROFILE
# ══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/search",
    tags=["1. Company Search & Profile"],
    summary="Search companies by name or number",
)
def search_company(
    q: str = Query(..., description="Company name or registration number"),
    limit: int = Query(10, ge=1, le=40),
):
    """
    Search for a UK company by name or Companies House number.
    Returns **company_number** — needed for all other endpoints.
    """
    try:
        results = _svc().search(q, limit=limit)
        if not results:
            raise HTTPException(status_code=404, detail=f"No companies found for '{q}'")
        return results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}",
    tags=["1. Company Search & Profile"],
    summary="Get company profile",
)
def get_company_profile(company_number: str):
    """
    Full company profile — registered name, address, SIC codes, status,
    and last accounts date.
    """
    try:
        return _svc().get_company(company_number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/officers",
    tags=["1. Company Search & Profile"],
    summary="Get directors and officers",
)
def get_company_officers(
    company_number: str,
    active_only: bool = Query(False, description="Return only current officers"),
):
    """All directors, secretaries, and officers. Use active_only=true for current only."""
    try:
        return _svc().get_officers(company_number, active_only=active_only)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/beneficial-owners",
    tags=["1. Company Search & Profile"],
    summary="Get beneficial owners (PSCs)",
)
def get_beneficial_owners(company_number: str):
    """Persons with significant control — who ultimately owns or controls the company."""
    try:
        return _svc().get_pscs(company_number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
# Section 2 — FILINGS
# ══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/company/{company_number}/filings/accounts",
    tags=["2. Filings"],
    summary="Get accounts filings (financial statements only)",
)
def get_accounts_filings(company_number: str, request: Request):
    """
    Returns only the annual accounts filings — the ones containing financial statements.
    Each result has a **transaction_id**, a **view_url** to open on Companies House,
    and a **download_url** to fetch the document through this API.
    Use the transaction_id in Section 3 to extract structured financial data.
    """
    try:
        base_url = str(request.base_url).rstrip("/")
        return _svc().get_accounts_filings(company_number, base_url=base_url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/filings/all",
    tags=["2. Filings"],
    summary="Get all filings (accounts, officer changes, confirmations, etc.)",
)
def get_all_filings(
    company_number: str,
    request: Request,
    limit: int = Query(100, ge=1, le=500, description="Max filings to return"),
):
    """
    Every document ever filed by this company — accounts, confirmation statements,
    officer appointments, charges, and more. Newest first.
    """
    try:
        base_url = str(request.base_url).rstrip("/")
        return _svc().get_filings(company_number, base_url=base_url, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ══════════════════════════════════════════════════════════════════════════════
# Section 3 — FINANCIAL STATEMENTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get(
    "/company/{company_number}/financial-statements",
    tags=["3. Financial Statements"],
    summary="Get all financial statements for a company",
)
def get_all_financial_statements(
    company_number: str,
    years: int = Query(5, ge=1, le=20, description="How many years back to fetch"),
):
    """
    All annual financial statements in one call — income statement, balance sheet,
    and cash flow for each year. Returns newest → oldest.
    """
    try:
        return _svc().get_financials(company_number, max_filings=years)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/financial-statements/{transaction_id}",
    tags=["3. Financial Statements"],
    summary="Get financial statements for a specific filing",
)
def get_financial_statements_by_filing(company_number: str, transaction_id: str, request: Request):
    """
    Paste the **company_number** and **transaction_id** from the Filings section
    to get structured financial data for that specific filing year.
    Returns income statement, balance sheet, and cash flow.
    If the document is PDF-only, returns filing info with a download link and a note.
    """
    try:
        base_url = str(request.base_url).rstrip("/")
        result = _svc().get_filing_financials(company_number, transaction_id, base_url=base_url)
        if result is None:
            raise HTTPException(status_code=404, detail="Filing not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/financial-statements/{transaction_id}/download-url",
    tags=["3. Financial Statements"],
    summary="Get direct download link for the original filing document",
)
def get_document_download_url(
    company_number: str,
    transaction_id: str,
    fmt: str = Query("pdf", description="Format: 'pdf' or 'html'"),
):
    """
    Returns the direct pre-signed URL to download the original filing document from Companies House.
    The link can be opened directly in a browser — no authentication needed.
    **Note:** Links expire after ~60 seconds, so open immediately.
    """
    try:
        url = _svc().get_document_url(company_number, transaction_id, fmt)
        if not url:
            raise HTTPException(status_code=404, detail="Document not available for this filing")
        return {"download_url": url, "expires_in_seconds": 60, "format": fmt}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/financial-statements/{transaction_id}/download",
    tags=["3. Financial Statements"],
    summary="Download the original filing document",
)
def download_filing_document(
    company_number: str,
    transaction_id: str,
    fmt: str = Query("pdf", description="Format: 'pdf' or 'html'"),
):
    """Redirects to the pre-signed S3 URL — open directly in browser or curl -L."""
    try:
        url = _svc().get_document_url(company_number, transaction_id, fmt)
        if not url:
            raise HTTPException(status_code=404, detail="Document not available for this filing")
        return RedirectResponse(url=url, status_code=302)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get(
    "/company/{company_number}/financial-statements/{transaction_id}/view",
    tags=["3. Financial Statements"],
    summary="View the original filing on Companies House website",
)
def view_filing_on_companies_house(company_number: str, transaction_id: str):
    """Redirects to the Companies House web viewer for this specific filing document."""
    url = (
        f"https://find-and-update.company-information.service.gov.uk"
        f"/company/{company_number}/filing-history/{transaction_id}/document?format=webreader"
    )
    return RedirectResponse(url=url)
