"""Async extraction jobs — for large/slow filings that shouldn't block an HTTP request.

    POST /filing/{company_id}/{report_id}/extract  → {job_id, status, poll_url}
    GET  /extract-jobs/{job_id}                     → {status, result?, error?}

The heavy work (OCR + LLM for a big Companies House PDF) runs in a background task and
writes the outcome to the Supabase extraction_jobs table. The finished result is the
same shape the synchronous /filing endpoint returns, and is also written to the normal
cache so a later /filing call is instant.

Small/fast filings can keep using the synchronous GET /filing endpoint; this async path
is for the large ones.
"""

import logging

from fastapi import APIRouter, BackgroundTasks, HTTPException
from fastapi.concurrency import run_in_threadpool

from api import job_store
from api.id_router import parse_id
from sec_service.service import EdgarService
from companies_house_service.service import ChService

logger = logging.getLogger("companies_house_agentic")

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()


@router.post("/filing/{company_id}/{report_id}/extract", tags=["1. Unified"])
async def submit_extraction(
    company_id: str,
    report_id: str,
    background_tasks: BackgroundTasks,
    refresh: bool = False,
):
    """Queue an extraction and return a job id to poll. Use for large/slow filings."""
    try:
        job_id = await run_in_threadpool(job_store.create, company_id, report_id)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Job store unavailable (is the extraction_jobs table created?): {exc}",
        )
    background_tasks.add_task(_run_job, job_id, company_id, report_id, refresh)
    return {"job_id": job_id, "status": "pending", "poll_url": f"/extract-jobs/{job_id}"}


@router.get("/extract-jobs/{job_id}", tags=["1. Unified"])
async def poll_extraction(job_id: str):
    """Poll an extraction job. When status is 'done', the financials are in `result`."""
    job = await run_in_threadpool(job_store.get, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


def _run_job(job_id: str, company_id: str, report_id: str, refresh: bool) -> None:
    """Background worker: run the extraction and record the outcome on the job row."""
    job_store.update(job_id, status="running")
    try:
        src, raw_id = parse_id(company_id)
        if src == "edgar":
            result = _edgar_svc.get_filing_financials_canonical(raw_id, report_id)
        else:
            result = _ch_svc.get_filing_financials_agentic(raw_id, report_id, refresh)

        if result is None:
            job_store.update(job_id, status="failed", error="Filing not found")
        else:
            job_store.update(job_id, status="done", result=result)
        logger.info("extract-job %s: done (%s)", job_id, company_id)
    except Exception as exc:                       # never let a background task die silently
        logger.exception("extract-job %s failed", job_id)
        job_store.update(job_id, status="failed", error=str(exc))
