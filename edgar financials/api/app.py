"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from api.routes import search, filings, financials, documents, raw, taxonomy

app = FastAPI(
    title="Edgar Financials API",
    version="2.0",
    description="Structured financial data from SEC EDGAR — US-GAAP + IFRS. 78-field schema.",
)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
def health():
    return {"status": "ok"}


app.include_router(search.router)
app.include_router(filings.router)
app.include_router(financials.router)
app.include_router(documents.router)
app.include_router(raw.router)
app.include_router(taxonomy.router)
