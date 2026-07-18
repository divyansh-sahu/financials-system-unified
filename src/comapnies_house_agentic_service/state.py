"""Graph state — passed between every node in the pipeline."""

from __future__ import annotations

from typing import TypedDict

from financials_core.schema import FlatFinancialStatements
from financials_core.metrics import DerivedMetrics
from financials_core.validators import ValidationResult


class ExtractionState(TypedDict, total=False):
    # Input
    pdf_bytes: bytes
    company_name: str
    period_end: str

    # [1] scan_document
    ocr_text: str
    is_scanned: bool       # True = no native text layer; must be read by native PDF vision
    extraction_pdf: bytes  # subset PDF (located statement pages) for very large filings

    # [2] extract
    financial_statements: FlatFinancialStatements

    # [3] validate
    validation_result: ValidationResult

    # [4] review (only runs if validation found issues)
    reviewed: bool

    # [5] derive_metrics
    derived_metrics: DerivedMetrics
