"""Click CLI commands."""

import sys
import json
import click

from edgar import EdgarService
from storage.local import save
from cli.display import console, print_financials

_service: EdgarService | None = None


def get_service() -> EdgarService:
    global _service
    if _service is None:
        _service = EdgarService()
    return _service


@click.group()
def cli():
    """Financial scraper — pulls structured financials from SEC EDGAR."""


@cli.command()
@click.argument("ticker")
@click.option("--no-save", is_flag=True, help="Print only, skip file output.")
def fetch(ticker: str, no_save: bool):
    """Fetch financials for TICKER (e.g. AAPL, MSFT, TSLA)."""
    with console.status(f"[green]Fetching {ticker.upper()} from EDGAR…"):
        try:
            company = get_service().get_financials(ticker)
        except ValueError as e:
            console.print(f"[red]Error:[/] {e}")
            sys.exit(1)

    print_financials(company)

    if not no_save:
        paths = save(company)
        console.print("\n[green]Saved:[/]")
        for p in paths["json"] + paths["csv"]:
            console.print(f"  {p}")


@cli.command("fetch-many")
@click.argument("tickers", nargs=-1, required=True)
@click.option("--no-save", is_flag=True)
def fetch_many(tickers: tuple[str, ...], no_save: bool):
    """Fetch financials for multiple TICKERS at once."""
    svc = get_service()
    for ticker in tickers:
        with console.status(f"[green]Fetching {ticker.upper()}…"):
            try:
                company = svc.get_financials(ticker)
            except Exception as e:
                console.print(f"[red]{ticker}: {e}[/]")
                continue
        print_financials(company)
        if not no_save:
            paths = save(company)
            console.print(f"[green]Saved {ticker.upper()}:[/] {paths['json'][0]}\n")


@cli.command()
@click.argument("name")
@click.option("--limit", default=10, show_default=True, help="Max results to return.")
def search(name: str, limit: int):
    """Search for companies matching NAME."""
    with console.status(f"[green]Searching '{name}'…"):
        results = get_service().search(name, limit=limit)

    if not results:
        console.print("[yellow]No results.[/]")
        return

    console.print(json.dumps(results, indent=2))
