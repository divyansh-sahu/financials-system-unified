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


def _client() -> Client:
    return create_client(_URL, _KEY)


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
