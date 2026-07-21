from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response
from api.id_router import parse_id
from sources.france import FranceService

router = APIRouter(prefix="/fr", tags=["4. France (INPI-specific)"])

_svc = FranceService()


def _siren(company_id: str) -> str:
    _, raw = parse_id(company_id)
    return raw


@router.get("/company/{company_id}/documents")
async def list_documents(company_id: str, request: Request):
    """All INPI PDF attachments — legal acts (actes) and filed annual-account PDFs (bilans).

    Each entry includes a full `download_url`. These are the original filed documents,
    distinct from the structured data behind /filing/.../.
    """
    try:
        result = await run_in_threadpool(_svc.list_documents, _siren(company_id))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    base = str(request.base_url).rstrip("/")
    for d in result.get("documents", []):
        if d.get("download_url", "").startswith("/"):
            d["download_url"] = base + d["download_url"]
    return result


@router.get("/document/{kind}/{doc_id}/download")
async def download_document(kind: str, doc_id: str):
    """Download one France filing PDF. `kind` = legal_act | annual_accounts.

    INPI requires authentication to fetch documents, so the bytes are proxied through
    this endpoint rather than exposed as a direct link.
    """
    try:
        out = await run_in_threadpool(_svc.download_document, kind, doc_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    if out is None:
        raise HTTPException(status_code=404, detail="Document not found or not public")
    content, filename, media_type = out
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/company/{company_id}/officers")
async def get_officers(company_id: str):
    """Company directors / dirigeants."""
    try:
        return await run_in_threadpool(_svc.get_officers, _siren(company_id))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/company/{company_id}/raw")
async def get_raw_company(company_id: str):
    """Raw INPI RNE company JSON — full legal identity and formality data as filed."""
    try:
        return await run_in_threadpool(_svc.get_raw_company, _siren(company_id))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
