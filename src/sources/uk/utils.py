def fill_derived(result: dict) -> None:
    """Fill fields calculable from other already-resolved fields. Mutates in place."""
    rev  = result.get("revenue")
    cogs = result.get("cost_of_revenue")
    gp   = result.get("gross_profit")
    ebit = result.get("operating_income")

    if gp is None and rev is not None and cogs is not None:
        result["gross_profit"] = rev - cogs
        gp = result["gross_profit"]

    if cogs is None and rev is not None and gp is not None:
        result["cost_of_revenue"] = rev - gp

    if result.get("operating_expenses") is None and gp is not None and ebit is not None:
        result["operating_expenses"] = gp - ebit

    if result.get("total_liabilities") is None:
        ta = result.get("total_assets")
        te = result.get("total_equity")
        if ta is not None and te is not None:
            result["total_liabilities"] = ta - te
