"""
Supabase cache for XBRL-extracted financials.
Same table as the CH service — keyed by accession_id, source='edgar'.
"""

import os
from typing import Optional
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

_URL   = os.environ.get("SUPABASE_URL", "")
_KEY   = os.environ.get("SUPABASE_SERVICE_KEY", "")
_TABLE = "extracted_financials"


def _client() -> Client:
    return create_client(_URL, _KEY)


def get(accession_id: str) -> Optional[dict]:
    """Return cached extraction data or None if not cached."""
    if not _URL or not _KEY:
        return None
    try:
        res = (
            _client()
            .table(_TABLE)
            .select("data")
            .eq("filing_id", accession_id)
            .eq("source", "edgar")
            .limit(1)
            .execute()
        )
        if res.data:
            return res.data[0]["data"]
    except Exception:
        pass
    return None


def store(accession_id: str, cik: str, period_end: str, data: dict) -> None:
    """Upsert extraction result so re-runs overwrite stale data."""
    if not _URL or not _KEY:
        return
    try:
        _client().table(_TABLE).upsert({
            "filing_id":  accession_id,
            "source":     "edgar",
            "company_id": cik,
            "period_end": period_end or "",
            "data":       data,
        }).execute()
    except Exception:
        pass
