"""
HTTP clients for Edgar and Companies House backends.
Change the URLs in .env to point to different environments.
"""

import os
import httpx
from dotenv import load_dotenv

load_dotenv()

EDGAR_BASE   = os.environ.get("EDGAR_API_URL",  "http://localhost:8020")
CH_BASE      = os.environ.get("CH_API_URL",     "http://localhost:8010")
PUBLIC_BASE  = os.environ.get("PUBLIC_BASE_URL", "http://localhost:8000").rstrip("/")

DEFAULT_TIMEOUT = httpx.Timeout(20.0)
# PDF download + LLM extraction can take 60-120s
EXTRACTION_TIMEOUT = httpx.Timeout(180.0)


def edgar_client(timeout: httpx.Timeout = DEFAULT_TIMEOUT) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=EDGAR_BASE, timeout=timeout)


def ch_client(timeout: httpx.Timeout = DEFAULT_TIMEOUT) -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=CH_BASE, timeout=timeout)
