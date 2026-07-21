# Architecture

A unified financial-data API: **many sources (US, UK, France) → one canonical schema.**
Each source has its own adapter that reads that country's filings and maps them into a
single shared shape, so `GET /filing/...` returns identical JSON no matter the country.

---

## The core idea

```
  SOURCE ADAPTERS  (src/sources/)                  THE SHARED CORE  (src/core/)
 ┌────────────────────────────────────┐          ┌─────────────────────────────────────────────┐
 │ US   sources/sec/                   │          │ schema.py     FlatFinancialStatements         │  intermediate (flat, ~100 fields)
 │      canonical_mapper.py (XBRL)     │          │ scaling.py    normalize units + signs         │
 │ UK   sources/uk/  (+ agentic/)      │──flat───▶│ validators.py reconciliation checks           │
 │      PDF → Gemini                   │          │ metrics.py    derived ratios (margins, …)     │
 │ FR   sources/france/                │          │ canonical.py  structure_financials()  ★       │  FINAL CONVERSION (flat → nested)
 │      mapper.py (INPI liasse)        │          │ output.py     build_result()          ★       │  FINAL OUTPUT SCHEMA
 └────────────────────────────────────┘          └─────────────────────────────────────────────┘
```

Every adapter produces the **flat** `FlatFinancialStatements`. The shared core then scales,
validates, derives metrics, and converts it into the **nested canonical output**. All the
"what does the output look like" logic lives in `src/core/` — *nowhere else*.

## Where to find things

| I want to… | Look at |
|---|---|
| **The final output schema** (what a caller receives) | `core/output.py` (`FinancialExtractionResult`) + `core/canonical.py` (nested `Metadata`/`BalanceSheet`/`IncomeStatement`/`CashFlowStatement`) |
| **The final conversion** (flat → nested) | `core/canonical.py` → `structure_financials()`, then `core/output.py` → `build_result()` |
| The intermediate (flat) schema every adapter fills | `core/schema.py` (`FlatFinancialStatements`) |
| The **LLM fallback** when a deterministic source fails validation | `core/reconcile/` (opt-in via `ENABLE_LLM_RECONCILE`; see its README) |
| How **US** is mapped | `sources/sec/canonical_mapper.py` (+ `gaap_extractor.py`, `taxonomy/`) |
| How **UK** is extracted | `sources/uk/agentic/` (LangGraph: scan → extract → validate → review → normalize); `sources/uk/service.py` is the adapter |
| How **France** is mapped | `sources/france/mapper.py` (INPI liasse codes → canonical) |
| The HTTP routes | `api/routes/` — unified (`search.py`, `company.py`, `filing.py`, `extract.py`) + source-specific (`edgar.py`, `ch.py`, `france.py`) |
| **France-specific** endpoints (PDF documents, officers, raw RNE) | `api/routes/france.py` (`/fr/*`) |
| The async job queue | `api/queue_worker.py` + `api/job_store.py` |
| App entrypoint | `main.py` (FastAPI app, wires the routers) |

## Request flow (`GET /filing/{id}/{report_id}`)

```
parse id prefix (sec- / chs- / fr-)  →  route to that source's service
   → source adapter reads the filing → FlatFinancialStatements
   → core: scale → validate → derive → structure_financials → build_result
   → return canonical JSON (base currency units)
```

## Adding a new country

1. New `src/sources/<country>/` with a **mapper** that reads the source and returns
   `FlatFinancialStatements`.
2. A `service.py` exposing `search`, `get_accounts_filings`, `get_filing_financials_canonical`
   (which just calls `core`).
3. Register an ID prefix in `api/id_router.py` and wire into `api/routes/`.

The schema, scaling, validation, metrics and output are all reused.

## Conventions

- **One canonical schema** for every source (base currency units; every field always present, `null` when absent).
- **IDs are prefixed:** `sec-{cik}` (US), `chs-{number}` (UK), `fr-{siren}` (France).
- **`report_id`** = accession (US), transaction id (UK), bilan id (France).
- Deterministic steps (scaling, validation, metrics) are pure Python — never an LLM.

## Directory map

```
src/
├── core/                   ★ shared canonical layer (schema, scaling, validation, metrics, output)
├── sources/
│   ├── sec/                US — XBRL → canonical (+ taxonomy/)
│   ├── uk/                 UK — Companies House adapter (service, iXBRL, cache)
│   │   ├── agentic/        UK extraction engine — PDF → Gemini → canonical (the live path)
│   │   └── document_processor/   PDF page scanner (used by agentic)
│   └── france/             France — INPI liasse → canonical
├── api/                    routes/, job_store.py, queue_worker.py, id_router.py
├── models/                 shared response models
├── config.py               source config (Companies House, EDGAR, field lists)
└── main.py                 FastAPI app

Deployment: GCP e2-micro VM, Docker, branch `cloud-run`, Caddy for HTTPS (see the
`deployment-vm` memory).
```
