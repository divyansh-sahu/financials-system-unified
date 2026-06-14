"""
ChService — public interface for all Companies House data operations.

This is the only class API routes need to import.
"""

from config import COMPANIES_HOUSE, ALL_FIELDS
from llm.config import API_KEY as LLM_API_KEY, PROVIDER as LLM_PROVIDER
from models.ch import (
    CompanyProfile, AccountsInfo, Address, RegisteredAddress,
    ChFilingInfo, OfficerInfo, DateOfBirth, PSCInfo,
    ChFilingFinancials,
)
from .client    import ChClient
from .endpoints import ChEndpoints
from .ixbrl     import build_snapshot, build_full_snapshot, detect_filing_standard
from .extractor import ChExtractor
from llm.extractor import PdfFinancialExtractor
import builder


_ACCOUNTS_TYPES = COMPANIES_HOUSE["accounts_types"]


def _normalise_number(number: str) -> str:
    n = number.strip().upper()
    if n.isdigit():
        return n.zfill(8)
    return n


def _reg_addr(raw: dict | None) -> RegisteredAddress | None:
    """CH address → unified RegisteredAddress (used in CompanyProfile)."""
    if not raw:
        return None
    return RegisteredAddress(
        line_1=raw.get("address_line_1"),
        line_2=raw.get("address_line_2"),
        city=raw.get("locality"),
        region=raw.get("region"),
        postal_code=raw.get("postal_code"),
        country=raw.get("country") or "United Kingdom",
    )


def _addr(raw: dict | None) -> Address | None:
    """CH address → Address (used for officers and PSCs)."""
    if not raw:
        return None
    return Address(
        address_line_1=raw.get("address_line_1"),
        address_line_2=raw.get("address_line_2"),
        locality=raw.get("locality"),
        region=raw.get("region"),
        postal_code=raw.get("postal_code"),
        country=raw.get("country"),
        care_of=raw.get("care_of"),
        po_box=raw.get("po_box"),
    )


def _extract_doc_id(filing: dict) -> str | None:
    links    = filing.get("links", {})
    meta_url = links.get("document_metadata", "")
    if meta_url:
        parts = meta_url.rstrip("/").split("/")
        try:
            idx = parts.index("document")
            return parts[idx + 1]
        except (ValueError, IndexError):
            pass
    return None


class ChService:

    def __init__(self, api_key: str | None = None):
        self._client        = ChClient(api_key)
        self._ep            = ChEndpoints(self._client)
        self._extractor     = ChExtractor()
        self._pdf_extractor = PdfFinancialExtractor() if (LLM_API_KEY or LLM_PROVIDER == "google") else None

    # ── Company lookup ────────────────────────────────────────────────────────

    def get_company(self, number: str) -> CompanyProfile:
        n   = _normalise_number(number)
        raw = self._ep.company(n)

        accts_raw = raw.get("accounts")
        accounts  = None
        if accts_raw:
            last = accts_raw.get("last_accounts", {})
            accounts = AccountsInfo(
                next_due=accts_raw.get("next_due"),
                last_accounts=last if last else None,
                accounting_reference_date=accts_raw.get("accounting_reference_date"),
                overdue=accts_raw.get("overdue"),
            )

        return CompanyProfile(
            id=raw.get("company_number", n),
            source="companies_house",
            name=raw.get("company_name", ""),
            status=raw.get("company_status"),
            entity_type=raw.get("type"),
            date_of_creation=raw.get("date_of_creation"),
            date_of_cessation=raw.get("date_of_cessation"),
            jurisdiction=raw.get("jurisdiction"),
            sic_codes=raw.get("sic_codes", []),
            registered_address=_reg_addr(raw.get("registered_office_address")),
            accounts=accounts,
            has_charges=raw.get("has_charges", False),
            has_insolvency_history=raw.get("has_insolvency_history", False),
        )

    def search(self, query: str, limit: int = 20) -> list[CompanyProfile]:
        raw      = self._ep.search(query, items_per_page=limit)
        profiles = []
        for item in raw.get("items", []):
            accts_raw = item.get("accounts")
            accounts  = None
            if accts_raw:
                last = accts_raw.get("last_accounts", {})
                accounts = AccountsInfo(
                    next_due=accts_raw.get("next_due"),
                    last_accounts=last if last else None,
                    accounting_reference_date=accts_raw.get("accounting_reference_date"),
                    overdue=accts_raw.get("overdue"),
                )
            profiles.append(CompanyProfile(
                id=item.get("company_number", ""),
                source="companies_house",
                name=item.get("title", ""),
                status=item.get("company_status"),
                entity_type=item.get("company_type"),
                date_of_creation=item.get("date_of_creation"),
                date_of_cessation=item.get("date_of_cessation"),
                registered_address=_reg_addr(item.get("registered_office_address")),
                sic_codes=item.get("sic_codes", []),
                accounts=accounts,
            ))
        return profiles

    # ── Filing history ────────────────────────────────────────────────────────

    def get_filings(self, number: str, base_url: str = "", limit: int = 100) -> list[ChFilingInfo]:
        n     = _normalise_number(number)
        items = self._ep.all_filings(n, limit=limit)
        return [self._build_filing_info(f, base_url) for f in items]

    def get_accounts_filings(self, number: str, base_url: str = "") -> list[ChFilingInfo]:
        n     = _normalise_number(number)
        items = self._ep.all_filings(n, category="accounts")
        return [self._build_filing_info(f, base_url) for f in items]

    # ── Officers ──────────────────────────────────────────────────────────────

    def get_officers(self, number: str, active_only: bool = False) -> list[OfficerInfo]:
        n      = _normalise_number(number)
        items  = self._ep.all_officers(n)
        result = []
        for o in items:
            if active_only and o.get("resigned_on"):
                continue
            dob_raw = o.get("date_of_birth", {})
            dob = DateOfBirth(
                month=dob_raw.get("month"),
                year=dob_raw.get("year"),
            ) if dob_raw else None
            result.append(OfficerInfo(
                name=o.get("name", ""),
                officer_role=o.get("officer_role", ""),
                appointed_on=o.get("appointed_on"),
                resigned_on=o.get("resigned_on"),
                nationality=o.get("nationality"),
                occupation=o.get("occupation"),
                country_of_residence=o.get("country_of_residence"),
                date_of_birth=dob,
                address=_addr(o.get("address")),
            ))
        return result

    # ── PSCs ──────────────────────────────────────────────────────────────────

    def get_pscs(self, number: str) -> list[PSCInfo]:
        n   = _normalise_number(number)
        raw = self._ep.pscs(n)
        result = []
        for p in raw.get("items", []):
            dob_raw = p.get("date_of_birth", {})
            dob = DateOfBirth(
                month=dob_raw.get("month"),
                year=dob_raw.get("year"),
            ) if dob_raw else None
            result.append(PSCInfo(
                name=p.get("name"),
                kind=p.get("kind"),
                natures_of_control=p.get("natures_of_control", []),
                notified_on=p.get("notified_on"),
                ceased_on=p.get("ceased_on"),
                nationality=p.get("nationality"),
                country_of_residence=p.get("country_of_residence"),
                date_of_birth=dob,
                address=_addr(p.get("address")),
            ))
        return result

    # ── Financials ────────────────────────────────────────────────────────────

    def get_financials(self, number: str, max_filings: int = 5) -> list[ChFilingFinancials]:
        n       = _normalise_number(number)
        profile = self.get_company(n)
        filings = self.get_accounts_filings(n)
        results = []

        for fil in filings[:max_filings]:
            if not fil.document_id:
                continue
            try:
                html = self._ep.document_html(fil.document_id)
                fin  = self._build_filing_financials(n, profile.name, fil, html)
                results.append(fin)
            except Exception:
                continue

        return results

    def get_filing_financials(self, number: str, transaction_id: str, base_url: str = "") -> ChFilingFinancials | None:
        """Structured financials for one specific filing by transaction_id."""
        import cache

        n = _normalise_number(number)

        # Always look up filing + generate fresh S3 URL — pre-signed URLs expire in 60s,
        # so we can't rely on whatever was stored in the cache.
        profile = self.get_company(n)
        filings = self.get_accounts_filings(n, base_url=base_url)
        fil     = next((f for f in filings if f.transaction_id == transaction_id), None)
        if not fil:
            return None

        s3_url = self._ep.document_direct_url(fil.document_id, "pdf") if fil.document_id else None

        # ── Cache hit — use cached financials, inject fresh S3 URL ───────────
        cached = cache.get(transaction_id)
        if cached:
            result = ChFilingFinancials(**cached)
            result.download_url = s3_url
            return result

        if not fil.document_id:
            return ChFilingFinancials(
                company_number=n, company_name=profile.name,
                transaction_id=transaction_id, period_end=fil.period_end or "",
                filed_date=fil.filed_date, form=fil.form,
                view_url=fil.view_url,
                parse_note="No document available for this filing.",
            )

        # Pass 1: try iXBRL (fast, free — not cached)
        ixbrl_error = None
        try:
            html   = self._ep.document_html(fil.document_id)
            result = self._build_filing_financials(n, profile.name, fil, html)
            result.download_url = s3_url
            return result
        except Exception as e:
            ixbrl_error = str(e)
            print(f"[ch] iXBRL pass failed for {transaction_id}: {e}")

        # Pass 2: PDF + LLM
        llm_error = None
        if self._pdf_extractor:
            try:
                pdf_bytes = self._ep.document_pdf(fil.document_id)
                extracted = self._pdf_extractor.extract(pdf_bytes, period_end=fil.period_end or "")
                result    = self._build_from_llm(n, profile.name, fil, s3_url, extracted)
                cache.store(transaction_id, "companies_house", n, fil.period_end or "", result.model_dump())
                return result
            except Exception as e:
                llm_error = str(e)
                print(f"[ch] LLM pass failed for {transaction_id}: {e}")
        else:
            llm_error = "LLM extractor not initialised (check GCP_CREDENTIALS_JSON / LLM_PROVIDER env vars)"
            print(f"[ch] {llm_error}")

        note = f"iXBRL: {ixbrl_error} | LLM: {llm_error}"
        return ChFilingFinancials(
            company_number=n, company_name=profile.name,
            transaction_id=transaction_id, period_end=fil.period_end or "",
            filed_date=fil.filed_date, form=fil.form,
            download_url=s3_url, view_url=fil.view_url,
            parse_note=note,
        )

    def get_raw_filing(self, number: str, transaction_id: str) -> dict | None:
        """All tags grouped by year. Uses iXBRL if available, falls back to LLM cache."""
        import cache

        n       = _normalise_number(number)
        filings = self.get_accounts_filings(n)
        fil     = next((f for f in filings if f.transaction_id == transaction_id), None)
        if not fil:
            return None

        # Try iXBRL first (free, fast)
        if fil.document_id:
            try:
                html = self._ep.document_html(fil.document_id)
                years, period_end, currency = build_full_snapshot(html)
                return {
                    "company_number": n,
                    "transaction_id": transaction_id,
                    "period_end":     period_end,
                    "filed_date":     fil.filed_date,
                    "form":           fil.form,
                    "currency":       currency,
                    "source":         "ixbrl",
                    "years":          years,
                }
            except Exception as e:
                print(f"[ch/raw] iXBRL failed for {transaction_id}: {e}")

        # Fall back to LLM cache — don't re-hit the API if we already extracted this
        cached = cache.get(transaction_id)
        if cached:
            period_end = cached.get("period_end") or fil.period_end or ""
            year = period_end[:4] if period_end else "unknown"
            fields: dict = {}
            for section in ("income_statement", "balance_sheet", "cash_flow"):
                block = cached.get(section) or {}
                if isinstance(block, dict):
                    for k, v in block.items():
                        if v is not None:
                            fields[k] = v
            return {
                "company_number": n,
                "transaction_id": transaction_id,
                "period_end":     period_end,
                "filed_date":     fil.filed_date,
                "form":           fil.form,
                "currency":       cached.get("reporting_currency") or "GBP",
                "source":         "llm_cache",
                "years":          {year: fields},
            }

        return None

    def get_latest_financials(self, number: str) -> ChFilingFinancials | None:
        results = self.get_financials(number, max_filings=1)
        return results[0] if results else None

    def get_document_url(self, number: str, transaction_id: str, fmt: str = "pdf") -> str | None:
        """Return the direct pre-signed S3 URL for the filing document."""
        n       = _normalise_number(number)
        filings = self.get_accounts_filings(n)
        fil     = next((f for f in filings if f.transaction_id == transaction_id), None)
        if not fil or not fil.document_id:
            return None
        return self._ep.document_direct_url(fil.document_id, fmt)

    def download_accounts(
        self, number: str, transaction_id: str, fmt: str = "html"
    ) -> tuple[str | bytes, str]:
        n       = _normalise_number(number)
        filings = self.get_accounts_filings(n)
        fil     = next((f for f in filings if f.transaction_id == transaction_id), None)
        if not fil or not fil.document_id:
            raise ValueError(f"No document found for transaction {transaction_id}")
        if fmt == "pdf":
            content = self._ep.document_pdf(fil.document_id)
            return content, "application/pdf"
        content = self._ep.document_html(fil.document_id)
        return content, "application/xhtml+xml"

    # ── Private helpers ───────────────────────────────────────────────────────

    def _build_filing_info(self, raw: dict, base_url: str = "") -> ChFilingInfo:
        self_link = raw.get("links", {}).get("self", "")
        parts  = self_link.split("/")
        number = parts[2] if len(parts) > 2 else ""

        txn_id   = raw.get("transaction_id", "")
        doc_id   = _extract_doc_id(raw)
        category = raw.get("category")

        download_url = (
            f"{base_url}/company/{number}/financial-statements/{txn_id}/download"
            if category == "accounts" and doc_id else None
        )
        view_url = (
            f"https://find-and-update.company-information.service.gov.uk"
            f"/company/{number}/filing-history"
            if number else None
        )

        return ChFilingInfo(
            transaction_id=txn_id,
            form=raw.get("type", ""),
            period_end=raw.get("action_date"),
            filed_date=raw.get("date", ""),
            has_ixbrl=bool(doc_id),
            download_url=download_url,
            view_url=view_url,
            document_id=doc_id,
        )

    def _build_from_llm(
        self,
        number: str,
        company_name: str,
        fil: ChFilingInfo,
        s3_url: str | None,
        extracted,
    ) -> ChFilingFinancials:
        """Build ChFilingFinancials from LLM-extracted data."""
        d        = extracted.to_flat_dict()
        period   = extracted.period_end or fil.period_end or ""
        fy       = int(period[:4]) if period and len(period) >= 4 else None

        return ChFilingFinancials(
            company_number=number,
            company_name=company_name,
            transaction_id=fil.transaction_id,
            period_end=period,
            filed_date=fil.filed_date,
            form=fil.form,
            filing_standard=extracted.filing_standard,
            reporting_currency=extracted.reporting_currency,
            download_url=s3_url,
            view_url=fil.view_url,
            income_statement=builder.build_income_statement(fy, period, fil.form, d),
            balance_sheet=builder.build_balance_sheet(fy, period, fil.form, d),
            cash_flow=builder.build_cash_flow(fy, period, fil.form, d),
        )

    def _build_filing_financials(
        self,
        number: str,
        company_name: str,
        fil: ChFilingInfo,
        html: str,
    ) -> ChFilingFinancials:
        snapshot, period_end, currency = build_snapshot(html)
        standard = detect_filing_standard(html)

        d  = self._extractor.extract(snapshot, ALL_FIELDS)
        fy = int(period_end[:4]) if period_end and len(period_end) >= 4 else None

        return ChFilingFinancials(
            company_number=number,
            company_name=company_name,
            transaction_id=fil.transaction_id,
            period_end=period_end or fil.period_end or "",
            filed_date=fil.filed_date,
            form=fil.form,
            filing_standard=standard,
            reporting_currency=currency,
            download_url=fil.download_url,
            view_url=fil.view_url,
            income_statement=builder.build_income_statement(fy, period_end or "", fil.form, d),
            balance_sheet=builder.build_balance_sheet(fy, period_end or "", fil.form, d),
            cash_flow=builder.build_cash_flow(fy, period_end or "", fil.form, d),
        )
