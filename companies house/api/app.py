"""FastAPI application."""

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from api.routes.ch import router

app = FastAPI(
    title="Companies House Financials API",
    version="1.0",
    description=(
        "Structured financial data from Companies House (UK). "
        "Parses iXBRL annual accounts to produce income statement, "
        "balance sheet, and cash flow — same 78-field schema as the EDGAR API."
    ),
)


@app.api_route("/", methods=["GET", "HEAD"], include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.api_route("/health", methods=["GET", "HEAD"], include_in_schema=False)
def health():
    return {"status": "ok"}


app.include_router(router)
