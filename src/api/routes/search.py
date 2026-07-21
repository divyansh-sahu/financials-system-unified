import asyncio
from fastapi import APIRouter, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from api.normalize import normalise_search_result
from models.responses import SearchResult
from sources.sec.service import EdgarService
from sources.uk.service import ChService
from sources.france import FranceService

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()
_fr_svc    = FranceService()


_SEC_ALIASES = {"sec", "edgar"}
_CH_ALIASES  = {"chs", "ch", "companies_house"}
_FR_ALIASES  = {"fr", "fra", "france", "inpi"}


@router.get("/search", response_model=list[SearchResult], tags=["1. Unified"])
async def search(
    q: str = Query(..., description="Company name, CIK (Edgar), company number (Companies House), or SIREN (France)"),
    limit: int = Query(10, ge=1, le=40),
    source: str = Query("all", description="Registry to search: all | sec | chs | fr"),
):
    """Search SEC Edgar, Companies House and/or France (INPI). `source` defaults to all."""
    q = q.strip()
    src_filter = source.lower().strip()
    want_sec = src_filter == "all" or src_filter in _SEC_ALIASES
    want_ch  = src_filter == "all" or src_filter in _CH_ALIASES
    want_fr  = src_filter == "all" or src_filter in _FR_ALIASES
    if not (want_sec or want_ch or want_fr):
        raise HTTPException(status_code=400, detail="source must be one of: all, sec, chs, fr")

    # Direct lookup when query is a prefixed or bare company ID
    low = q.lower()
    if low.startswith(("sec-", "chs-", "ch-", "fr-")) or q.isdigit() or (len(q) <= 8 and q.isalnum()):
        try:
            id_src, raw_id = parse_id(q)
            if id_src == "edgar":
                profile = await run_in_threadpool(_edgar_svc.get_company_profile, raw_id)
            elif id_src == "france":
                profile = await run_in_threadpool(_fr_svc.get_company, raw_id)
            else:
                profile = await run_in_threadpool(_ch_svc.get_company, raw_id)
            d = profile if isinstance(profile, dict) else profile.model_dump()
            return [normalise_search_result(d, id_src)]
        except Exception:
            pass  # fall through to text search

    # Run only the requested registries in parallel.
    tasks = {}
    if want_sec:
        tasks["edgar"] = run_in_threadpool(_edgar_svc.search, q, limit)
    if want_ch:
        tasks["companies_house"] = run_in_threadpool(_ch_svc.search, q, limit)
    if want_fr:
        tasks["france"] = run_in_threadpool(_fr_svc.search, q, limit)
    gathered = dict(zip(tasks, await asyncio.gather(*tasks.values(), return_exceptions=True)))
    edgar_results = gathered.get("edgar", [])
    ch_results    = gathered.get("companies_house", [])
    fr_results    = gathered.get("france", [])

    results = []

    if not isinstance(edgar_results, Exception) and edgar_results:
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

    if not isinstance(fr_results, Exception) and fr_results:
        for r in fr_results:
            d = r if isinstance(r, dict) else r.model_dump()
            results.append(("france", d))

    if not results:
        raise HTTPException(status_code=404, detail=f"No results found for '{q}'")

    return [normalise_search_result(r, src) for src, r in results]
