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
from .mapper import map_bilan, raw_codes


class FranceService:
    def __init__(self, client: InpiClient | None = None):
        self._c = client or InpiClient()

    # ── search ──────────────────────────────────────────────────────────────────
    def search(self, query: str, limit: int = 10) -> list[dict]:
        out = []
        for r in self._c.search(query, per_page=limit):
            out.append({
                "id": f"fra-{r.get('siren')}",
                "name": r.get("nom_complet", ""),
                "source": "france",
                "location": (r.get("siege", {}) or {}).get("libelle_commune", ""),
                "activity": r.get("activite_principale", ""),
            })
        return out

    def get_company(self, siren: str) -> dict:
        siren = siren.replace("fra-", "")
        c = self._c.company(siren)
        formality = c.get("formality", {}) or {}
        ident = ((formality.get("content", {}) or {}).get("personneMorale", {}) or {}).get("identite", {}) or {}
        return {
            "id": f"fra-{siren}",
            "name": (ident.get("entreprise", {}) or {}).get("denomination", ""),
            "source": "france",
            "siren": siren,
        }

    # ── list available annual accounts (structured) ─────────────────────────────
    def get_accounts_filings(self, siren: str) -> list[dict]:
        siren = siren.replace("fra-", "")
        att = self._c.attachments(siren)
        filings = []
        for b in att.get("bilansSaisis", []):
            if b.get("deleted"):
                continue
            filings.append({
                "report_id":  b.get("id"),
                "period_end": b.get("dateCloture"),
                "filed_date": b.get("dateDepot"),
                "type":       b.get("typeBilan"),
                "confidential": b.get("confidentiality") != "Public",
            })
        filings.sort(key=lambda f: f.get("period_end") or "", reverse=True)
        return filings

    # ── structured financials → canonical ───────────────────────────────────────
    def get_filing_financials_canonical(self, siren: str, report_id: str) -> dict | None:
        siren = siren.replace("fra-", "")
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
            "company_id":   f"fra-{siren}",
            "company_name": name,
            "source":       "france",
            "report_id":    report_id,
            "period_end":   bs.get("dateCloture", ""),
            "filed_date":   bs.get("dateDepot", ""),
            "form":         f"bilan-{bs.get('typeBilan', '')}",
        }
        return {**envelope, **result.model_dump()}
