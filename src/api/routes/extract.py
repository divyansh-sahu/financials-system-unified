"""Async extraction queue — for large/slow filings that shouldn't block a request.

    POST   /filing/{company_id}/{report_id}/extract  → {job_id, status, poll_url}
    GET    /extract-jobs/{job_id}                     → one job {status, result?, error?}
    GET    /extract-jobs                              → queue monitor {counts, jobs[]}
    DELETE /extract-jobs/{job_id}                     → remove a job from the queue

Jobs are stored in Supabase (extraction_jobs) and processed by the background queue
worker (api.queue_worker) with bounded concurrency. The finished result is the same
shape the synchronous /filing endpoint returns and is also written to the normal cache,
so a later /filing call is instant.
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from api import job_store

router = APIRouter()


@router.post("/filing/{company_id}/{report_id}/extract", tags=["1. Unified"])
async def submit_extraction(company_id: str, report_id: str):
    """Queue an extraction and return a job id to poll. Use for large/slow filings."""
    if not job_store.enabled():
        raise HTTPException(status_code=503, detail="Queue unavailable — Supabase not configured.")
    try:
        job_id = await run_in_threadpool(job_store.create, company_id, report_id)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Job store unavailable: {exc}")
    return {"job_id": job_id, "status": "pending", "poll_url": f"/extract-jobs/{job_id}"}


@router.get("/extract-jobs", tags=["1. Unified"])
async def monitor_queue(
    status: str | None = Query(None, description="Filter: pending | running | done | failed"),
    limit: int = Query(100, ge=1, le=500),
):
    """Queue monitor — status counts plus the most recent jobs."""
    if not job_store.enabled():
        raise HTTPException(status_code=503, detail="Queue unavailable — Supabase not configured.")
    counts = await run_in_threadpool(job_store.counts)
    jobs = await run_in_threadpool(job_store.list_jobs, status, limit)
    return {"counts": counts, "total": sum(counts.values()), "jobs": jobs}


@router.get("/extract-jobs/{job_id}", tags=["1. Unified"])
async def poll_extraction(job_id: str):
    """Poll one job. When status is 'done', the financials are in `result`."""
    job = await run_in_threadpool(job_store.get, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/extract-jobs/{job_id}", tags=["1. Unified"])
async def delete_extraction(job_id: str):
    """Remove a job from the queue (cancel a pending one, or clear a finished/failed row)."""
    deleted = await run_in_threadpool(job_store.delete, job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")
    return {"deleted": job_id}
