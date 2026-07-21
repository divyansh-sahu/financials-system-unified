"""
LLM provider config — single source of truth for this service.

To switch provider: change LLM_PROVIDER in .env. Nothing else needs to change.

Supported providers
───────────────────
  anthropic  →  Claude       (default: claude-haiku-4-5-20251001)
  xai        →  Grok         (default: grok-3-mini)
  openai     →  GPT          (default: gpt-4o-mini)
  google     →  Gemini via Agent Platform (default: gemini-2.5-flash)
               Uses GOOGLE_APPLICATION_CREDENTIALS + GOOGLE_CLOUD_PROJECT
"""

import os
from langchain_core.language_models import BaseChatModel

# ── Env vars ──────────────────────────────────────────────────────────────────

PROVIDER: str = os.environ.get("LLM_PROVIDER", "anthropic").lower()

_DEFAULT_MODELS: dict[str, str] = {
    "anthropic": "claude-haiku-4-5-20251001",
    "xai":       "grok-3-mini",
    "openai":    "gpt-4o-mini",
    "google":    "gemini-2.5-flash",
}

_API_KEY_ENV: dict[str, str] = {
    "anthropic": "ANTHROPIC_API_KEY",
    "xai":       "XAI_API_KEY",
    "openai":    "OPENAI_API_KEY",
    "google":    "",  # Agent Platform uses service account, not API key
}

MODEL:   str = os.environ.get("LLM_MODEL", "") or _DEFAULT_MODELS.get(PROVIDER, "")
API_KEY: str = os.environ.get(_API_KEY_ENV.get(PROVIDER, ""), "")


# ── Factory ───────────────────────────────────────────────────────────────────

def build_llm(temperature: int = 0, max_tokens: int = 8192) -> BaseChatModel:
    """Return a ready-to-use LangChain chat model for the active provider."""

    if PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(
            model=MODEL, api_key=API_KEY,
            temperature=temperature, max_tokens=max_tokens,
        )

    if PROVIDER == "xai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=MODEL, api_key=API_KEY,
            base_url="https://api.x.ai/v1",
            temperature=temperature, max_tokens=max_tokens,
        )

    if PROVIDER == "openai":
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model=MODEL, api_key=API_KEY,
            temperature=temperature, max_tokens=max_tokens,
        )

    if PROVIDER == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=MODEL,
            project=os.environ.get("GOOGLE_CLOUD_PROJECT", ""),
            location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
            temperature=temperature,
            max_output_tokens=max_tokens,
        )

    raise ValueError(
        f"Unknown LLM_PROVIDER={PROVIDER!r}. "
        "Set it to: anthropic | xai | openai | google"
    )
