from fastapi import APIRouter, HTTPException, Query
from api.deps import service

router = APIRouter()


@router.get("/search", tags=["Search"])
def search(
    q: str = Query(..., description="Company name or CIK number"),
    limit: int = Query(10, ge=1, le=50),
):
    """
    Search by company name **or** CIK number.
    - Name: ranked match (exact > starts-with > contains)
    - CIK: direct lookup, returns that company immediately
    """
    results = service.search(q, limit=limit)
    if not results:
        raise HTTPException(status_code=404, detail=f"No companies found for '{q}'")
    return results


@router.get("/company/{cik}", tags=["Search"])
def get_company_profile(cik: str):
    """
    Full company profile from SEC EDGAR — name, tickers, SIC, state of
    incorporation, fiscal year end, addresses, phone, EIN.
    """
    try:
        return service.get_company_profile(cik)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
