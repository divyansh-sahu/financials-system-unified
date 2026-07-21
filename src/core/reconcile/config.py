"""LLM provider config — self-contained so this plugin is portable.

Mirrors the sources.uk.agentic config pattern (same env vars) but kept independent so the
reconcile package depends on nothing under sources/. Switch provider via LLM_PROVIDER.
"""

import os

from langchain_core.language_models import BaseChatModel

PROVIDER: str = os.environ.get("LLM_PROVIDER", "anthropic").lower()

_DEFAULT_MODELS = {
    "anthropic": "claude-haiku-4-5-20251001",
    "xai":       "grok-3-mini",
    "openai":    "gpt-4o-mini",
    "google":    "gemini-2.5-flash",
}
_API_KEY_ENV = {
    "anthropic": "ANTHROPIC_API_KEY",
    "xai":       "XAI_API_KEY",
    "openai":    "OPENAI_API_KEY",
    "google":    "",  # Agent Platform uses a service account, not an API key
}

MODEL:   str = os.environ.get("LLM_MODEL", "") or _DEFAULT_MODELS.get(PROVIDER, "")
API_KEY: str = os.environ.get(_API_KEY_ENV.get(PROVIDER, ""), "")


def build_llm(temperature: int = 0, max_tokens: int = 8192) -> BaseChatModel:
    """Ready-to-use LangChain chat model for the active provider (temperature 0 for determinism)."""
    if PROVIDER == "anthropic":
        from langchain_anthropic import ChatAnthropic
        return ChatAnthropic(model=MODEL, api_key=API_KEY, temperature=temperature, max_tokens=max_tokens)

    if PROVIDER in ("xai", "openai"):
        from langchain_openai import ChatOpenAI
        base_url = "https://api.x.ai/v1" if PROVIDER == "xai" else None
        return ChatOpenAI(model=MODEL, api_key=API_KEY, base_url=base_url,
                          temperature=temperature, max_tokens=max_tokens)

    if PROVIDER == "google":
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=MODEL,
            project=os.environ.get("GOOGLE_CLOUD_PROJECT", ""),
            location=os.environ.get("GOOGLE_CLOUD_LOCATION", "us-central1"),
            temperature=temperature, max_output_tokens=max_tokens,
        )

    raise ValueError(f"Unknown LLM_PROVIDER={PROVIDER!r}. Use: anthropic | xai | openai | google")
