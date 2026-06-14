"""Rich console display helpers for the CLI."""

from rich.console import Console
from rich.table import Table
from rich import box
from models.financials import CompanyFinancials

console = Console()


def fmt(val: float | None, scale: str = "B") -> str:
    if val is None:
        return "—"
    divisor = {"B": 1e9, "M": 1e6}.get(scale, 1)
    prefix  = "$" if scale in ("B", "M") else ""
    return f"{prefix}{val / divisor:,.2f}{scale}"


def print_financials(company: CompanyFinancials) -> None:
    console.print(
        f"\n[bold cyan]{company.name}[/] ([yellow]{company.ticker}[/])"
        f"  ·  CIK [dim]{company.cik}[/]\n"
    )

    if company.income_statements:
        t = Table(title="Income Statement", box=box.SIMPLE_HEAVY)
        for col, just in [
            ("Year", "left"), ("Revenue", "right"), ("Gross Profit", "right"),
            ("Op. Income", "right"), ("Net Income", "right"),
            ("EPS (dil.)", "right"), ("EBITDA", "right"),
        ]:
            t.add_column(col, justify=just)
        for s in sorted(company.income_statements, key=lambda x: x.period_end)[-10:]:
            t.add_row(
                str(s.fiscal_year),
                fmt(s.revenue),
                fmt(s.gross_profit),
                fmt(s.operating_income),
                fmt(s.net_income),
                f"${s.eps_diluted:.2f}" if s.eps_diluted else "—",
                fmt(s.ebitda),
            )
        console.print(t)

    if company.balance_sheets:
        t = Table(title="Balance Sheet", box=box.SIMPLE_HEAVY)
        for col, just in [
            ("Year", "left"), ("Total Assets", "right"), ("Total Liabilities", "right"),
            ("Equity", "right"), ("Cash", "right"), ("LT Debt", "right"),
        ]:
            t.add_column(col, justify=just)
        for s in sorted(company.balance_sheets, key=lambda x: x.period_end)[-10:]:
            t.add_row(
                str(s.fiscal_year),
                fmt(s.total_assets),
                fmt(s.total_liabilities),
                fmt(s.total_equity),
                fmt(s.cash_and_equivalents),
                fmt(s.long_term_debt),
            )
        console.print(t)

    if company.cash_flows:
        t = Table(title="Cash Flow", box=box.SIMPLE_HEAVY)
        for col, just in [
            ("Year", "left"), ("Operating", "right"), ("Investing", "right"),
            ("Financing", "right"), ("CapEx", "right"), ("Free CF", "right"),
        ]:
            t.add_column(col, justify=just)
        for s in sorted(company.cash_flows, key=lambda x: x.period_end)[-10:]:
            t.add_row(
                str(s.fiscal_year),
                fmt(s.operating_cash_flow),
                fmt(s.investing_cash_flow),
                fmt(s.financing_cash_flow),
                fmt(s.capex),
                fmt(s.free_cash_flow),
            )
        console.print(t)
