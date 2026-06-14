from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from api.routes import search, company, filing, edgar, ch

app = FastAPI(
    title="Financial Data API — Unified",
    version="1.0",
    description=(
        "Single interface for SEC Edgar (US) and Companies House (UK).\n\n"
        "**Flow:**\n"
        "1. `/search?q=` → find a company, get `id`\n"
        "2. `/company/{id}` → company profile\n"
        "3. `/company/{id}/financials` → list of financial statement filings, get `filing_id`\n"
        "4. `/filing/{id}/{filing_id}` → structured financials (78 fields)\n\n"
        "IDs are prefixed: `sec-{cik}` for Edgar, `chs-{number}` for Companies House.\n\n"
        "Source-specific data: `/edgar/...` for SEC-only, `/ch/...` for UK-only."
    ),
)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
def health():
    return {"status": "ok"}


app.include_router(search.router)
app.include_router(company.router)
app.include_router(filing.router)
app.include_router(edgar.router)
app.include_router(ch.router)
