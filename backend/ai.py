from __future__ import annotations

import os
from typing import Any

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - optional dependency guard
    OpenAI = None


def public_model_config(config: dict[str, Any]) -> dict[str, Any]:
    return {
        "base_url": config.get("base_url", ""),
        "text_model": config.get("text_model", os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))),
        "vision_model": config.get("vision_model", os.getenv("N2R_VISION_MODEL", os.getenv("N2R_TEXT_MODEL", os.getenv("OPENAI_MODEL", "gpt-4.1-mini")))),
        "api_key_configured": bool(config.get("api_key") or os.getenv("OPENAI_API_KEY")),
    }


def openai_client(project: dict[str, Any] | None = None) -> Any:
    config = (project or {}).get("model_config") or {}
    api_key = config.get("api_key") or os.getenv("OPENAI_API_KEY")
    if OpenAI is None or not api_key:
        return None
    kwargs = {}
    base_url = config.get("base_url") or os.getenv("OPENAI_BASE_URL")
    if base_url:
        kwargs["base_url"] = base_url
    return OpenAI(api_key=api_key, **kwargs)


def llm_available(project: dict[str, Any] | None = None) -> bool:
    config = (project or {}).get("model_config") or {}
    return OpenAI is not None and bool(config.get("api_key") or os.getenv("OPENAI_API_KEY"))
