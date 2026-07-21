"""
EdgarService — public interface for all SEC EDGAR data operations.

Composes EdgarClient, EdgarEndpoints, XBRLRouter, and the builder functions.
This is the only class that API routes and CLI commands need to import.

Call pattern:
  service = EdgarService()
  company = service.get_financials("AAPL")
"""

from config import EDGAR
from .models import CompanyFinancials, CompanyProfile, RegisteredAddress, FilingInfo, FilingFinancials
from .api.client import EdgarClient
from .api.endpoints import EdgarEndpoints
from .extractor import XBRLRouter, is_ifrs_filer
from .ifrs_extractor import _detect_currency
from .utils import normalise_accn
from . import builder

_ANNUAL_FORMS = frozenset({"10-K", "20-F"})
_ALL_FIELDS   = EDGAR["income_fields"] | EDGAR["balance_fields"] | EDGAR["cashflow_fields"]


def _detect_gaap_currency(namespace: dict, form: str) -> str:
    """
    Detect reporting currency for a 10-K / 20-F that uses us-gaap XBRL tags.
    10-K filers are always USD; 20-F foreign private issuers may use a local currency.
    Returns ISO 4217 code, defaulting to "USD".
    """
    if form not in ("20-F", "20-F/A"):
        return "USD"
    for tag in ("Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "Assets", "NetIncomeLoss"):
        entry = namespace.get(tag)
        if not entry:
            continue
        for unit, recs in entry.get("units", {}).items():
            if unit in ("pure", "shares", "USD/shares") or "shares" in unit.lower():
                continue
            for r in recs:
                if r.get("form") in ("20-F", "20-F/A"):
                    return unit   # e.g. "EUR", "CNY", "JPY"
    return "USD"


def _score(name: str, query: str) -> int:
    n, q = name.lower(), query.lower()
    if n == q:                          return 100
    if n.startswith(q):                 return 80
    if all(w in n for w in q.split()): return 60
    if q in n:                          return 40
    return 0


class EdgarService:

    def __init__(self):
        self._client    = EdgarClient()
        self._ep        = EdgarEndpoints(self._client)
        self._extractor = XBRLRouter()

    # ── Company lookup ────────────────────────────────────────────────────────

    def lookup(self, ticker: str) -> str:
        """Ticker → zero-padded 10-digit CIK string. Raises ValueError if not found."""
        ticker_upper = ticker.upper()
        for entry in self._ep.tickers().values():
            if entry["ticker"].upper() == ticker_upper:
                return str(entry["cik_str"]).zfill(10)
        raise ValueError(f"Ticker '{ticker}' not found in EDGAR.")

    def get_company_profile(self, cik: str) -> CompanyProfile:
        """CIK → unified company profile."""
        cik = cik.strip().zfill(10)
        sub = self._ep.submissions(cik)

        def _addr(raw: dict | None) -> RegisteredAddress | None:
            if not raw:
                return None
            return RegisteredAddress(
                line_1=raw.get("street1"),
                line_2=raw.get("street2"),
                city=raw.get("city"),
                region=raw.get("stateOrCountryDescription") or raw.get("stateOrCountry"),
                postal_code=raw.get("zipCode"),
                country="United States",
            )

        raw_cat = sub.get("category") or ""
        category = ", ".join(
            p.strip() for p in raw_cat.replace("<br>", "\n").splitlines() if p.strip()
        ) or None

        sic = sub.get("sic")

        return CompanyProfile(
            id=cik,
            source="edgar",
            name=sub.get("name", ""),
            status=sub.get("entityType"),
            entity_type=sub.get("entityType"),
            jurisdiction=sub.get("stateOfIncorporationDescription") or sub.get("stateOfIncorporation"),
            tickers=sub.get("tickers", []),
            exchanges=sub.get("exchanges", []),
            sic_codes=[sic] if sic else [],
            sic_description=sub.get("sicDescription"),
            fiscal_year_end=sub.get("fiscalYearEnd"),
            filer_category=category,
            ein=sub.get("ein"),
            phone=sub.get("phone"),
            website=sub.get("website") or sub.get("investorWebsite") or None,
            registered_address=_addr(sub.get("addresses", {}).get("business")),
        )

    def search(self, query: str, limit: int = 10) -> list[dict]:
        """
        Search by company name OR CIK number.
        If query is all digits, treat as CIK and return that company directly.
        Otherwise do a ranked name search.
        """
        # CIK lookup — bypass name search entirely
        if query.strip().isdigit():
            try:
                profile = self.get_company_profile(query.strip())
                return [{
                    "cik":                    profile.cik,
                    "name":                   profile.name,
                    "tickers":                profile.tickers,
                    "exchanges":              profile.exchanges,
                    "sic_code":               profile.sic_code,
                    "sic_description":        profile.sic_description,
                    "state_of_incorporation": profile.state_of_incorporation,
                    "fiscal_year_end":        profile.fiscal_year_end,
                    "filer_category":         profile.filer_category,
                }]
            except Exception:
                return []

        scored = [
            (s, entry)
            for entry in self._ep.tickers().values()
            if (s := _score(entry["title"], query)) > 0
        ]
        if not scored:
            return []

        scored.sort(key=lambda x: x[0], reverse=True)
        results = []
        for _, entry in scored[:limit]:
            cik = str(entry["cik_str"]).zfill(10)
            try:
                sub = self._ep.submissions(cik)
            except Exception:
                sub = {}

            recent       = sub.get("filings", {}).get("recent", {})
            forms        = recent.get("form", [])
            report_dates = recent.get("reportDate", [])
            latest_10k = next(
                (d for f, d in zip(forms, report_dates) if f in ("10-K", "20-F") and d), None
            )
            raw_cat  = sub.get("category") or ""
            category = ", ".join(
                p.strip()
                for p in raw_cat.replace("<br>", "\n").splitlines()
                if p.strip()
            ) or None

            results.append({
                "cik":                    cik,
                "name":                   sub.get("name", entry["title"]),
                "tickers":                sub.get("tickers", [entry["ticker"]]),
                "exchanges":              sub.get("exchanges", []),
                "sic_code":               sub.get("sic"),
                "sic_description":        sub.get("sicDescription"),
                "state_of_incorporation": sub.get("stateOfIncorporationDescription"),
                "fiscal_year_end":        sub.get("fiscalYearEnd"),
                "filer_category":         category,
                "latest_10k":             latest_10k,
                "total_filings":          len(forms),
            })
        return results

    # ── Filing list ───────────────────────────────────────────────────────────

    def get_filings(self, cik: str) -> list[FilingInfo]:
        """CIK → all annual filings (10-K / 20-F), newest first."""
        filings = []
        for block in self._ep.all_filing_blocks(cik):
            accessions   = block.get("accessionNumber", [])
            forms        = block.get("form", [])
            filed_dates  = block.get("filingDate", [])
            periods      = block.get("reportDate", [])
            primary_docs = block.get("primaryDocument", [""] * len(accessions))
            xbrl_flags   = block.get("isXBRL",         [0]  * len(accessions))

            for accn, form, filed, period, pdoc, is_xbrl in zip(
                accessions, forms, filed_dates, periods, primary_docs, xbrl_flags
            ):
                if form not in _ANNUAL_FORMS:
                    continue
                filings.append(FilingInfo(
                    accession_id=accn,
                    form=form,
                    fiscal_year=int(period[:4]) if period else None,
                    period_end=period or "",
                    filed_date=filed or "",
                    primary_document=pdoc or None,
                    has_xbrl=bool(is_xbrl),
                ))

        filings.sort(key=lambda f: f.filed_date, reverse=True)
        return filings

    # ── Financials ────────────────────────────────────────────────────────────

    def get_financials(self, ticker: str) -> CompanyFinancials:
        """Ticker → all-years CompanyFinancials (income, balance, cashflow)."""
        cik = self.lookup(ticker)
        raw = self._ep.company_facts(cik)
        return self._build_all_years(cik, ticker, raw)

    def get_filing_financials(self, cik: str, accession_id: str) -> FilingFinancials:
        """CIK + accession_id → financials for that one exact filing."""
        accn   = normalise_accn(accession_id)
        raw    = self._ep.company_facts(cik)
        meta   = self._ep.filing_meta(cik, accn)
        return self._build_one_filing(cik, accn, meta, raw.get("facts", {}), raw.get("entityName", ""))

    def get_filing_financials_canonical(self, cik: str, accession_id: str) -> dict | None:
        """CIK + accession_id → financials in the shared canonical shape.

        Same nested output as the Companies House agentic path (envelope + status /
        confidence / validation / financials / derived_metrics), in base currency
        units. Fully deterministic — XBRL tags only, no LLM, so ``reviewed`` is False.
        """
        from sources.sec.canonical_mapper import to_canonical
        from core.validators import validate
        from core.output import build_reconciled_result

        accn  = normalise_accn(accession_id)
        raw   = self._ep.company_facts(cik)
        meta  = self._ep.filing_meta(cik, accn)
        facts = raw.get("facts", {})
        name  = raw.get("entityName", "")

        period_end  = meta.get("period", "")
        filed_date  = meta.get("filed", "")
        form        = meta.get("form", "10-K")
        fiscal_year = int(period_end[:4]) if period_end else None

        ifrs     = is_ifrs_filer(facts)
        currency = _detect_currency(facts.get("ifrs-full", {})) if ifrs else \
            _detect_gaap_currency(facts.get("us-gaap", {}), form)
        standard = "IFRS" if ifrs else "GAAP"

        snapshot = self._extractor.build_snapshot(facts, accn, period_end)
        d = self._extractor.extract(snapshot, facts, fiscal_year or 2024, _ALL_FIELDS)

        flat       = to_canonical(d, company_name=name, fiscal_year=fiscal_year,
                                  period_end=period_end, filed_date=filed_date,
                                  currency=currency, standard=standard)
        validation = validate(flat, expected_company_name=name)
        # If validation fails, the reconcile plugin (opt-in) re-reads the XBRL snapshot — the
        # full set of tags+values for this filing — to fix what the static tag map missed.
        result = build_reconciled_result(flat, validation, source="edgar", raw=snapshot, company_name=name)

        # Filing identity only — download/view links have their own endpoints.
        envelope = {
            "company_id":   f"sec-{cik}",
            "company_name": name,
            "source":       "edgar",
            "report_id":    accession_id,
            "period_end":   period_end,
            "filed_date":   filed_date,
            "form":         form,
        }
        return {**envelope, **result.model_dump()}

    def get_all_financials(self, cik: str) -> list[FilingFinancials]:
        """
        CIK → structured financials for every annual filing, newest first.
        Only 2 EDGAR API calls total (submissions + company_facts).
        """
        raw     = self._ep.company_facts(cik)
        facts   = raw.get("facts", {})
        name    = raw.get("entityName", "")
        filings = self.get_filings(cik)

        results = []
        for filing in filings:
            accn = normalise_accn(filing.accession_id)
            meta = {
                "period": filing.period_end,
                "filed":  filing.filed_date,
                "form":   filing.form,
            }
            results.append(self._build_one_filing(cik, accn, meta, facts, name))
        return results

    # ── Documents ─────────────────────────────────────────────────────────────

    def get_filing_index(self, cik: str, accession_id: str) -> dict:
        return self._ep.filing_index(cik, accession_id)

    def download_document(
        self, cik: str, accession_id: str, fmt: str
    ) -> tuple[str | bytes, str, str]:
        """
        Download a filing document.
        fmt: 'pdf' | 'html'
        Returns (content, filename, media_type).
        """
        want_pdf = fmt.lower() == "pdf"
        target   = None

        if want_pdf:
            index = self._ep.filing_index(cik, accession_id)
            for d in index.get("documents", []):
                name  = (d.get("document") or "").lower()
                dtype = (d.get("type") or "").lower()
                if name.endswith(".pdf") or "pdf" in dtype:
                    target = d["document"]
                    break
            if not target:
                target = index.get("primary_doc")
        else:
            target = self._ep.primary_doc(cik, accession_id)

        if not target:
            raise ValueError(f"No document found for accession {accession_id}")

        content = self._ep.filing_document(cik, normalise_accn(accession_id), target)
        media_type = (
            "application/pdf"
            if target.lower().endswith(".pdf") or isinstance(content, bytes)
            else "text/html"
        )
        return content, target, media_type

    def get_document_url(self, cik: str, accession_id: str, fmt: str = "html") -> str | None:
        """Direct URL to the primary filing document on SEC.gov — no content download."""
        accn         = normalise_accn(accession_id)
        accn_clean   = accn.replace("-", "")
        cik_stripped = cik.lstrip("0")
        base         = f"https://www.sec.gov/Archives/edgar/data/{cik_stripped}/{accn_clean}/"

        if fmt == "pdf":
            try:
                index = self._ep.filing_index(cik, accession_id)
                for d in index.get("documents", []):
                    name  = (d.get("document") or "").lower()
                    dtype = (d.get("type") or "").lower()
                    if name.endswith(".pdf") or "pdf" in dtype:
                        return base + d["document"]
            except Exception:
                pass
            return None

        primary = self._ep.primary_doc(cik, accession_id)
        return (base + primary) if primary else None

    def get_viewer_url(self, cik: str, accession_id: str) -> str:
        accn_dashed  = normalise_accn(accession_id)
        accn_clean   = accn_dashed.replace("-", "")
        cik_stripped = cik.lstrip("0")
        return (
            f"https://www.sec.gov/Archives/edgar/data/"
            f"{cik_stripped}/{accn_clean}/{accn_dashed}-index.htm"
        )

    def fetch_submissions(self, cik: str) -> dict:
        return self._ep.submissions(cik)

    # ── Raw / debug endpoints ─────────────────────────────────────────────────

    def get_raw(self, cik: str, accession_id: str) -> dict:
        """All XBRL tags for this accession, exactly as returned by EDGAR."""
        accn  = normalise_accn(accession_id)
        raw   = self._ep.company_facts(cik)
        facts = raw.get("facts", {})
        meta  = self._ep.filing_meta(cik, accn)

        tags: dict = {}
        all_items = (
            list(facts.get("us-gaap",   {}).items()) +
            list(facts.get("ifrs-full", {}).items())
        )
        for tag, entry in all_items:
            for unit, recs in entry.get("units", {}).items():
                matching = [r for r in recs if r.get("accn") == accn]
                if matching:
                    tags[tag] = {"unit": unit, "records": matching}

        return {
            "cik":          cik,
            "accession_id": accn,
            "period_end":   meta.get("period", ""),
            "filed_date":   meta.get("filed", ""),
            "form":         meta.get("form", ""),
            "total_tags":   len(tags),
            "tags":         tags,
        }

    def get_raw_by_year(self, cik: str, accession_id: str) -> dict:
        """All XBRL tags grouped by year — current + prior year comparatives."""
        accn  = normalise_accn(accession_id)
        raw   = self._ep.company_facts(cik)
        facts = raw.get("facts", {})
        meta  = self._ep.filing_meta(cik, accn)

        years: dict[str, dict[str, float]] = {}
        all_items = (
            list(facts.get("us-gaap",   {}).items()) +
            list(facts.get("ifrs-full", {}).items())
        )
        for tag, entry in all_items:
            for unit, recs in entry.get("units", {}).items():
                if unit.lower() in ("shares", "pure"):
                    continue
                for r in recs:
                    if r.get("accn") != accn:
                        continue
                    period = r.get("end") or r.get("instant") or ""
                    year   = period[:4] if len(period) >= 4 else ""
                    if not year:
                        continue
                    if year not in years:
                        years[year] = {}
                    if tag not in years[year]:
                        years[year][tag] = r.get("val")

        return {
            "cik":          cik,
            "accession_id": accn,
            "period_end":   meta.get("period", ""),
            "filed_date":   meta.get("filed", ""),
            "form":         meta.get("form", ""),
            "currency":     "USD",
            "years":        years,
        }

    def get_snapshot(self, cik: str, accession_id: str) -> dict:
        """XBRL tags after applying our period + form filters — one value per tag."""
        accn       = normalise_accn(accession_id)
        raw        = self._ep.company_facts(cik)
        facts      = raw.get("facts", {})
        meta       = self._ep.filing_meta(cik, accn)
        period_end = meta.get("period", "")

        snapshot = self._extractor.build_snapshot(facts, accn, period_end)
        return {
            "cik":          cik,
            "accession_id": accn,
            "period_end":   period_end,
            "filed_date":   meta.get("filed", ""),
            "form":         meta.get("form", ""),
            "total_tags":   len(snapshot),
            "snapshot":     snapshot,
        }

    def get_mapped(self, cik: str, accession_id: str) -> dict:
        """Taxonomy mapping result: which tag was used for each field and its value."""
        accn        = normalise_accn(accession_id)
        raw         = self._ep.company_facts(cik)
        facts       = raw.get("facts", {})
        meta        = self._ep.filing_meta(cik, accn)
        period_end  = meta.get("period", "")
        fiscal_year = int(period_end[:4]) if period_end else 2024

        snapshot = self._extractor.build_snapshot(facts, accn, period_end)
        # Routes automatically: IFRS tags for 20-F filers, GAAP for 10-K filers
        resolved = self._extractor.tags_for_filer(facts, fiscal_year)

        mapped: dict = {}
        for field in sorted(_ALL_FIELDS):
            found = None
            for tag in resolved.get(field, []):
                if tag in snapshot:
                    found = {"tag": tag, "value": snapshot[tag]}
                    break
            mapped[field] = found

        return {
            "cik":          cik,
            "accession_id": accn,
            "period_end":   period_end,
            "fiscal_year":  fiscal_year,
            "total_mapped": sum(1 for v in mapped.values() if v is not None),
            "total_fields": len(mapped),
            "mapped":       mapped,
        }

    def gaap_tags_for_year(self, year: int) -> dict[str, list[str]]:
        return self._extractor.gaap_tags(year)

    # ── Private: build helpers ────────────────────────────────────────────────

    def _build_one_filing(
        self, cik: str, accn: str, meta: dict, facts: dict, name: str
    ) -> FilingFinancials:
        period_end  = meta.get("period", "")
        filed_date  = meta.get("filed", "")
        form        = meta.get("form", "10-K")
        fiscal_year = int(period_end[:4]) if period_end else None

        ifrs     = is_ifrs_filer(facts)
        if ifrs:
            currency = _detect_currency(facts.get("ifrs-full", {}))
        else:
            currency = _detect_gaap_currency(facts.get("us-gaap", {}), form)
        standard = "IFRS" if ifrs else "GAAP"

        snapshot = self._extractor.build_snapshot(facts, accn, period_end)
        d = self._extractor.extract(snapshot, facts, fiscal_year or 2024, _ALL_FIELDS)

        return FilingFinancials(
            cik=cik,
            name=name,
            accession_id=accn,
            fiscal_year=fiscal_year,
            period_end=period_end,
            filed_date=filed_date,
            form=form,
            filing_standard=standard,
            reporting_currency=currency,
            income_statement=builder.build_income_statement(fiscal_year, period_end, form, d),
            balance_sheet=builder.build_balance_sheet(fiscal_year, period_end, form, d),
            cash_flow=builder.build_cash_flow(fiscal_year, period_end, form, d),
        )

    def _build_all_years(
        self, cik: str, ticker: str, raw: dict
    ) -> CompanyFinancials:
        facts = raw.get("facts", {})

        period_data: dict[str, dict] = {}
        for field in _ALL_FIELDS:
            for end, rec in self._extractor.pick_tag_values(facts, field, 2024).items():
                if end not in period_data:
                    period_data[end] = {"form": rec.get("form", "10-K")}
                period_data[end][field] = rec["val"]

        income_statements, balance_sheets, cash_flows = [], [], []
        for end, d in sorted(period_data.items()):
            # Use int(end[:4]) — NOT the EDGAR fy field.
            # EDGAR stamps comparative periods in a 10-K with the CURRENT filing's fy,
            # so fy=2025 on a June-2023 record pulled from the FY2025 10-K is wrong.
            fy   = int(end[:4])
            form = d.get("form", "10-K")
            inc  = builder.build_income_statement(fy, end, form, d)
            bal  = builder.build_balance_sheet(fy, end, form, d)
            cf   = builder.build_cash_flow(fy, end, form, d)
            if inc: income_statements.append(inc)
            if bal: balance_sheets.append(bal)
            if cf:  cash_flows.append(cf)

        return CompanyFinancials(
            cik=cik,
            ticker=ticker.upper(),
            name=raw.get("entityName", ""),
            income_statements=income_statements,
            balance_sheets=balance_sheets,
            cash_flows=cash_flows,
        )
