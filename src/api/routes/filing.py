from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse
from api.id_router import parse_id
from api import job_store
from sec_service.service import EdgarService
from companies_house_service.service import ChService

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()

# A Companies House filing is "large" (queue it) above either of these. The decision is
# made up front from CH metadata (page count / size) — no download — so the caller learns
# immediately whether it gets a result or a job. SEC (XBRL) is always fast and never queued.
_LARGE_PAGES = 120
_LARGE_BYTES = 15 * 1024 * 1024   # 15 MB
_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="ch-extract")


@router.get("/filing/{company_id}/{report_id}", tags=["1. Unified"])
async def get_filing_financials(
    company_id: str,
    report_id: str,
    refresh: bool = Query(False, description="Bypass cache and re-extract from source"),
):
    """Structured financials for one filing — unified canonical shape (base currency units).

    SEC returns instantly (XBRL). Companies House returns instantly if cached. Otherwise
    the filing's size is checked from CH metadata: small filings extract synchronously
    (~up to a minute); large ones (> ~120 pages / 15 MB) return a 202 with a `job_id` to
    poll at /extract-jobs/{job_id}, and the extraction runs in the background.
    """
    src, raw_id = parse_id(company_id)

    # ── SEC — always fast, synchronous ──────────────────────────────────────────
    if src == "edgar":
        try:
            result = await run_in_threadpool(_edgar_svc.get_filing_financials_canonical, raw_id, report_id)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))
        if result is None:
            raise HTTPException(status_code=404, detail="Filing not found")
        return result

    # ── Companies House — cached is instant ─────────────────────────────────────
    if not refresh:
        cached = await run_in_threadpool(_ch_svc.get_cached_financials, report_id)
        if cached is not None:
            return cached

    # ── Decide by size (from metadata, no download) ─────────────────────────────
    pages, size = await run_in_threadpool(_ch_svc.get_filing_size, raw_id, report_id)
    is_large = (pages or 0) > _LARGE_PAGES or (size or 0) > _LARGE_BYTES

    if is_large:
        try:
            job_id = await run_in_threadpool(job_store.create, company_id, report_id)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Job store unavailable: {exc}")
        _EXECUTOR.submit(_extract_ch, job_id, raw_id, report_id, refresh)
        return JSONResponse(status_code=202, content={
            "job_id":   job_id,
            "status":   "processing",
            "pages":    pages,
            "poll_url": f"/extract-jobs/{job_id}",
            "message":  "Large filing — extracting in the background; poll poll_url or retry this URL.",
        })

    # Small filing — extract synchronously.
    result = await run_in_threadpool(_extract_ch, None, raw_id, report_id, refresh)
    if result is None:
        raise HTTPException(status_code=404, detail="Filing not found")
    return result


def _extract_ch(job_id: str | None, raw_id: str, report_id: str, refresh: bool) -> dict | None:
    """Run CH extraction, recording the outcome on the job row (if any)."""
    if job_id:
        job_store.update(job_id, status="running")
    try:
        result = _ch_svc.get_filing_financials_agentic(raw_id, report_id, refresh)
        if job_id:
            if result is None:
                job_store.update(job_id, status="failed", error="Filing not found")
            else:
                job_store.update(job_id, status="done", result=result)
        return result
    except Exception as exc:
        if job_id:
            job_store.update(job_id, status="failed", error=str(exc))
        raise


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
