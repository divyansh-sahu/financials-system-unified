"""
Companies House API routes.

All endpoints are under /ch/... prefix.
Mirrors the pattern of the EDGAR routes.
"""

from fastapi import APIRouter, HTTPException, Query
from ch.service import ChService

router  = APIRouter(prefix="/ch", tags=["Companies House"])
_service: ChService | None = None


def _svc() -> ChService:
    global _service
    if _service is None:
        try:
            _service = ChService()
        except ValueError as e:
            raise HTTPException(status_code=503, detail=str(e))
    return _service


# ── Search ────────────────────────────────────────────────────────────────────

@router.get("/search")
def search_companies(
    q: str = Query(..., description="Company name or number"),
    limit: int = Query(20, ge=1, le=40),
):
    """
    Search Companies House by company name or number.
    Returns a list of matching company profiles.
    """
    try:
        return _svc().search(q, limit=limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Company profile ───────────────────────────────────────────────────────────

@router.get("/company/{number}")
def get_company(number: str):
    """
    Full company profile: registered address, SIC codes, status, accounts info.
    """
    try:
        return _svc().get_company(number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Filing history ────────────────────────────────────────────────────────────

@router.get("/company/{number}/filings")
def get_filings(number: str):
    """All filings for a company (newest first)."""
    try:
        return _svc().get_filings(number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/company/{number}/accounts")
def get_accounts_filings(number: str):
    """Annual accounts filings only (newest first)."""
    try:
        return _svc().get_accounts_filings(number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Officers ──────────────────────────────────────────────────────────────────

@router.get("/company/{number}/officers")
def get_officers(
    number: str,
    active_only: bool = Query(False, description="Return only current officers"),
):
    """Directors, secretaries, and other officers."""
    try:
        return _svc().get_officers(number, active_only=active_only)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Persons with Significant Control ─────────────────────────────────────────

@router.get("/company/{number}/pscs")
def get_pscs(number: str):
    """Persons with significant control (beneficial owners)."""
    try:
        return _svc().get_pscs(number)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Financials ────────────────────────────────────────────────────────────────

@router.get("/company/{number}/financials")
def get_financials(
    number: str,
    max_filings: int = Query(5, ge=1, le=20, description="Number of years to fetch"),
):
    """
    Structured financials from iXBRL annual accounts.
    Downloads and parses the actual filed documents.
    Same 78-field output schema as the EDGAR financials API.
    """
    try:
        return _svc().get_financials(number, max_filings=max_filings)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/company/{number}/financials/latest")
def get_latest_financials(number: str):
    """Most recent annual accounts — income statement, balance sheet, cash flow."""
    try:
        result = _svc().get_latest_financials(number)
        if result is None:
            raise HTTPException(status_code=404, detail="No accounts found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Document download ─────────────────────────────────────────────────────────

@router.get("/company/{number}/accounts/{transaction_id}/download")
def download_accounts(
    number: str,
    transaction_id: str,
    fmt: str = Query("html", description="Format: 'html' or 'pdf'"),
):
    """Download the raw accounts document (iXBRL HTML or PDF)."""
    from fastapi.responses import Response
    try:
        content, media_type = _svc().download_accounts(number, transaction_id, fmt)
        if isinstance(content, str):
            content = content.encode()
        return Response(content=content, media_type=media_type)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
