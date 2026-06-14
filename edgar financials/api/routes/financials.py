from fastapi import APIRouter, HTTPException
from api.deps import service

router = APIRouter()


@router.get("/filing/{cik}/{accession_id}", tags=["Financials"])
def get_filing_financials(cik: str, accession_id: str):
    """
    Structured financials for one specific filing.
    Returns income statement, balance sheet, and cash flow for that year.
    """
    try:
        return service.get_filing_financials(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/company/{cik}/financials", tags=["Financials"])
def get_all_financials(cik: str):
    """
    All annual filings for a company with full structured financials.
    2 EDGAR API calls total regardless of filing count.
    Returns list ordered newest → oldest.
    """
    try:
        return service.get_all_financials(cik)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
