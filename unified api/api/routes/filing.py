from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import RedirectResponse, Response
from core.clients import edgar_client, ch_client, EXTRACTION_TIMEOUT
from core.router import parse_id, normalise_financials

router = APIRouter()


@router.get("/filing/{company_id}/{report_id}", tags=["1. Unified"])
async def get_filing_financials(company_id: str, report_id: str):
    """
    Structured financials for one specific filing — income statement, balance sheet,
    cash flow. Same schema regardless of source.

    Accepts prefixed company IDs: `sec-0000320193` or `chs-02627406`.
    """
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        async with edgar_client(EXTRACTION_TIMEOUT) as c:
            res = await c.get(f"/filing/{raw_id}/{report_id}")
    else:
        async with ch_client(EXTRACTION_TIMEOUT) as c:
            res = await c.get(f"/company/{raw_id}/financial-statements/{report_id}")

    if res.status_code == 404:
        raise HTTPException(status_code=404, detail="Filing not found")
    if res.status_code != 200:
        raise HTTPException(status_code=res.status_code, detail=res.text)

    return normalise_financials(res.json(), src)


@router.get("/filing/{company_id}/{report_id}/download", tags=["1. Unified"])
async def download_filing(company_id: str, report_id: str):
    """Returns a direct link to the filing document (PDF for CH, HTML for Edgar)."""
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        async with edgar_client() as c:
            res = await c.get(f"/filing/{raw_id}/{report_id}/document-url")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        return {"download_url": res.json().get("document_url")}

    # Companies House — try PDF first, fall back to HTML
    async with ch_client(EXTRACTION_TIMEOUT) as c:
        for fmt in ("pdf", "html"):
            res = await c.get(
                f"/company/{raw_id}/financial-statements/{report_id}/download",
                params={"fmt": fmt},
                follow_redirects=False,
            )
            if res.status_code in (301, 302, 307, 308):
                return {"download_url": res.headers["location"]}

    raise HTTPException(status_code=404, detail="No document available for this filing")


@router.get("/filing/{company_id}/{report_id}/view", tags=["1. Unified"])
async def view_filing(company_id: str, report_id: str):
    """Redirect to the original document viewer (SEC EDGAR or Companies House)."""
    src, raw_id = parse_id(company_id)

    if src == "edgar":
        async with edgar_client() as c:
            res = await c.get(f"/filing/{raw_id}/{report_id}/viewer")
        if res.status_code != 200:
            raise HTTPException(status_code=res.status_code, detail=res.text)
        url = res.json().get("viewer_url", "")
    else:
        url = f"https://find-and-update.company-information.service.gov.uk/company/{raw_id}/filing-history"

    if not url:
        raise HTTPException(status_code=404, detail="Viewer URL not available")

    return {"view_url": url}
