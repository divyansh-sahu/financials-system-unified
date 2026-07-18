"""Companies House agentic financial-statement extractor.

Public API:

    from comapnies_house_agentic_service import extract
    result = extract(pdf_bytes, company_name="IKEA LIMITED", period_end="2024-08-31")
    result.status            # "SUCCESS" | "PARTIAL" | "FAILED"
    result.financials        # nested canonical statements (base currency units)
    result.derived_metrics   # margins, ebitda, fcf, total_debt (reported-wins)
    result.validation        # deterministic consistency checks
    result.model_dump_json(indent=2)

Pipeline: scan → extract (LLM) → validate → [review (LLM)] → normalize scale → derive.
"""

from .main import extract
from financials_core.output import FinancialExtractionResult
from financials_core.canonical import FinancialStatements, structure_financials
from financials_core.schema import FlatFinancialStatements
from financials_core.validators import ValidationResult, ValidationIssue
from financials_core.metrics import DerivedMetrics

__all__ = [
    "extract",
    "FinancialExtractionResult",
    "FinancialStatements",
    "structure_financials",
    "FlatFinancialStatements",
    "ValidationResult",
    "ValidationIssue",
    "DerivedMetrics",
]
