import os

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

# A Companies House filing above either limit is "large": rather than tie up a request
# (and its memory) for minutes, it's put on the queue and processed in the background by
# api.queue_worker. Checked up front from CH metadata — no download. SEC (XBRL) is always
# fast and never queued. Kept modest so the 1 GB box isn't asked to OCR a huge scan inside
# a live request.
_LARGE_PAGES = int(os.environ.get("SYNC_MAX_PAGES", "60"))
_LARGE_BYTES = int(os.environ.get("SYNC_MAX_MB", "8")) * 1024 * 1024


@router.get("/filing/{company_id}/{report_id}", tags=["1. Unified"])
async def get_filing_financials(
    company_id: str,
    report_id: str,
    refresh: bool = Query(False, description="Bypass cache and re-extract from source"),
):
    """Structured financials for one filing — unified canonical shape (base currency units).

    SEC returns instantly (XBRL). Companies House returns instantly if cached. Otherwise
    the filing's size is checked from CH metadata: small filings extract synchronously
    (~up to a minute); large ones (> ~60 pages / 8 MB) are queued and return a 202 with a
    `job_id` to poll at /extract-jobs/{job_id}, processed by the background worker.
    """
    src, raw_id = parse_id(company_id)

    # ── SEC — always fast (XBRL) ────────────────────────────────────────────────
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
        if not job_store.enabled():
            raise HTTPException(status_code=503, detail="Queue unavailable — Supabase not configured.")
        if refresh:
            # The background worker always reads the cache; drop the entry first so a
            # ?refresh=true on a large filing actually re-extracts instead of re-serving it.
            from companies_house_service import cache
            await run_in_threadpool(cache.delete, report_id)
        try:
            job_id = await run_in_threadpool(job_store.create, company_id, report_id)
        except Exception as exc:
            raise HTTPException(status_code=503, detail=f"Job store unavailable: {exc}")
        return JSONResponse(status_code=202, content={
            "job_id":   job_id,
            "status":   "pending",
            "pages":    pages,
            "poll_url": f"/extract-jobs/{job_id}",
            "message":  "Large filing — queued for background extraction; poll poll_url or retry this URL.",
        })

    # Small filing — extract synchronously.
    try:
        result = await run_in_threadpool(
            _ch_svc.get_filing_financials_agentic, raw_id, report_id, refresh
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if result is None:
        raise HTTPException(status_code=404, detail="Filing not found")
    return result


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
