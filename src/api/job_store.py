"""Supabase-backed store for async extraction jobs.

A job tracks one background extraction: pending → running → done/failed. The result
(the same response the synchronous endpoint returns) is stored on the row when done.
Rows persist across restarts, so a client can always poll for the outcome.

Table (create once in Supabase):

    create table if not exists extraction_jobs (
      job_id uuid primary key default gen_random_uuid(),
      company_id text not null, report_id text not null,
      status text not null default 'pending',
      result jsonb, error text,
      created_at timestamptz not null default now(),
      updated_at timestamptz not null default now()
    );
"""

import os
import uuid
from datetime import datetime, timezone
from typing import Optional

from supabase import Client, create_client
from dotenv import load_dotenv

load_dotenv()

_URL = os.environ.get("SUPABASE_URL", "")
_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
_TABLE = "extraction_jobs"

_CACHED: Optional[Client] = None


def enabled() -> bool:
    """True when Supabase is configured (no queue without it)."""
    return bool(_URL and _KEY)


def _client() -> Client:
    # One reused client — the queue worker polls every few seconds, so a fresh
    # connection per call would be wasteful.
    global _CACHED
    if _CACHED is None:
        _CACHED = create_client(_URL, _KEY)
    return _CACHED


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create(company_id: str, report_id: str) -> str:
    """Insert a pending job and return its id."""
    job_id = str(uuid.uuid4())
    _client().table(_TABLE).insert({
        "job_id":     job_id,
        "company_id": company_id,
        "report_id":  report_id,
        "status":     "pending",
    }).execute()
    return job_id


def get(job_id: str) -> Optional[dict]:
    res = _client().table(_TABLE).select("*").eq("job_id", job_id).limit(1).execute()
    return res.data[0] if res.data else None


def update(job_id: str, **fields) -> None:
    fields["updated_at"] = _now()
    _client().table(_TABLE).update(fields).eq("job_id", job_id).execute()


def claim_next() -> Optional[dict]:
    """Atomically take the oldest pending job and mark it running. None if queue empty.

    The claim is a conditional update (status still 'pending'); if another worker got
    there first the update returns no rows and we return None, so a job is never run twice.
    """
    res = (_client().table(_TABLE).select("*")
           .eq("status", "pending").order("created_at").limit(1).execute())
    if not res.data:
        return None
    job = res.data[0]
    won = (_client().table(_TABLE)
           .update({"status": "running", "updated_at": _now()})
           .eq("job_id", job["job_id"]).eq("status", "pending").execute())
    return job if won.data else None


def reset_running() -> int:
    """Requeue every 'running' job back to 'pending'. Called once at startup.

    A single-instance worker means any job left 'running' was stranded by a restart/crash
    (its thread is gone) — put it back in the queue so it re-runs instead of hanging.
    """
    res = (_client().table(_TABLE)
           .update({"status": "pending", "updated_at": _now()})
           .eq("status", "running").execute())
    return len(res.data or [])


def list_jobs(status: Optional[str] = None, limit: int = 100) -> list[dict]:
    """Recent jobs (newest first), optionally filtered by status — for the monitor."""
    q = (_client().table(_TABLE)
         .select("job_id,company_id,report_id,status,error,created_at,updated_at")
         .order("created_at", desc=True).limit(limit))
    if status:
        q = q.eq("status", status)
    return q.execute().data or []


def counts() -> dict:
    """{status: count} across the whole table — the queue summary."""
    rows = _client().table(_TABLE).select("status").execute().data or []
    out: dict = {}
    for r in rows:
        out[r["status"]] = out.get(r["status"], 0) + 1
    return out


def delete(job_id: str) -> bool:
    """Remove a job from the queue. True if a row was deleted."""
    res = _client().table(_TABLE).delete().eq("job_id", job_id).execute()
    return bool(res.data)
