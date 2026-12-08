"""
Model selection. Every Pydantic AI model string works as-is ("openai:gpt-4o-mini",
"ollama:qwen3:8b", "groq:...", ...). In addition:

    opencode:<model id>   an OpenCode Go model, e.g. opencode:deepseek-v4.1-flash
                          needs OPENCODE_API_KEY (the key from your OpenCode Go subscription);
                          model ids: https://opencode.ai/inference/go/v1/models
"""
from __future__ import annotations

import os
import uuid

OPENCODE_GO_BASE_URL = "https://opencode.ai/inference/go/openai/v1"
USER_AGENT = "hse-kgqa-homework-agent/1.0"


def resolve_model(model: str):
    """Turn a model string into something Agent(...) accepts."""
    if not model.startswith("opencode:"):
        return model
    from openai import AsyncOpenAI
    from pydantic_ai.models.openai import OpenAIChatModel
    from pydantic_ai.providers.openai import OpenAIProvider

    key = os.getenv("OPENCODE_API_KEY")
    if not key:
        raise SystemExit("Set OPENCODE_API_KEY to your OpenCode Go API key.")
    client = AsyncOpenAI(
        base_url=os.getenv("OPENCODE_BASE_URL", OPENCODE_GO_BASE_URL),
        api_key=key,
        # OpenCode asks clients to identify themselves and send a stable session id
        default_headers={"User-Agent": USER_AGENT, "x-opencode-session": str(uuid.uuid4())},
    )
    return OpenAIChatModel(model.split(":", 1)[1], provider=OpenAIProvider(openai_client=client))
