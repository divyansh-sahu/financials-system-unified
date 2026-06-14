"""
Companies House-specific endpoints — proxy to the CH service.
Data not available in SEC Edgar.
"""

from fastapi import APIRouter, HTTPException, Query
from core.clients import ch_client, EXTRACTION_TIMEOUT
from core.router import parse_id

router = APIRouter(prefix="/ch", tags=["3. Companies House (UK-specific)"])


def _raw(company_number: str) -> str:
    _, raw = parse_id(company_number)
    return raw


@router.get("/company/{company_number}/officers")
async def get_officers(
    company_number: str,
    active_only: bool = Query(False, description="Return only current officers"),
):
    """Directors, secretaries, and all officers of the company."""
    num = _raw(company_number)
    async with ch_client() as c:
        res = await c.get(f"/company/{num}/officers", params={"active_only": active_only})
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/company/{company_number}/beneficial-owners")
async def get_beneficial_owners(company_number: str):
    """Persons with significant control (PSCs) — ultimate beneficial owners."""
    num = _raw(company_number)
    async with ch_client(EXTRACTION_TIMEOUT) as c:
        res = await c.get(f"/company/{num}/beneficial-owners")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/company/{company_number}/filings/all")
async def get_all_filings(
    company_number: str,
    limit: int = Query(100, ge=1, le=500, description="Max filings to return"),
):
    """All filings ever made — accounts, confirmations, officer changes, charges."""
    num = _raw(company_number)
    async with ch_client(EXTRACTION_TIMEOUT) as c:
        res = await c.get(f"/company/{num}/filings/all", params={"limit": limit})
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    filings = res.json()
    for f in filings:
        f.pop("download_url", None)
    return filings
