"""
Source detection from company ID.

ID format:
  - sec-{id}   → Edgar  (e.g. sec-0000320193)
  - ch-{id}    → Companies House  (e.g. ch-02627406)

Bare IDs (no prefix) fall back to format-based auto-detection as a convenience.
"""


def parse_id(company_id: str) -> tuple[str, str]:
    """
    Returns (source, raw_id).
    Prefix "sec-" = 4 chars slice → edgar
    Prefix "chs-" = 4 chars slice → companies_house
    Always s[4:] — no length guessing.
    Bare IDs fall back to format auto-detection.
    """
    s = company_id.strip()
    low = s.lower()
    if low.startswith("sec-"):
        return "edgar", s[4:]
    if low.startswith("chs-"):
        return "companies_house", s[4:]
    if low.startswith("ch-"):
        return "companies_house", s[3:]
    if low.startswith("fr-"):
        return "france", s[3:]
    return _auto_detect(s), s


def detect_source(company_id: str) -> str:
    source, _ = parse_id(company_id)
    return source


def _auto_detect(clean: str) -> str:
    if not clean:
        return "edgar"
    if not clean[0].isdigit():
        return "companies_house"
    if clean.isdigit():
        return "companies_house" if len(clean) <= 8 else "edgar"
    return "companies_house"
