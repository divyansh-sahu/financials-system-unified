from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from sec_service.service import EdgarService
from companies_house_service.service import ChService

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()


@router.get("/filing/{company_id}/{report_id}", tags=["1. Unified"])
async def get_filing_financials(
    company_id: str,
    report_id: str,
    refresh: bool = Query(False, description="Bypass cache and re-extract from source"),
):
    """Structured financials for one filing — income statement, balance sheet, cash flow.

    Companies House filings are extracted by the agentic pipeline and returned in the
    nested canonical shape (base currency units, with status/confidence/validation).
    """
    src, raw_id = parse_id(company_id)

    try:
        if src == "edgar":
            # SEC → deterministic XBRL extraction mapped to the shared canonical shape.
            result = await run_in_threadpool(
                _edgar_svc.get_filing_financials_canonical, raw_id, report_id
            )
        else:
            # Companies House → agentic extractor. Returns the final response dict already.
            result = await run_in_threadpool(
                _ch_svc.get_filing_financials_agentic, raw_id, report_id, refresh
            )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if result is None:
        raise HTTPException(status_code=404, detail="Filing not found")

    return result  # unified canonical shape for both sources


@router.get("/filing/{company_id}/{report_id}/raw", tags=["1. Unified"])
async def get_raw_filing(company_id: str, report_id: str):
    """All financial tags from the filing grouped by year — current + prior year comparatives."""
    src, raw_id = parse_id(company_id)

    try:
        if src == "edgar":
            result = await run_in_threadpool(_edgar_svc.get_raw_by_year, raw_id, report_id)
        else:
            result = await run_in_threadpool(_ch_svc.get_raw_filing, raw_id, report_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Raw tags unavailable — this is a PDF-only filing with no iXBRL data and no cached LLM extraction. Call /filing/{id}/{report_id} first to trigger extraction, then retry.",
        )

    src_id = f"sec-{result['cik']}" if src == "edgar" else f"chs-{result['company_number']}"
    return {
        "company_id":   src_id,
        "source":       "edgar" if src == "edgar" else "companies_house",
        "report_id":    report_id,
        "period_end":   result.get("period_end", ""),
        "filed_date":   result.get("filed_date", ""),
        "form":         result.get("form", ""),
        "currency":     result.get("currency", ""),
        "extraction":   result.get("source", ""),
        "years":        result.get("years", {}),
    }


@router.get("/filing/{company_id}/{report_id}/download", tags=["1. Unified"])
async def download_filing(company_id: str, report_id: str):
    """Returns a direct link to the filing document (PDF for CH, HTML for Edgar)."""
    src, raw_id = parse_id(company_id)

    try:
        if src == "edgar":
            url = await run_in_threadpool(_edgar_svc.get_document_url, raw_id, report_id, "html")
        else:
            url = await run_in_threadpool(_ch_svc.get_document_url, raw_id, report_id, "pdf")
            if not url:
                url = await run_in_threadpool(_ch_svc.get_document_url, raw_id, report_id, "html")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    if not url:
        raise HTTPException(status_code=404, detail="No document available for this filing")
    return {"download_url": url}


@router.get("/filing/{company_id}/{report_id}/view", tags=["1. Unified"])
async def view_filing(company_id: str, report_id: str):
    """Returns a link to view the filing online."""
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        url = _edgar_svc.get_viewer_url(raw_id, report_id)
    else:
        url = f"https://find-and-update.company-information.service.gov.uk/company/{raw_id}/filing-history"

    return {"view_url": url}
