from __future__ import annotations

import json
from typing import Any

import requests


class OllamaError(RuntimeError):
    """Error raised when the Ollama API call fails."""


def generate(model: str, system: str, user: str, temperature: float) -> str:
    """Generate text from a local Ollama model.

    Uses the non-streaming generate endpoint for simplicity.

    Args:
        model: The Ollama model name (e.g., "gemma:2b-instruct").
        system: System prompt text.
        user: User prompt text.
        temperature: Sampling temperature.

    Returns:
        The model's text response content (stripped).

    Raises:
        OllamaError: If unable to reach Ollama or response is invalid.
    """
    url = "http://localhost:11434/api/generate"
    payload: dict[str, Any] = {
        "model": model,
        "prompt": user,
        "system": system,
        "options": {
            "temperature": temperature,
        },
        "stream": False,
    }

    try:
        resp = requests.post(url, json=payload, timeout=60)
    except requests.ConnectionError as exc:
        raise OllamaError(
            "Could not connect to Ollama at http://localhost:11434. "
            "Ensure Ollama is installed and running (e.g., `ollama serve`)."
        ) from exc
    except requests.Timeout as exc:
        raise OllamaError("Ollama request timed out.") from exc

    if resp.status_code != 200:
        snippet = resp.text[:500]
        raise OllamaError(
            f"Ollama returned HTTP {resp.status_code}: {snippet}"
        )

    try:
        data = resp.json()
    except json.JSONDecodeError as exc:
        raise OllamaError("Invalid JSON from Ollama.") from exc

    text = data.get("response")
    if not isinstance(text, str):
        raise OllamaError("Ollama response missing 'response' text.")

    return text.strip() 