"""Map an INPI structured filing (the French tax-form line data) → canonical FlatFinancialStatements.

Codes and column rules come from INPI's official spec (v4, "meaning of the cerfa codes").
Three filing types are handled:
  - C  (full accounts / standard regime) — most companies. Letter codes (CO, FJ, HN, ...).
  - K  (consolidated accounts) — groups. Mostly the same letter codes; net result is P2.
  - S  (simplified accounts) — small companies. Numeric codes (110, 310, ...).

Values are whole euros (15-digit zero-padded strings; '-' prefix for negatives). We read the
"current year" column, which differs by page:
  C/K:  page 1 assets → m3 (net) · page 2 equity+liabilities → m1 · page 3 income → m3 · page 4 → m1
  S:    page 1 (assets+equity+liabilities) → m3 · page 2 income → m1

French accounting presents the P&L by nature (no cost-of-sales / gross-profit split) and does
not split liabilities into current/non-current — those canonical fields stay null by design.
"""

from __future__ import annotations

from core.schema import FlatFinancialStatements

# ── current-year value column, per (type, page) ─────────────────────────────────
_PAGE_COL = {
    "C": {1: "m3", 2: "m1", 3: "m3", 4: "m1"},
    "K": {1: "m3", 2: "m1", 3: "m3", 4: "m1"},
    "S": {1: "m3", 2: "m1"},
}
_DEFAULT_COL = "m3"

# ── code → canonical field, per type ────────────────────────────────────────────
# Type C (standard regime) — verified against the official code tables.
_MAP_C: dict[str, str] = {
    # Balance sheet — assets (page 1, net value = m3)
    "CO": "total_assets", "CJ": "total_current_assets", "BJ": "total_non_current_assets",
    "CF": "cash_and_equivalents", "CD": "short_term_investments",
    "BX": "accounts_receivable", "CH": "prepaid_expenses",
    "AR": "property_plant_equipment", "AH": "goodwill",
    # Balance sheet — equity + liabilities (page 2, current year = m1)
    "DL": "total_shareholders_equity", "DA": "share_capital", "DH": "retained_earnings",
    "DK": "provisions", "DX": "accounts_payable", "DU": "long_term_debt",
    # Income statement (page 3, m3)
    "FJ": "revenue", "GG": "operating_profit", "GA": "depreciation",
    "GP": "financial_income", "GU": "financial_expense", "GR": "interest_expense",
    # Income statement continued (page 4, m1)
    "HK": "income_tax_expense", "HN": "net_income",
}
# Inventory = sum of the stock lines (there is no single stock-total code in type C).
_INVENTORY_C = ("BL", "BN", "BP", "BR", "BT")
# total_liabilities = debts (EC) + provisions (DR).
_LIAB_C = ("EC", "DR")

# Type K (consolidated) — same letter codes as C, but the group net result is P2 on the
# equity side, and there is no page-4 net-income (HN) line.
_MAP_K = {**{k: v for k, v in _MAP_C.items() if k not in ("HN", "HK")},
          "P2": "net_income", "A2": "goodwill"}
_INVENTORY_K = _INVENTORY_C
_LIAB_K = _LIAB_C

# Type S (simplified) — numeric codes.
_MAP_S: dict[str, str] = {
    "110": "total_assets", "096": "total_current_assets", "044": "total_non_current_assets",
    "084": "cash_and_equivalents", "068": "accounts_receivable", "080": "short_term_investments",
    "142": "total_shareholders_equity", "120": "share_capital", "134": "retained_earnings",
    "166": "accounts_payable",
    "270": "operating_profit", "280": "financial_income", "294": "financial_expense",
    "306": "income_tax_expense", "310": "net_income",
}
_INVENTORY_S = ("050", "060")
_LIAB_S = ("176", "154")
_REVENUE_S = ("209", "210", "214", "215", "217", "218")   # sales + production (domestic + export)

_TYPES = {
    "C": (_MAP_C, _INVENTORY_C, _LIAB_C, None),
    "K": (_MAP_K, _INVENTORY_K, _LIAB_K, None),
    "S": (_MAP_S, _INVENTORY_S, _LIAB_S, _REVENUE_S),
}


def _val(s) -> int:
    try:
        return int(s)
    except (TypeError, ValueError):
        return 0


def _flatten(bilan_saisi: dict, bilan_type: str) -> dict[str, int]:
    cols = _PAGE_COL.get(bilan_type, _PAGE_COL["C"])
    out: dict[str, int] = {}
    for page in bilan_saisi.get("bilan", {}).get("detail", {}).get("pages", []):
        col = cols.get(page.get("numero"), _DEFAULT_COL)
        for l in page.get("liasses", []):
            if l.get("code"):
                out[l["code"]] = _val(l.get(col, "0"))
    return out


# English form label for a bilan type, keeping the French code in brackets.
_BILAN_LABEL = {
    "C": "Standard Annual Accounts (bilan C)",
    "K": "Consolidated Annual Accounts (bilan K)",
    "S": "Simplified Annual Accounts (bilan S)",
}


def form_label(btype: str) -> str:
    """Human-readable English label for a filing's bilan type (C/K/S)."""
    bt = (btype or "").upper()
    if bt in _BILAN_LABEL:
        return _BILAN_LABEL[bt]
    return f"Annual Accounts (bilan {bt})" if bt else "Annual Accounts"


def raw_codes(bilan_saisi: dict) -> dict[str, int]:
    """Current-year value of every liasse code, flattened — the compact raw view handed to
    the reconcile plugin when validation fails (spares the LLM the per-page column rules)."""
    btype = bilan_saisi.get("bilan", {}).get("identite", {}).get("codeTypeBilan", "C")
    return _flatten(bilan_saisi, btype)


def map_bilan(bilan_saisi: dict, company_name: str = "") -> FlatFinancialStatements:
    ident = bilan_saisi.get("bilan", {}).get("identite", {})
    btype = ident.get("codeTypeBilan", "C")
    code_map, inv_codes, liab_codes, rev_codes = _TYPES.get(btype, _TYPES["C"])
    codes = _flatten(bilan_saisi, btype)

    data: dict = {}
    for code, field in code_map.items():
        if code in codes:
            data[field] = float(codes[code])

    inv = sum(codes[c] for c in inv_codes if c in codes)
    if inv:
        data["inventory"] = float(inv)
    liab = sum(codes[c] for c in liab_codes if c in codes)
    if liab:
        data["total_liabilities"] = float(liab)
    if rev_codes:                                   # type S has no single revenue-total line
        rev = sum(codes[c] for c in rev_codes if c in codes)
        if rev:
            data["revenue"] = float(rev)

    # Consolidated (K) net result is P2, but some groups don't populate it — fall back to
    # GW (the current pre-tax result). Type K from a big group is approximate at best.
    if btype == "K" and "net_income" not in data and "GW" in codes:
        data["net_income"] = float(codes["GW"])

    # pretax_income = net income + tax (+ employee profit-share HJ), when available.
    if "net_income" in data and "income_tax_expense" in data:
        data["pretax_income"] = data["net_income"] + data["income_tax_expense"] + float(codes.get("HJ", 0))

    data["reporting_entity"] = ident.get("denomination") or company_name
    data["period_end"] = ident.get("dateClotureExercice")
    data["currency"] = ident.get("codeDevise") or "EUR"
    data["country"] = "France"
    data["accounting_standard"] = "French GAAP (PCG)"
    data["reported_scale"] = "units"
    return FlatFinancialStatements(**data)
