"""Shared utility functions for the edgar package."""


def fill_derived(result: dict) -> None:
    """
    Fill in fields calculable from other already-resolved fields.
    Mutates result in-place. Called after the waterfall in both GAAP and IFRS
    extractors — a directly-tagged value always wins over a derived one.
    """
    rev  = result.get("revenue")
    cogs = result.get("cost_of_revenue")
    gp   = result.get("gross_profit")
    ebit = result.get("operating_income")

    # gross_profit = revenue - cost_of_revenue
    if gp is None and rev is not None and cogs is not None:
        result["gross_profit"] = rev - cogs
        gp = result["gross_profit"]

    # cost_of_revenue = revenue - gross_profit (reverse)
    if cogs is None and rev is not None and gp is not None:
        result["cost_of_revenue"] = rev - gp

    # operating_expenses = gross_profit - operating_income
    if result.get("operating_expenses") is None and gp is not None and ebit is not None:
        result["operating_expenses"] = gp - ebit

    # total_equity = total_assets - total_liabilities
    # Derived last so it captures mezzanine equity (redeemable NCI, etc.) that sits
    # between liabilities and equity and isn't included in StockholdersEquity.
    ta  = result.get("total_assets")
    tl  = result.get("total_liabilities")
    tle = result.get("total_liabilities_and_equity")
    if ta is not None and tl is not None:
        result["total_equity"] = ta - tl
    elif tle is not None and tl is not None:
        result["total_equity"] = tle - tl

    # total_liabilities = total_assets - total_equity (fallback if liabilities missing)
    te = result.get("total_equity")
    if tl is None and ta is not None and te is not None:
        result["total_liabilities"] = ta - te


def normalise_accn(accession_id: str) -> str:
    """
    Return accession in EDGAR dash format: XXXXXXXXXX-YY-ZZZZZZ.
    Raises ValueError if the input doesn't contain exactly 18 digits.
    """
    raw = accession_id.replace("-", "")
    if len(raw) != 18:
        raise ValueError(
            f"Invalid accession_id '{accession_id}': expected 18 digits "
            f"(format XXXXXXXXXX-YY-ZZZZZZ), got {len(raw)}. "
            f"Use the accession_id returned by /company/{{cik}}/filings."
        )
    return f"{raw[:10]}-{raw[10:12]}-{raw[12:]}"
