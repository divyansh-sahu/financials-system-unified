"""
Supabase cache for LLM-extracted financials.
Check before extraction, store after — never pay twice for the same filing.
"""

import os
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

_URL = os.environ.get("SUPABASE_URL", "")
_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
_TABLE = "extracted_financials"


def _client() -> Client:
    return create_client(_URL, _KEY)


def get(filing_id: str) -> Optional[dict]:
    """Return cached extraction data or None if not cached."""
    if not _URL or not _KEY:
        return None
    try:
        res = _client().table(_TABLE).select("data").eq("filing_id", filing_id).limit(1).execute()
        if res.data:
            return res.data[0]["data"]
    except Exception as e:
        print(f"[cache] get({filing_id!r}) failed: {e!r}")
    return None


def delete(filing_id: str) -> None:
    """Drop a cached entry (used by ?refresh=true so a re-extract isn't served the cache)."""
    if not _URL or not _KEY:
        return
    try:
        _client().table(_TABLE).delete().eq("filing_id", filing_id).execute()
    except Exception as e:
        print(f"[cache] delete({filing_id!r}) failed: {e!r}")


def store(filing_id: str, source: str, company_id: str, period_end: str, data: dict) -> None:
    """Store extraction result. Upsert so re-runs overwrite stale data."""
    if not _URL or not _KEY:
        return
    try:
        _client().table(_TABLE).upsert({
            "filing_id":  filing_id,
            "source":     source,
            "company_id": company_id,
            "period_end": period_end or "",
            "data":       data,
        }).execute()
    except Exception as e:
        print(f"[cache] store({filing_id!r}) failed: {e!r}")
