#!/usr/bin/env python3
"""Benchmark the Companies House extractor — per-phase timing, local vs VM.

The point: separate CPU-bound work (render/OCR — much slower on the weak VM) from
network-bound work (the Gemini calls — same speed everywhere), so we know which
optimizations actually matter on the box we deploy to.

Usage (from repo root):
    python scripts/benchmark.py --mode local
    python scripts/benchmark.py --mode vm --vm-url http://34.73.16.91
    python scripts/benchmark.py --mode both --vm-url http://34.73.16.91
    python scripts/benchmark.py --mode local --only DELIVEROO      # one filing

Local mode runs extract() in-process and prints the pipeline's own phase logs with
deltas. VM mode hits the deployed API and times the round-trip (polling if queued).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from dotenv import load_dotenv
load_dotenv(os.path.join(ROOT, ".env"))
_gcp = os.environ.get("GCP_CREDENTIALS_JSON")
if _gcp and not os.environ.get("GOOGLE_APPLICATION_CREDENTIALS"):
    _t = tempfile.NamedTemporaryFile(delete=False, suffix=".json", mode="w")
    _t.write(_gcp); _t.close()
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = _t.name

# name, company_number, transaction_id — a spread from small-scanned to 200+ page.
FILINGS = [
    ("PRET",      "11391321", "MzUyNzQ5NTk5NmFkaXF6a2N4"),   # 27pp scanned  (sync)
    ("GYMSHARK",  "08130873", "MzUxOTQyNDAwMWFkaXF6a2N4"),   # 50pp          (sync)
    ("BREWDOG",   "SC311560", "MzQ4MzI3MDk5MmFkaXF6a2N4"),   # 69pp          (queue)
    ("DELIVEROO", "13227665", "MzQ2ODEyMjE1NWFkaXF6a2N4"),   # 236pp/14MB    (locator path)
]


def _analyze(pdf: bytes) -> tuple[int, int, float]:
    import fitz
    d = fitz.open(stream=pdf, filetype="pdf"); n = d.page_count
    native = sum(1 for i in range(n) if len(d[i].get_text("text").strip()) >= 80)
    d.close()
    return n, native, len(pdf) / 1e6


class _Cap(logging.Handler):
    def __init__(self): super().__init__(); self.events = []
    def emit(self, r): self.events.append((time.time(), r.getMessage()))


def run_local(name: str, num: str, tx: str) -> dict:
    from companies_house_service.service import ChService
    from comapnies_house_agentic_service import extract

    cap = _Cap()
    lg = logging.getLogger("companies_house_agentic")
    lg.addHandler(cap); lg.setLevel(logging.INFO)

    svc = ChService()
    fil = next(f for f in svc.get_accounts_filings(num) if f.transaction_id == tx)
    pdf = svc._ep.document_pdf(fil.document_id)
    pages, native, mb = _analyze(pdf)

    t0 = time.time()
    res = extract(pdf, company_name=name, period_end=fil.period_end or "")
    total = time.time() - t0
    lg.removeHandler(cap)

    rev = res.financials["IncomeStatement"]["Revenue"].get("revenue")
    return {"pages": pages, "native": native, "mb": mb, "total": total,
            "status": res.status, "reviewed": res.reviewed, "revenue": rev,
            "events": cap.events}


def run_vm(name: str, num: str, tx: str, base: str) -> dict:
    url = f"{base}/filing/chs-{num}/{tx}"
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=600) as r:
            body = json.loads(r.read().decode())
    except Exception as e:
        return {"total": time.time() - t0, "status": f"ERROR: {str(e)[:50]}"}

    if body.get("status") == "pending" and body.get("job_id"):   # queued → poll
        jid = body["job_id"]
        while time.time() - t0 < 600:
            time.sleep(5)
            try:
                with urllib.request.urlopen(f"{base}/extract-jobs/{jid}", timeout=30) as r:
                    job = json.loads(r.read().decode())
            except Exception:
                continue
            if job.get("status") in ("done", "failed"):
                body = job.get("result") or job
                break

    total = time.time() - t0
    rev = (body.get("financials", {}).get("IncomeStatement", {}).get("Revenue", {}) or {}).get("revenue")
    return {"total": total, "status": body.get("status"), "revenue": rev}


def _print_phases(events):
    print("    phase timeline:")
    for i, (ts, msg) in enumerate(events):
        dt = ts - events[i - 1][0] if i > 0 else 0.0
        print(f"      +{dt:6.1f}s  {msg[:78]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["local", "vm", "both"], default="local")
    ap.add_argument("--vm-url", default="http://34.73.16.91")
    ap.add_argument("--only", default=None, help="run just one filing by name")
    args = ap.parse_args()

    filings = [f for f in FILINGS if not args.only or f[0] == args.only.upper()]
    rows = []
    for name, num, tx in filings:
        print(f"\n{'='*80}\n{name}  (chs-{num} / {tx})")
        row = {"name": name}
        if args.mode in ("local", "both"):
            r = run_local(name, num, tx)
            print(f"  LOCAL: {r['pages']}pp native={r['native']} {r['mb']:.1f}MB "
                  f"→ {r['total']:.1f}s  status={r['status']} reviewed={r['reviewed']} revenue={r['revenue']}")
            _print_phases(r["events"])
            row.update(pages=r["pages"], native=r["native"], local=r["total"], lstatus=r["status"])
        if args.mode in ("vm", "both"):
            r = run_vm(name, num, tx, args.vm_url)
            print(f"  VM:    → {r['total']:.1f}s  status={r['status']} revenue={r.get('revenue')}")
            row.update(vm=r["total"], vstatus=r["status"])
        rows.append(row)

    print(f"\n{'='*80}\nSUMMARY")
    hdr = f"{'filing':10} {'pages':>5} {'nat':>4}"
    if args.mode in ("local", "both"): hdr += f" {'local':>8} {'lstatus':>9}"
    if args.mode in ("vm", "both"):    hdr += f" {'vm':>8} {'vstatus':>9}"
    print(hdr)
    for r in rows:
        line = f"{r['name']:10} {r.get('pages','?'):>5} {r.get('native','?'):>4}"
        if args.mode in ("local", "both"): line += f" {r.get('local',0):>7.1f}s {str(r.get('lstatus','')):>9}"
        if args.mode in ("vm", "both"):    line += f" {r.get('vm',0):>7.1f}s {str(r.get('vstatus','')):>9}"
        print(line)


if __name__ == "__main__":
    main()
