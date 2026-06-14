"""
ChService — public interface for all Companies House data operations.

Mirrors the pattern of EdgarService. This is the only class API routes need.

Call pattern:
  service = ChService()
  profile = service.get_company("12345678")
  fin     = service.get_financials("12345678")
"""

from config import EDGAR, COMPANIES_HOUSE
from models.ch import (
    CompanyProfile, AccountsInfo, Address,
    ChFilingInfo, OfficerInfo, DateOfBirth, PSCInfo,
    ChFilingFinancials,
)
from .client    import ChClient
from .endpoints import ChEndpoints
from .ixbrl     import build_snapshot, detect_filing_standard
from .extractor import ChExtractor
from edgar import builder   # reuse the same builder functions

_ALL_FIELDS = EDGAR["income_fields"] | EDGAR["balance_fields"] | EDGAR["cashflow_fields"]
_ACCOUNTS_TYPES = COMPANIES_HOUSE["accounts_types"]


def _normalise_number(number: str) -> str:
    """
    Return an 8-character company number.
    Purely numeric numbers are zero-padded; Scottish/other prefixes left as-is.
    """
    n = number.strip().upper()
    if n.isdigit():
        return n.zfill(8)
    return n


def _addr(raw: dict | None) -> Address | None:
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
    """Extract the document ID from a filing-history item's links."""
    links = filing.get("links", {})
    # links.document_metadata  →  ".../document/{id}/metadata"
    meta_url = links.get("document_metadata", "")
    if meta_url:
        parts = meta_url.rstrip("/").split("/")
        # URL structure: .../document/{id}/metadata
        try:
            idx = parts.index("document")
            return parts[idx + 1]
        except (ValueError, IndexError):
            pass
    return None


class ChService:

    def __init__(self, api_key: str | None = None):
        self._client    = ChClient(api_key)
        self._ep        = ChEndpoints(self._client)
        self._extractor = ChExtractor()

    # ── Company lookup ────────────────────────────────────────────────────────

    def get_company(self, number: str) -> CompanyProfile:
        """Company number → CompanyProfile."""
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
            company_number=raw.get("company_number", n),
            company_name=raw.get("company_name", ""),
            company_status=raw.get("company_status"),
            company_status_detail=raw.get("company_status_detail"),
            company_type=raw.get("type"),
            date_of_creation=raw.get("date_of_creation"),
            date_of_cessation=raw.get("date_of_cessation"),
            jurisdiction=raw.get("jurisdiction"),
            registered_office_address=_addr(raw.get("registered_office_address")),
            sic_codes=raw.get("sic_codes", []),
            accounts=accounts,
            has_charges=raw.get("has_charges", False),
            has_insolvency_history=raw.get("has_insolvency_history", False),
            registered_office_is_in_dispute=raw.get("registered_office_is_in_dispute", False),
            undeliverable_registered_office_address=raw.get(
                "undeliverable_registered_office_address", False
            ),
        )

    def search(self, query: str, limit: int = 20) -> list[CompanyProfile]:
        """Company name / number search → list of CompanyProfiles (lightweight)."""
        raw  = self._ep.search(query, items_per_page=limit)
        profiles = []
        for item in raw.get("items", []):
            profiles.append(CompanyProfile(
                company_number=item.get("company_number", ""),
                company_name=item.get("title", ""),
                company_status=item.get("company_status"),
                company_type=item.get("company_type"),
                date_of_creation=item.get("date_of_creation"),
                date_of_cessation=item.get("date_of_cessation"),
                registered_office_address=_addr(item.get("registered_office_address")),
                sic_codes=item.get("sic_codes", []),
            ))
        return profiles

    # ── Filing history ────────────────────────────────────────────────────────

    def get_filings(self, number: str) -> list[ChFilingInfo]:
        """Company number → all filing history, newest first."""
        n     = _normalise_number(number)
        items = self._ep.all_filings(n)
        return [self._build_filing_info(f) for f in items]

    def get_accounts_filings(self, number: str) -> list[ChFilingInfo]:
        """Company number → only annual accounts filings, newest first."""
        n     = _normalise_number(number)
        items = self._ep.all_filings(n, category="accounts")
        return [self._build_filing_info(f) for f in items]

    # ── Officers ──────────────────────────────────────────────────────────────

    def get_officers(self, number: str, active_only: bool = False) -> list[OfficerInfo]:
        """Company number → all officers (directors, secretaries, etc.)."""
        n     = _normalise_number(number)
        items = self._ep.all_officers(n)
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
        """Company number → persons with significant control."""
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

    def get_financials(
        self, number: str, max_filings: int = 5
    ) -> list[ChFilingFinancials]:
        """
        Company number → structured financials from annual accounts filings.
        Downloads and parses iXBRL for up to max_filings most recent accounts.
        """
        n        = _normalise_number(number)
        profile  = self.get_company(n)
        filings  = self.get_accounts_filings(n)
        results  = []

        for fil in filings[:max_filings]:
            doc_id = fil.document_id
            if not doc_id:
                continue
            try:
                html = self._ep.document_html(doc_id)
                fin  = self._build_filing_financials(n, profile.company_name, fil, html)
                results.append(fin)
            except Exception:
                continue

        return results

    def get_latest_financials(self, number: str) -> ChFilingFinancials | None:
        """Company number → most recent accounts filing financials."""
        results = self.get_financials(number, max_filings=1)
        return results[0] if results else None

    def download_accounts(
        self, number: str, transaction_id: str, fmt: str = "html"
    ) -> tuple[str | bytes, str]:
        """
        Download the accounts document for a specific filing.
        Returns (content, media_type).
        """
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

    def _build_filing_info(self, raw: dict) -> ChFilingInfo:
        return ChFilingInfo(
            transaction_id=raw.get("transaction_id", ""),
            type=raw.get("type", ""),
            category=raw.get("category"),
            description=raw.get("description"),
            date=raw.get("date", ""),
            action_date=raw.get("action_date"),
            document_id=_extract_doc_id(raw),
            links=raw.get("links", {}),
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

        d = self._extractor.extract(snapshot, _ALL_FIELDS)

        fy = int(period_end[:4]) if period_end and len(period_end) >= 4 else None

        return ChFilingFinancials(
            company_number=number,
            company_name=company_name,
            transaction_id=fil.transaction_id,
            period_end=period_end or fil.action_date or "",
            filed_date=fil.date,
            filing_type=fil.type,
            filing_standard=standard,
            reporting_currency=currency,
            income_statement=builder.build_income_statement(fy, period_end or "", fil.type, d),
            balance_sheet=builder.build_balance_sheet(fy, period_end or "", fil.type, d),
            cash_flow=builder.build_cash_flow(fy, period_end or "", fil.type, d),
        )
