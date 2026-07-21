from fastapi import APIRouter, HTTPException
from fastapi.concurrency import run_in_threadpool
from api.id_router import parse_id
from api.normalize import normalise_filing, normalise_company_profile
from models.responses import CompanyProfile
from sources.sec.service import EdgarService
from sources.uk.service import ChService
from sources.france import FranceService

router = APIRouter()

_edgar_svc = EdgarService()
_ch_svc    = ChService()
_fr_svc    = FranceService()


@router.get("/company/{company_id}", response_model=CompanyProfile, tags=["1. Unified"])
async def get_company_profile(company_id: str):
    """Company profile — unified schema for both Edgar and Companies House."""
    src, raw_id = parse_id(company_id)

    try:
        if src == "edgar":
            profile = await run_in_threadpool(_edgar_svc.get_company_profile, raw_id)
        elif src == "france":
            profile = await run_in_threadpool(_fr_svc.get_company, raw_id)
        else:
            profile = await run_in_threadpool(_ch_svc.get_company, raw_id)
    except Exception as e:
        status = 404 if "not found" in str(e).lower() else 500
        raise HTTPException(status_code=status, detail=str(e))

    data = profile if isinstance(profile, dict) else profile.model_dump()
    return normalise_company_profile(data, src)


@router.get("/company/{company_id}/financials", tags=["1. Unified"])
async def get_financials(company_id: str):
    """List of annual financial report filings. Use report_id with /filing/{id}/{report_id}."""
    src, raw_id = parse_id(company_id)

    try:
        if src == "edgar":
            filings = await run_in_threadpool(_edgar_svc.get_filings, raw_id)
        elif src == "france":
            filings = await run_in_threadpool(_fr_svc.get_accounts_filings, raw_id)
        else:
            filings = await run_in_threadpool(_ch_svc.get_accounts_filings, raw_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    results = []
    for f in filings:
        d = f if isinstance(f, dict) else f.model_dump()
        item = normalise_filing(d, src, raw_id)
        # Strip download_url — S3 URLs expire; call /filing/{id}/{report_id}/download for a fresh one
        item.pop("download_url", None)
        if src == "companies_house":
            item["view_url"] = f"https://find-and-update.company-information.service.gov.uk/company/{raw_id}/filing-history"
        elif not item.get("view_url"):
            item.pop("view_url", None)
        results.append(item)
    return results
