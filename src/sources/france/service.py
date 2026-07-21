"""FranceService — public interface for French company financials (INPI RNE).

Structured path only for now: INPI 'bilansSaisis' → liasse mapper → canonical, reusing
core (scaling, validation, metrics, output). No LLM. PDF fallback (the 'bilans'
documents → Gemini) is a later addition.
"""

from __future__ import annotations

from core.output import build_reconciled_result
from core.scaling import apply_scale
from core.validators import validate

from .client import InpiClient
from .mapper import map_bilan, raw_codes, form_label

# INPI returns everything in French; the whole API speaks English, so translate the
# director records (the only free-text French that reaches a normalised response).
_OFFICER_TYPE_EN = {"personne physique": "individual", "personne morale": "legal entity"}

# Common French corporate roles → English. Unmapped roles fall through unchanged.
_OFFICER_ROLE_EN = {
    "Président": "President",
    "Vice-Président": "Vice-President",
    "Président du conseil d'administration": "Chairman of the Board",
    "Président du conseil de surveillance": "Chairman of the Supervisory Board",
    "Président directeur général": "Chairman and CEO",
    "Président du directoire": "Chairman of the Management Board",
    "Directeur général": "Chief Executive Officer",
    "Directeur général délégué": "Deputy Chief Executive Officer",
    "Administrateur": "Director",
    "Membre du conseil d'administration": "Board Member",
    "Membre du conseil de surveillance": "Supervisory Board Member",
    "Membre du directoire": "Management Board Member",
    "Gérant": "Manager",
    "Co-gérant": "Co-Manager",
    "Associé": "Partner",
    "Associé indéfiniment responsable": "Unlimited Liability Partner",
    "Commissaire aux comptes titulaire": "Statutory Auditor",
    "Commissaire aux comptes suppléant": "Deputy Statutory Auditor",
    "Trésorier": "Treasurer",
    "Secrétaire": "Secretary",
    "Liquidateur": "Liquidator",
    "Autre": "Other",
}


def _role_en(role: str | None) -> str | None:
    if not role:
        return role
    return _OFFICER_ROLE_EN.get(role.strip(), role)


def _officer_en(d: dict) -> dict:
    """Map an INPI dirigeant (French keys) to the English officer shape."""
    kind = _OFFICER_TYPE_EN.get(d.get("type_dirigeant", ""), d.get("type_dirigeant"))
    if d.get("type_dirigeant") == "personne morale" or d.get("denomination"):
        return {
            "type":           kind,
            "name":           d.get("denomination"),
            "company_number": d.get("siren"),
            "role":           _role_en(d.get("qualite")),
        }
    return {
        "type":        kind,
        "last_name":   d.get("nom"),
        "first_names": d.get("prenoms"),
        "birth_year":  d.get("annee_de_naissance"),
        "birth_date":  d.get("date_de_naissance"),
        "role":        _role_en(d.get("qualite")),
        "nationality": d.get("nationalite"),
    }


class FranceService:
    def __init__(self, client: InpiClient | None = None):
        self._c = client or InpiClient()

    # ── search ──────────────────────────────────────────────────────────────────
    def search(self, query: str, limit: int = 10) -> list[dict]:
        out = []
        for r in self._c.search(query, per_page=limit):
            # The free search API already carries a `finances` map {year: {ca, resultat_net}}
            # for companies that publish — use its most recent year as the latest-report signal
            # (no extra INPI call). Small/private companies publish nothing → stays None.
            finances = r.get("finances") or {}
            latest_year = max(finances) if finances else None
            out.append({
                "id": f"fr-{r.get('siren')}",
                "name": r.get("nom_complet", ""),
                "source": "france",
                "location": (r.get("siege", {}) or {}).get("libelle_commune", ""),
                "activity": r.get("activite_principale", ""),
                "latest_financial_report": latest_year,
            })
        return out

    def get_company(self, siren: str) -> dict:
        siren = siren.replace("fr-", "")
        # The free search API by SIREN is the richest single (no-auth) snapshot — name,
        # address, activity, incorporation date and finances — so both the direct-lookup
        # search result and the profile endpoint come out fully populated.
        match = next((r for r in self._c.search(siren, per_page=5) if str(r.get("siren")) == siren), None)
        if match:
            siege = match.get("siege") or {}
            finances = match.get("finances") or {}
            status = {"A": "active", "C": "ceased"}.get(
                match.get("etat_administratif"), match.get("etat_administratif"))
            return {
                "id":               f"fr-{siren}",
                "name":             match.get("nom_complet", ""),
                "source":           "france",
                "siren":            siren,
                "status":           status,
                "location":         siege.get("libelle_commune", ""),
                "activity":         match.get("activite_principale", ""),
                "date_of_creation": match.get("date_creation"),
                "latest_financial_report": max(finances) if finances else None,
                "registered_address": {
                    "line_1":      siege.get("adresse"),
                    "city":        siege.get("libelle_commune"),
                    "postal_code": siege.get("code_postal"),
                    "country":     "France",
                },
            }
        # Fallback: authenticated RNE identity (name only) if the company isn't in the search index.
        c = self._c.company(siren)
        formality = c.get("formality", {}) or {}
        ident = ((formality.get("content", {}) or {}).get("personneMorale", {}) or {}).get("identite", {}) or {}
        return {
            "id": f"fr-{siren}",
            "name": (ident.get("entreprise", {}) or {}).get("denomination", ""),
            "source": "france",
            "siren": siren,
        }

    # A company often files several bilans for the SAME year: K (consolidated group),
    # C (standard parent-only), S (simplified), and specialist bank/insurance stubs (B/A).
    # For group financials the consolidated K is what you want, so it's ranked first within
    # a period. This is what makes /filing return the €2.7T BNP group, not the parent shell.
    _TYPE_RANK = {"K": 0, "C": 1, "S": 2}   # anything else (A/B/…) sorts last

    # ── list available annual accounts (structured) ─────────────────────────────
    def get_accounts_filings(self, siren: str) -> list[dict]:
        siren = siren.replace("fr-", "")
        att = self._c.attachments(siren)
        filings = []
        for b in att.get("bilansSaisis", []):
            if b.get("deleted"):
                continue
            # Skip empty placeholder filings — INPI often has a stub for the newest year
            # (filed before the structured data is populated) with every code zero. Listing
            # it would make it the "latest" and return FAILED. The data is already in-hand.
            if not any(raw_codes(b.get("bilanSaisi", {})).values()):
                continue
            filings.append({
                "report_id":  b.get("id"),
                "period_end": b.get("dateCloture"),
                "filed_date": b.get("dateDepot"),
                "type":       b.get("typeBilan"),
                "confidential": b.get("confidentiality") != "Public",
            })
        # Consolidated (K) first, then parent (C), then the rest; newest period first within
        # each type. So the primary filing is the latest *consolidated* group accounts — even
        # when a company also filed a more recent parent-only (C) bilan (e.g. TotalEnergies
        # filed a 2025 parent shell but its latest real group accounts are the 2024 K).
        filings.sort(key=lambda f: f.get("period_end") or "", reverse=True)          # newest first
        filings.sort(key=lambda f: self._TYPE_RANK.get(f.get("type"), 9))            # K, then C, then …
        return filings

    # ── structured financials → canonical ───────────────────────────────────────
    def get_filing_financials_canonical(self, siren: str, report_id: str) -> dict | None:
        siren = siren.replace("fr-", "")
        att = self._c.attachments(siren)
        bs = next((b for b in att.get("bilansSaisis", []) if b.get("id") == report_id), None)
        if bs is None:
            return None

        name = bs.get("denomination", "")
        bilan_saisi = bs.get("bilanSaisi", {})
        flat = map_bilan(bilan_saisi, company_name=name)
        scaled = apply_scale(flat)
        validation = validate(scaled)
        # On validation failure, the reconcile plugin (opt-in) re-reads the flattened liasse
        # codes to correct what the deterministic code map missed.
        result = build_reconciled_result(
            scaled, validation, source="france", raw=raw_codes(bilan_saisi), company_name=name,
        )

        envelope = {
            "company_id":   f"fr-{siren}",
            "company_name": name,
            "source":       "france",
            "report_id":    report_id,
            "period_end":   bs.get("dateCloture", ""),
            "filed_date":   bs.get("dateDepot", ""),
            "form":         form_label(bs.get("typeBilan", "")),
        }
        return {**envelope, **result.model_dump()}

    # ── raw liasse codes (the France equivalent of raw XBRL tags) ────────────────
    def get_raw_filing(self, siren: str, report_id: str) -> dict | None:
        """Every liasse code and its current-year value for one bilan, grouped by year —
        the France analogue of SEC's raw XBRL tags / CH's raw iXBRL tags."""
        siren = siren.replace("fr-", "")
        att = self._c.attachments(siren)
        bs = next((b for b in att.get("bilansSaisis", []) if b.get("id") == report_id), None)
        if bs is None:
            return None
        codes = raw_codes(bs.get("bilanSaisi", {}))
        period_end = bs.get("dateCloture", "")
        year = period_end[:4] if period_end else "current"
        return {
            "siren":      siren,
            "report_id":  report_id,
            "period_end": period_end,
            "filed_date": bs.get("dateDepot", ""),
            "form":       form_label(bs.get("typeBilan", "")),
            "currency":   "EUR",
            "source":     "inpi-liasse",
            "years":      {year: codes},
        }

    # ── document / viewer links ──────────────────────────────────────────────────
    def get_document_url(self, siren: str, report_id: str, fmt: str = "pdf") -> str | None:
        """The structured filing (bilansSaisi) and its filed PDF (bilan) are two views of the
        same document, linked by `numNat`. Resolve the report_id to that PDF and return its
        proxy path (INPI needs auth, so the bytes are served via /fr/document/...)."""
        siren = siren.replace("fr-", "")
        att = self._c.attachments(siren)
        saisi = next((b for b in att.get("bilansSaisis", []) if b.get("id") == report_id), None)
        if saisi is None:
            return None
        pdf = self._match_pdf(saisi, att.get("bilans", []))
        return f"/fr/document/annual_accounts/{pdf['id']}/download" if pdf else None

    @staticmethod
    def _match_pdf(saisi: dict, bilans: list[dict]) -> dict | None:
        """Find the filed-PDF bilan for a structured bilansSaisi — by numNat, then by
        (closing date + type) as a fallback."""
        num_nat = saisi.get("numNat")
        if num_nat:
            for b in bilans:
                if b.get("numNat") == num_nat and not b.get("deleted"):
                    return b
        for b in bilans:
            if (not b.get("deleted")
                    and b.get("dateCloture") == saisi.get("dateCloture")
                    and b.get("typeBilan") == saisi.get("typeBilan")):
                return b
        return None

    def get_viewer_url(self, siren: str) -> str:
        """Public INPI page for the company (all its filings, accounts and acts)."""
        siren = siren.replace("fr-", "")
        return f"https://data.inpi.fr/entreprises/{siren}"

    # ── France-specific: PDF documents (actes + bilans) ─────────────────────────
    # 'kind' is our public (English) label; the value is the INPI API collection it downloads from.
    _KINDS = {"legal_act": "actes", "annual_accounts": "bilans"}

    def list_documents(self, siren: str) -> dict:
        """Every INPI PDF attachment for a company — legal acts (actes) and the filed
        annual-account PDFs (bilans), each with a download path. Distinct from the
        structured bilansSaisis used for the canonical financials."""
        siren = siren.replace("fr-", "")
        att = self._c.attachments(siren)
        docs = []
        for a in att.get("actes", []):
            if a.get("deleted"):
                continue
            docs.append({
                "kind":         "legal_act",
                "id":           a.get("id"),
                "name":         a.get("nomDocument"),
                "filed_date":   a.get("dateDepot"),
                "type":         a.get("typeDocument"),
                "confidential": a.get("confidentiality") != "Public",
                "download_url": f"/fr/document/legal_act/{a.get('id')}/download",
            })
        for b in att.get("bilans", []):
            if b.get("deleted"):
                continue
            docs.append({
                "kind":         "annual_accounts",
                "id":           b.get("id"),
                "name":         b.get("nomDocument"),
                "filed_date":   b.get("dateDepot"),
                "period_end":   b.get("dateCloture"),
                "type":         b.get("typeBilan"),
                "confidential": b.get("confidentiality") != "Public",
                "download_url": f"/fr/document/annual_accounts/{b.get('id')}/download",
            })
        return {
            "siren":           siren,
            "legal_acts":      sum(1 for d in docs if d["kind"] == "legal_act"),
            "annual_accounts": sum(1 for d in docs if d["kind"] == "annual_accounts"),
            "documents":       docs,
        }

    def download_document(self, kind: str, doc_id: str) -> tuple[bytes, str, str] | None:
        """Fetch one PDF (proxied — INPI requires auth, so we stream the bytes ourselves).
        Returns (content, filename, media_type) or None if not found / not public."""
        collection = self._KINDS.get(kind)
        if collection is None:
            raise ValueError(f"kind must be 'legal_act' or 'annual_accounts', got {kind!r}")
        r = self._c.download(collection, doc_id)
        if r.status_code != 200:
            return None
        return r.content, f"{doc_id}.pdf", r.headers.get("Content-Type", "application/pdf")

    # ── France-specific: directors + raw RNE identity ───────────────────────────
    def get_officers(self, siren: str) -> list[dict]:
        """Company directors / dirigeants (from the free search API, which returns them cleanly)."""
        siren = siren.replace("fr-", "")
        for r in self._c.search(siren, per_page=1):
            if str(r.get("siren")) == siren:
                return [_officer_en(d) for d in (r.get("dirigeants") or [])]
        return []

    def get_raw_company(self, siren: str) -> dict:
        """Raw INPI RNE company JSON — full legal identity and formality data."""
        siren = siren.replace("fr-", "")
        return self._c.company(siren)
