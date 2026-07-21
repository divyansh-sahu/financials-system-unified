import logging
import os
import tempfile
from dotenv import load_dotenv

load_dotenv()

# Show the app's own INFO logs (scan/locate/extract/validate, queue worker, etc.).
# Without this, Python's default WARNING level hides all pipeline progress and you only
# see uvicorn's request lines. Level is overridable with LOG_LEVEL.
logging.basicConfig(
    level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
# Silence the per-request HTTP noise (the queue worker polls Supabase every few seconds,
# and each Gemini/HTTP call logs a line) — it drowns out the pipeline logs we actually want.
for _noisy in ("httpx", "httpcore", "urllib3", "google", "google_genai", "hpack"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

print("[startup] ENV keys present:", [k for k in os.environ if k in {
    "CH_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_KEY",
    "LLM_PROVIDER", "LLM_MODEL", "GOOGLE_CLOUD_PROJECT",
    "GOOGLE_CLOUD_LOCATION", "GCP_CREDENTIALS_JSON", "GOOGLE_APPLICATION_CREDENTIALS"
}])

_gcp_json = os.environ.get("GCP_CREDENTIALS_JSON")
_existing_creds = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
print(f"[startup] GCP_CREDENTIALS_JSON present: {bool(_gcp_json)}, length: {len(_gcp_json) if _gcp_json else 0}")
print(f"[startup] GOOGLE_APPLICATION_CREDENTIALS: {_existing_creds!r}")

if _gcp_json and not _existing_creds:
    _tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w")
    _tmp.write(_gcp_json)
    _tmp.close()
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _tmp.name
    print(f"[startup] Wrote GCP credentials to tempfile: {_tmp.name}")
elif _gcp_json and _existing_creds:
    print(f"[startup] WARNING: GOOGLE_APPLICATION_CREDENTIALS already set to {_existing_creds!r} — skipping tempfile write")
else:
    print("[startup] WARNING: GCP_CREDENTIALS_JSON not set — LLM extraction will fail")

from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from api.routes import search, company, filing, edgar, ch, france, extract

app = FastAPI(
    title="Financial Data API",
    version="1.0",
    description=(
        "Unified interface for SEC Edgar (US) and Companies House (UK).\n\n"
        "**Flow:**\n"
        "1. `/search?q=` → find a company, get `id`\n"
        "2. `/company/{id}` → company profile\n"
        "3. `/company/{id}/financials` → list of filings, get `report_id`\n"
        "4. `/filing/{id}/{report_id}` → structured financials\n\n"
        "IDs are prefixed: `sec-{cik}` for Edgar, `chs-{number}` for Companies House."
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
app.include_router(france.router)
app.include_router(extract.router)


@app.on_event("startup")
def _start_queue_worker():
    # Start the background queue worker. Safe on an always-on host (the VM); it processes
    # queued extractions with bounded concurrency and requeues jobs stranded by a restart.
    from api import queue_worker
    queue_worker.start()
