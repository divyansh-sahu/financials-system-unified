from fastapi import APIRouter, Query
from api.deps import service
from config import EDGAR
from taxonomy.gaap.map import MAP as GAAP_MAP

router = APIRouter()

_DESCRIPTIONS = EDGAR["field_descriptions"]
_INCOME_F     = EDGAR["income_fields"]
_BALANCE_F    = EDGAR["balance_fields"]
_CASHFLOW_F   = EDGAR["cashflow_fields"]


def _statement_for(field: str) -> str:
    if field in _INCOME_F:   return "income_statement"
    if field in _BALANCE_F:  return "balance_sheet"
    if field in _CASHFLOW_F: return "cash_flow"
    return "other"


@router.get("/taxonomy", tags=["Taxonomy"])
def get_taxonomy(
    year: int = Query(2024, ge=2009, le=2030, description="Fiscal year"),
):
    """
    Supported US-GAAP XBRL field mappings for a given fiscal year.

    For each output field:
    - description: what the field represents
    - statement:   which financial statement it belongs to
    - tags:        XBRL tag names tried in priority order (first match wins)
    """
    resolved = service.gaap_tags_for_year(year)
    fields = {
        field: {
            "description": _DESCRIPTIONS.get(field, ""),
            "statement":   _statement_for(field),
            "tags":        resolved.get(field, GAAP_MAP.get(field, [])),
        }
        for field in sorted(GAAP_MAP)
    }
    return {"year": year, "total_fields": len(fields), "fields": fields}
