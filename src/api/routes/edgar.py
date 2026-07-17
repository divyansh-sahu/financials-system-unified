from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from sec_service.service import EdgarService

router = APIRouter(prefix="/edgar", tags=["2. Edgar (SEC-specific)"])

_svc = EdgarService()


def _cik(company_id: str) -> str:
    _, raw = parse_id(company_id)
    return raw


@router.get("/company/{company_id}/submissions")
async def get_submissions(company_id: str):
    """Raw EDGAR submissions JSON — full filing history and company metadata."""
    try:
        return await run_in_threadpool(_svc.fetch_submissions, _cik(company_id))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/filing/{company_id}/{report_id}/documents")
async def list_filing_documents(company_id: str, report_id: str):
    """All documents inside a filing — filenames, types, sizes."""
    try:
        return await run_in_threadpool(_svc.get_filing_index, _cik(company_id), report_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/filing/{company_id}/{report_id}/raw")
async def get_raw_xbrl(company_id: str, report_id: str):
    """All raw XBRL tags for a filing, exactly as filed with the SEC."""
    try:
        return await run_in_threadpool(_svc.get_raw, _cik(company_id), report_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/filing/{company_id}/{report_id}/mapped")
async def get_mapped_xbrl(company_id: str, report_id: str):
    """Shows which XBRL tag was used for each of our 78 fields."""
    try:
        return await run_in_threadpool(_svc.get_mapped, _cik(company_id), report_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/taxonomy")
async def get_taxonomy(year: int = Query(2024, description="GAAP taxonomy year")):
    """GAAP XBRL taxonomy — all tags and their definitions for a given year."""
    try:
        return await run_in_threadpool(_svc.gaap_tags_for_year, year)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
