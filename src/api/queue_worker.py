"""Background queue worker — processes extraction jobs with bounded concurrency.

Designed for an always-on host (a VM that never sleeps). A single daemon thread polls
Supabase for pending jobs and hands them to a small thread pool. Concurrency is capped
low on purpose: the box has ~1 GB RAM, and each extraction (render + OCR + LLM) is
memory-heavy, so running too many at once would OOM/thrash. Two at a time is the safe
ceiling on the free e2-micro — tune with MAX_CONCURRENT_JOBS.

Restart-safe: on startup every job left 'running' (stranded by a crash/redeploy) is put
back to 'pending' and picked up again, so nothing hangs forever.
"""

from __future__ import annotations

import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor

from api import job_store
from api.id_router import parse_id

logger = logging.getLogger("queue_worker")

# Play it safe on 1 GB: at most this many extractions run at once.
_MAX = max(1, int(os.environ.get("MAX_CONCURRENT_JOBS", "2")))
_POLL_SECONDS = float(os.environ.get("QUEUE_POLL_SECONDS", "3"))

_edgar_svc = None
_ch_svc = None

_executor: ThreadPoolExecutor | None = None
_active = 0
_lock = threading.Lock()
_stop = threading.Event()
_started = False


def _services():
    global _edgar_svc, _ch_svc
    if _edgar_svc is None:
        from sec_service.service import EdgarService
        from companies_house_service.service import ChService
        _edgar_svc = EdgarService()
        _ch_svc = ChService()
    return _edgar_svc, _ch_svc


def _process(job: dict) -> None:
    global _active
    job_id = job["job_id"]
    try:
        edgar, ch = _services()
        src, raw_id = parse_id(job["company_id"])
        if src == "edgar":
            result = edgar.get_filing_financials_canonical(raw_id, job["report_id"])
        else:
            result = ch.get_filing_financials_agentic(raw_id, job["report_id"], False)

        if result is None:
            job_store.update(job_id, status="failed", error="Filing not found")
        else:
            job_store.update(job_id, status="done", result=result)
            logger.info("job %s done (%s)", job_id, job["company_id"])
    except Exception as exc:                       # a job must never kill the worker
        logger.exception("job %s failed", job_id)
        job_store.update(job_id, status="failed", error=str(exc))
    finally:
        with _lock:
            _active -= 1


def _loop() -> None:
    global _active
    requeued = job_store.reset_running()
    if requeued:
        logger.info("startup: requeued %d stranded running job(s)", requeued)

    while not _stop.is_set():
        submitted = 0
        with _lock:
            free = _MAX - _active
        for _ in range(max(0, free)):
            job = job_store.claim_next()
            if job is None:
                break
            with _lock:
                _active += 1
            _executor.submit(_process, job)          # type: ignore[union-attr]
            submitted += 1
        # Poll again quickly if we just filled a slot, else back off.
        _stop.wait(0.2 if submitted else _POLL_SECONDS)


def start() -> None:
    """Start the worker thread. No-op if already started or Supabase isn't configured."""
    global _executor, _started
    if _started:
        return
    if not job_store.enabled():
        logger.warning("queue worker not started — Supabase not configured")
        return
    _executor = ThreadPoolExecutor(max_workers=_MAX, thread_name_prefix="qworker")
    threading.Thread(target=_loop, daemon=True, name="queue-poller").start()
    _started = True
    logger.info("queue worker started (max_concurrent=%d, poll=%.1fs)", _MAX, _POLL_SECONDS)


def stop() -> None:
    _stop.set()
