"""Companies House agentic financial-statement extractor.

Public API:

    from sources.uk.agentic import extract
    result = extract(pdf_bytes, company_name="IKEA LIMITED", period_end="2024-08-31")
    result.status            # "SUCCESS" | "PARTIAL" | "FAILED"
    result.financials        # nested canonical statements (base currency units)
    result.derived_metrics   # margins, ebitda, fcf, total_debt (reported-wins)
    result.validation        # deterministic consistency checks
    result.model_dump_json(indent=2)

Pipeline: scan → extract (LLM) → validate → [review (LLM)] → normalize scale → derive.
"""

from .main import extract
from core.output import FinancialExtractionResult
from core.canonical import FinancialStatements, structure_financials
from core.schema import FlatFinancialStatements
from core.validators import ValidationResult, ValidationIssue
from core.metrics import DerivedMetrics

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
