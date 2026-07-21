"""Derived Metrics — pure Python calculations, no LLM.

Same principle as the existing system's builder.py: a filed/extracted value always
wins over a calculated one. These are only filled in when the source didn't report
them directly.
"""

from __future__ import annotations

from pydantic import BaseModel

from .schema import FlatFinancialStatements


class DerivedMetrics(BaseModel):
    gross_margin: float | None = None
    operating_margin: float | None = None
    net_margin: float | None = None
    ebitda: float | None = None
    free_cash_flow: float | None = None
    total_debt: float | None = None


def derive(statements: FlatFinancialStatements) -> DerivedMetrics:
    s = statements

    return DerivedMetrics(
        gross_margin=_ratio(s.gross_profit, s.revenue),
        operating_margin=_ratio(s.operating_profit, s.revenue),
        net_margin=_ratio(s.net_income, s.revenue),
        ebitda=_ebitda(s),
        free_cash_flow=s.free_cash_flow if s.free_cash_flow is not None else _diff(
            s.operating_cash_flow, s.capital_expenditure,
        ),
        total_debt=_sum(s.short_term_debt, s.current_portion_long_term_debt, s.long_term_debt),
    )


def _ebitda(s: FlatFinancialStatements) -> float | None:
    """Reported EBITDA if present; else EBIT + D&A. Returns None when there is no D&A
    to add — EBITDA without depreciation/amortisation would just be EBIT, which is
    misleading, so we don't fabricate it."""
    if s.ebitda is not None:
        return s.ebitda
    if s.operating_profit is None or (s.depreciation is None and s.amortization is None):
        return None
    return s.operating_profit + (s.depreciation or 0) + (s.amortization or 0)


def _ratio(numerator: float | None, denominator: float | None) -> float | None:
    if numerator is None or not denominator:
        return None
    return numerator / denominator


def _sum(*values: float | None) -> float | None:
    present = [v for v in values if v is not None]
    if not present:
        return None
    return sum(present)


def _diff(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return a - b
