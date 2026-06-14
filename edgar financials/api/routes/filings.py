from fastapi import APIRouter, HTTPException
from api.deps import service

router = APIRouter()


@router.get("/company/{cik}/filings", tags=["Filings"])
def get_filings(cik: str):
    """
    List all annual filings (10-K / 20-F) for a company, newest first.
    Each item includes an accession_id you can pass to the financials endpoints.
    """
    try:
        filings = service.get_filings(cik)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
    if not filings:
        raise HTTPException(status_code=404, detail=f"No annual filings found for CIK {cik}")
    return filings


@router.get("/company/{cik}/submissions", tags=["Filings"])
def get_submissions(cik: str):
    """Raw EDGAR submissions JSON — company metadata and full filing history."""
    try:
        return service.fetch_submissions(cik)
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))
