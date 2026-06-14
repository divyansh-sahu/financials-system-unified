"""
SEC Edgar-specific endpoints — proxy to the Edgar service.
Data not available in Companies House.
"""

from fastapi import APIRouter, HTTPException, Query
from core.clients import edgar_client
from core.router import parse_id

router = APIRouter(prefix="/edgar", tags=["2. Edgar (SEC-specific)"])


def _cik(company_id: str) -> str:
    """Strip sec- prefix and return raw CIK."""
    _, raw = parse_id(company_id)
    return raw


@router.get("/company/{company_id}/submissions")
async def get_submissions(company_id: str):
    """Raw EDGAR submissions JSON — full filing history and company metadata.
    Accepts `sec-0000320193` or bare CIK `0000320193`."""
    async with edgar_client() as c:
        res = await c.get(f"/company/{_cik(company_id)}/submissions")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/filing/{company_id}/{report_id}/documents")
async def list_filing_documents(company_id: str, report_id: str):
    """All documents inside a filing — filenames, types, sizes."""
    async with edgar_client() as c:
        res = await c.get(f"/filing/{_cik(company_id)}/{report_id}/documents")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/filing/{company_id}/{report_id}/raw")
async def get_raw_xbrl(company_id: str, report_id: str):
    """All raw XBRL tags for a filing, exactly as filed with the SEC."""
    async with edgar_client() as c:
        res = await c.get(f"/filing/{_cik(company_id)}/{report_id}/raw")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/filing/{company_id}/{report_id}/mapped")
async def get_mapped_xbrl(company_id: str, report_id: str):
    """Shows which XBRL tag was used for each of our 78 fields."""
    async with edgar_client() as c:
        res = await c.get(f"/filing/{_cik(company_id)}/{report_id}/raw/mapped")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()


@router.get("/taxonomy")
async def get_taxonomy(year: int = Query(2024, description="GAAP taxonomy year")):
    """GAAP XBRL taxonomy — all tags and their definitions for a given year."""
    async with edgar_client() as c:
        res = await c.get("/taxonomy", params={"year": year})
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)
    return res.json()
