import asyncio
from fastapi import APIRouter, HTTPException, Query, Request
from core.clients import edgar_client, ch_client, PUBLIC_BASE
from core.router import parse_id, normalise_filing, normalise_company_profile
from core.models import CompanyProfile

router = APIRouter()


@router.get("/company/{company_id}", response_model=CompanyProfile, tags=["1. Unified"])
async def get_company_profile(company_id: str):
    """
    Company profile — unified schema for both Edgar and Companies House.

    Accepts prefixed IDs: `sec-0000320193` or `chs-02627406`.
    Bare IDs are auto-detected by format as a fallback.
    """
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        async with edgar_client() as c:
            res = await c.get(f"/company/{raw_id}")
    else:
        async with ch_client() as c:
            res = await c.get(f"/company/{raw_id}")

    if res.status_code == 404:
        raise HTTPException(status_code=404, detail="Company not found")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    return normalise_company_profile(res.json(), src)


@router.get("/company/{company_id}/financials", tags=["1. Unified"])
async def get_financials(company_id: str):
    """
    Financial statements list — annual accounts for both Edgar and Companies House.

    Accepts prefixed IDs: `sec-0000320193` or `chs-02627406`.
    Each result has `report_id` — pass it to `/filing/{company_id}/{report_id}`.
    """
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        async with edgar_client() as c:
            res = await c.get(f"/company/{raw_id}/filings")
    else:
        async with ch_client() as c:
            res = await c.get(f"/company/{raw_id}/filings/accounts")

    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    results = []
    for f in res.json():
        item = normalise_filing(f, src, raw_id)
        # download_url is omitted from the list — S3 URLs expire in 60s.
        # Call GET /filing/{company_id}/{filing_id} to get the real S3 URL.
        item["download_url"] = None
        # view_url → direct page, no proxy
        if src == "companies_house":
            item["view_url"] = f"https://find-and-update.company-information.service.gov.uk/company/{raw_id}/filing-history"
        else:
            item["view_url"] = f.get("view_url")
        results.append(item)
    return results
