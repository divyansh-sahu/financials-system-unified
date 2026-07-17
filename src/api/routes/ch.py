from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from companies_house_service.service import ChService

router = APIRouter(prefix="/ch", tags=["3. Companies House (UK-specific)"])

_svc = ChService()


def _raw(company_number: str) -> str:
    _, raw = parse_id(company_number)
    return raw


@router.get("/company/{company_number}/officers")
async def get_officers(
    company_number: str,
    active_only: bool = Query(False),
):
    """Directors, secretaries, and all officers of the company."""
    try:
        officers = await run_in_threadpool(_svc.get_officers, _raw(company_number), active_only)
        return [o if isinstance(o, dict) else o.model_dump() for o in officers]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/company/{company_number}/beneficial-owners")
async def get_beneficial_owners(company_number: str):
    """Persons with significant control (PSCs) — ultimate beneficial owners."""
    try:
        pscs = await run_in_threadpool(_svc.get_pscs, _raw(company_number))
        return [p if isinstance(p, dict) else p.model_dump() for p in pscs]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/company/{company_number}/filings/all")
async def get_all_filings(
    company_number: str,
    limit: int = Query(100, ge=1, le=500),
):
    """All filings ever made — accounts, confirmations, officer changes, charges."""
    try:
        filings = await run_in_threadpool(_svc.get_filings, _raw(company_number), "", limit)
        results = []
        for f in filings:
            d = f if isinstance(f, dict) else f.model_dump()
            d.pop("download_url", None)
            results.append(d)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
