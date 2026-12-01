# Unified Financials API

**One API for company financial statements across the US, UK and France.** It returns the same validated JSON no matter which country's registry the filing came from.

![Python](https://img.shields.io/badge/Python-3.11-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688) ![LangGraph](https://img.shields.io/badge/LangGraph-agentic-purple) ![Gemini](https://img.shields.io/badge/Gemini-2.5-orange) ![Docker](https://img.shields.io/badge/Docker-GCP%20VM-2496ED)

---

## Contents

1. [The problem](#the-problem)
2. [Key engineering decisions](#key-engineering-decisions)
3. [Architecture](#architecture)
4. [UK extraction pipeline](#uk-extraction-pipeline)
5. [Output](#output)
6. [API](#api)
7. [Running locally](#running-locally)
8. [Deployment](#deployment)
9. [Testing](#testing)
10. [Repository layout](#repository-layout)

---

## The problem

Every country publishes company accounts differently:

| Country | Registry | What you get |
|---|---|---|
| 🇺🇸 US | SEC EDGAR | Machine-readable XBRL, tagged against a taxonomy that changes every year |
| 🇬🇧 UK | Companies House | PDFs with no fixed layout, many of them image scans, some hundreds of pages long |
| 🇫🇷 France | INPI | Structured tax forms (*liasse fiscale*) using numeric line codes |

The goal is that a caller writes the same three requests for any company, and gets the same output:

```
GET /search?q=apple                → find the company, get its id (e.g. sec-0000320193)
GET /company/{id}/financials       → list its annual filings, get a report_id
GET /filing/{id}/{report_id}       → balance sheet, income statement, cash flow and metrics
```

---

## Key engineering decisions

| Decision | Why |
|---|---|
| **Deterministic where possible, LLM only where necessary** | US (XBRL) and France (INPI) are mapped in plain code: exact, instant and free. An LLM is used only for UK PDFs, where there is no structured data. |
| **The LLM reads figures but never does arithmetic** | Scaling (thousands/millions), sign conventions and derived metrics are all Python. Model mistakes are limited to reading numbers, and validation is built to catch those. |
| **Vision, not OCR, reads the numbers** | OCR garbles financial tables. Scanned pages go straight to Gemini's multimodal model. Tesseract is used only to *locate* the statement pages. |
| **Validation decides the status, not the model** | Checks such as assets = liabilities + equity (with tolerance that adjusts for scale) run in code. A failure triggers one targeted review that may only change the flagged fields. |
| **It never fakes a pass** | Every response carries `status` (`SUCCESS` / `PARTIAL` / `NEEDS_REVIEW` / `FAILED`), `confidence`, `missing_fields` and the full validation report. If statements can't be reconciled, the API says so rather than returning plausible but wrong numbers. |
| **One schema, one place** | Adapters fill a flat intermediate model. All output logic (scaling, validation, metrics, nesting) lives once in `src/core/`. Adding a country means writing one mapper. |
| **Always-on VM instead of serverless** | Large filings run on a background queue. Scale-to-zero platforms (Cloud Run, Render) freeze background threads and kill in-flight jobs. |

---

## Architecture

```
  SOURCE ADAPTERS  (src/sources/)                SHARED CORE  (src/core/)
 ┌────────────────────────────────────┐        ┌────────────────────────────────────────────┐
 │ US  sec/     XBRL → GAAP/IFRS map   │        │ schema.py      flat ~100-field model        │
 │ UK  uk/      PDF  → Gemini vision   │─flat──▶│ scaling.py     units + sign normalisation   │
 │ FR  france/  INPI line codes → map  │        │ validators.py  accounting checks            │
 └────────────────────────────────────┘        │ metrics.py     derived ratios               │
                                               │ canonical.py   flat → nested output         │
                                               │ reconcile/     optional LLM fallback        │
                                               └────────────────────────────────────────────┘
```

| Source | Extraction | Latency |
|---|---|---|
| **US** | Deterministic. XBRL concepts mapped using bundled US-GAAP (2011–2024) and IFRS (2014–2025) taxonomies. | Instant |
| **UK** | LLM pipeline ([below](#uk-extraction-pipeline)). Results cached in Supabase. | Seconds; large filings are queued |
| **France** | Deterministic. Tax-form line codes mapped to canonical fields; prefers consolidated accounts. | Instant |

**Optional reconcile plugin.** On the rare US or France filing that fails validation, an opt-in
plugin ([`src/core/reconcile/`](src/core/reconcile/README.md), `ENABLE_LLM_RECONCILE=1`) gives
the LLM the failed checks plus the raw source data and asks it to fix only those fields, then
re-validates. Changed fields are listed in `reconciled_fields`. It is off by default; with it off,
the deterministic output is byte-for-byte unchanged.

More detail, including how to add a new country, is in [ARCHITECTURE.md](ARCHITECTURE.md).

---

## UK extraction pipeline

A [LangGraph](https://github.com/langchain-ai/langgraph) state graph
([`src/sources/uk/agentic/`](src/sources/uk/agentic/README.md)):

```
 scan ───▶ extract ───▶ validate ───▶ review* ───▶ normalize ───▶ derive
 (code)     (LLM)        (code)        (LLM)        (code)         (code)
                                    *only if validation fails
```

| Step | What it does |
|---|---|
| **scan** | Reads the PDF and decides whether it is scanned or has a text layer. Large filings go through the page locator. |
| **extract** | Gemini fills the flat schema via structured output, with values exactly as printed. It gets page images for scans and clean text otherwise. |
| **validate** | Accounting identity, sign sanity, entity-name match, coverage of core fields. |
| **review** | Re-asks the model about the flagged fields only, then merges the answers without overwriting fields that already pass. |
| **normalize** | Applies the reported scale to get base currency units. |
| **derive** | EBITDA, margins, FCF and similar, only when derivable. Reported values always win. |

**Large filings (page locator).** Group and bank reports can run to hundreds of pages. The
locator pulls text from each page (native, or fast low-resolution OCR), asks the LLM which pages
hold the primary statements, and builds a small PDF of just those pages for extraction. Keyword
scoring was tried first, but it missed statement pages on scanned filings where OCR corrupts the
tables.

**Async queue.** Filing size is checked from metadata *before* downloading. Small filings extract
inline. Large ones (over about 60 pages or 8 MB) return `202` with a `job_id`. A background worker
processes the job and the client polls `/extract-jobs/{job_id}`. Jobs live in Supabase, so they
survive restarts.

---

## Output

The same shape for every source. Values are in base currency units, and every field is always
present (`null` when the filing doesn't report it).

```jsonc
{
  "status": "SUCCESS",
  "confidence": 1.0,
  "financials": {
    "Metadata":          { "company_name": "...", "currency": "GBP", "period_end": "...", ... },
    "BalanceSheet":      { "Assets": { ... }, "Liabilities": { ... }, "ShareholdersEquity": { ... } },
    "IncomeStatement":   { "Revenue": { ... }, "OperatingExpenses": { ... }, "Earnings": { ... }, ... },
    "CashFlowStatement": { "OperatingActivities": { ... }, "InvestingActivities": { ... }, ... }
  },
  "derived_metrics":   { ... },
  "validation":        { ... },
  "missing_fields":    [ ... ],
  "warnings":          [ ... ],
  "reviewed":          false,
  "reconciled":        false
}
```

---

## API

Interactive Swagger docs are served at `/docs`.

| Endpoint | Purpose |
|---|---|
| `GET /search?q=` | Search companies across all sources |
| `GET /company/{id}` | Company profile |
| `GET /company/{id}/financials` | List of annual filings |
| `GET /filing/{id}/{report_id}` | **Canonical financials** (`?refresh=true` bypasses the cache) |
| `GET /filing/{id}/{report_id}/raw` · `/download` · `/view` | Source data or the original document |
| `POST /filing/{id}/{report_id}/extract` · `GET /extract-jobs/{job_id}` | Async extraction jobs |
| `/edgar/*` · `/ch/*` · `/fr/*` | Source-specific extras: submissions, officers, beneficial owners, INPI documents |

Company IDs carry their source: `sec-{cik}` · `chs-{company_number}` · `fr-{siren}`.

---

## Running locally

```bash
cp .env.example .env               # fill in the keys below
pip install -r requirements.txt    # also install Tesseract for scanned UK filings
uvicorn main:app --app-dir src --reload
# open http://localhost:8000/docs
```

Or with Docker:

```bash
docker build -t financials-api .
docker run -p 8000:8000 --env-file .env financials-api
```

| Variable | Needed for |
|---|---|
| `CH_API_KEY` | UK: free key from the Companies House developer portal |
| `GOOGLE_CLOUD_PROJECT` · `GOOGLE_CLOUD_LOCATION` · `GOOGLE_APPLICATION_CREDENTIALS` | Gemini via Vertex AI (UK extraction) |
| `LLM_PROVIDER` · `LLM_MODEL` | Model choice (default `google` / `gemini-2.5-flash`) |
| `SUPABASE_URL` · `SUPABASE_SERVICE_KEY` | Cache and async job queue |
| `INPI_USERNAME` · `INPI_PASSWORD` | France |
| `ENABLE_LLM_RECONCILE` | Optional reconcile plugin (off by default) |

SEC EDGAR needs no key.

---

## Deployment

- **Host:** GCP Compute Engine e2-micro VM running the Docker image, with **Caddy** in front for automatic HTTPS.
- **CI/CD:** a GitHub Actions workflow on a self-hosted runner ([`deploy.yml`](.github/workflows/deploy.yml)) rebuilds and restarts the container on every push to the deploy branch.
- **Constraints:** the instance has 1 GB of RAM. With 3 GB of swap it can run OCR on scanned filings that are hundreds of pages long. Accuracy doesn't depend on the hardware, because the same model calls run everywhere; only speed does.

---

## Testing

| Tool | What it does |
|---|---|
| [`tests/run_tests.py`](tests/run_tests.py) | Compares API output with hand-extracted ground-truth values for real filings. Filter by source or company. |
| [`scripts/accuracy_sweep.py`](scripts/accuracy_sweep.py) | Runs extraction across a batch of real UK companies and prints key figures for spot-checking. |
| [`scripts/benchmark.py`](scripts/benchmark.py) | Compares extraction speed locally and on the deployed VM. |

---

## Repository layout

```
src/
├── main.py              FastAPI app entrypoint
├── api/                 routes, ID routing, async job store + worker
├── core/                shared canonical layer: schema, scaling, validation, metrics, output
│   └── reconcile/       optional LLM fallback for deterministic sources
└── sources/
    ├── sec/             US: XBRL → canonical (+ GAAP / IFRS taxonomies)
    ├── uk/              UK: Companies House client, cache, agentic/ PDF pipeline
    └── france/          France: INPI client + line-code mapper
```
