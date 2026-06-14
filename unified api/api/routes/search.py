import asyncio
from fastapi import APIRouter, HTTPException, Query
from core.clients import edgar_client, ch_client
from core.router import normalise_search_result
from core.models import SearchResult

router = APIRouter()


async def _enrich_ch_result(raw: dict, client) -> dict:
    """Fetch full CH profile to get location + latest_financial_report."""
    num = raw.get("id") or raw.get("company_number", "")
    try:
        res = await client.get(f"/company/{num}")
        if res.status_code == 200:
            return res.json()
    except Exception:
        pass
    return raw


@router.get("/search", response_model=list[SearchResult], tags=["1. Unified"])
async def search(
    q: str = Query(..., description="Company name, CIK (Edgar), or company number (Companies House)"),
    limit: int = Query(10, ge=1, le=40),
):
    """
    Search across **both** SEC Edgar and Companies House simultaneously.

    Returns a unified list. Use the `id` field in all downstream endpoints.
    CH results are enriched with a parallel profile fetch to fill location and
    latest_financial_report.
    """
    async with edgar_client() as ec, ch_client() as cc:
        edgar_res, ch_res = await asyncio.gather(
            ec.get("/search", params={"q": q, "limit": limit}),
            cc.get("/search", params={"q": q, "limit": limit}),
            return_exceptions=True,
        )

    results = []

    if not isinstance(edgar_res, Exception) and edgar_res.status_code == 200:
        for r in edgar_res.json():
            results.append(("edgar", r))

    ch_raws = []
    if not isinstance(ch_res, Exception) and ch_res.status_code == 200:
        ch_raws = ch_res.json()

    # Enrich CH results in parallel
    if ch_raws:
        async with ch_client() as cc:
            enriched = await asyncio.gather(
                *[_enrich_ch_result(r, cc) for r in ch_raws],
                return_exceptions=True,
            )
        for raw, rich in zip(ch_raws, enriched):
            results.append(("companies_house", rich if not isinstance(rich, Exception) else raw))

    if not results:
        raise HTTPException(status_code=404, detail=f"No results found for '{q}'")

    return [normalise_search_result(r, src) for src, r in results]
