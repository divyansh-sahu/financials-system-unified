import asyncio
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from api.normalize import normalise_search_result
from models.responses import SearchResult
from sec_service.service import EdgarService
from companies_house_service.service import ChService

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()


@router.get("/search", response_model=list[SearchResult], tags=["1. Unified"])
async def search(
    q: str = Query(..., description="Company name, CIK (Edgar), or company number (Companies House)"),
    limit: int = Query(10, ge=1, le=40),
):
    """Search across both SEC Edgar and Companies House simultaneously."""
    q = q.strip()

    # Direct lookup when query is a prefixed or bare company ID
    low = q.lower()
    if low.startswith(("sec-", "chs-", "ch-")) or q.isdigit() or (len(q) <= 8 and q.isalnum()):
        try:
            src, raw_id = parse_id(q)
            if src == "edgar":
                profile = await run_in_threadpool(_edgar_svc.get_company_profile, raw_id)
            else:
                profile = await run_in_threadpool(_ch_svc.get_company, raw_id)
            d = profile if isinstance(profile, dict) else profile.model_dump()
            return [normalise_search_result(d, src)]
        except Exception:
            pass  # fall through to text search

    edgar_results, ch_results = await asyncio.gather(
        run_in_threadpool(_edgar_svc.search, q, limit),
        run_in_threadpool(_ch_svc.search, q, limit),
        return_exceptions=True,
    )

    results = []

    if not isinstance(edgar_results, Exception):
        for r in edgar_results:
            d = r if isinstance(r, dict) else r.model_dump()
            results.append(("edgar", d))

    if not isinstance(ch_results, Exception) and ch_results:
        # Augment all CH results in parallel to get latest_financial_report
        ch_ids = [
            r.id if hasattr(r, "id") else r.get("id", "")
            for r in ch_results
        ]
        augmented = await asyncio.gather(
            *[run_in_threadpool(_ch_svc.get_company, cid) for cid in ch_ids],
            return_exceptions=True,
        )
        for i, full in enumerate(augmented):
            if not isinstance(full, Exception):
                ch_results[i] = full
        for r in ch_results:
            d = r if isinstance(r, dict) else r.model_dump()
            results.append(("companies_house", d))

    if not results:
        raise HTTPException(status_code=404, detail=f"No results found for '{q}'")

    return [normalise_search_result(r, src) for src, r in results]
