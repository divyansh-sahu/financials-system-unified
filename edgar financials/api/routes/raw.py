from fastapi import APIRouter, HTTPException
from api.deps import service

router = APIRouter()


@router.get("/filing/{cik}/{accession_id}/raw", tags=["Raw Data"])
def get_raw(cik: str, accession_id: str):
    """
    All EDGAR company_facts records for this accession, exactly as returned by SEC.
    Every XBRL tag with full records — no filters applied.
    """
    try:
        return service.get_raw(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/filing/{cik}/{accession_id}/raw/filtered", tags=["Raw Data"])
def get_snapshot(cik: str, accession_id: str):
    """
    Raw EDGAR data after applying our filters (accn + annual form + period_end).
    Returns a flat {tag_name: value} dict — one value per tag for this year only.
    This is the input to the taxonomy mapping step.
    """
    try:
        return service.get_snapshot(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/filing/{cik}/{accession_id}/raw/mapped", tags=["Raw Data"])
def get_mapped(cik: str, accession_id: str):
    """
    Taxonomy mapping result: which XBRL tag was resolved for each output field.
    null means no matching tag was found in this filing for that field.
    """
    try:
        return service.get_mapped(cik, accession_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
