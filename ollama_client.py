from __future__ import annotations

import json
from urllib.parse import urljoin
from typing import Any

import requests


class OllamaClient:
    def __init__(self, base_url: str, model: str, timeout: int = 90) -> None:
        self.base_url = self._normalize_base_url(base_url)
        self.model = model
        self.timeout = timeout

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.2) -> str:
        payload: dict[str, Any] = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": temperature,
            },
        }
        if system:
            payload["system"] = system

        response = requests.post(self.base_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return str(data.get("response", "")).strip()

    def generate_json(self, prompt: str, system: str | None = None, temperature: float = 0.1) -> dict[str, Any]:
        raw = self.generate(prompt=prompt, system=system, temperature=temperature)
        # Local models sometimes wrap JSON in extra text, so normalize before parsing.
        cleaned = self._extract_json(raw)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Failed to parse Ollama JSON output: {raw}") from exc

    @staticmethod
    def _extract_json(raw: str) -> str:
        raw = raw.strip()
        if raw.startswith("{") and raw.endswith("}"):
            return raw

        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return raw[start : end + 1]
        return raw

    @staticmethod
    def _normalize_base_url(base_url: str) -> str:
        stripped = base_url.rstrip("/")
        if stripped.endswith("/api/generate") or stripped.endswith("api/generate"):
            return stripped
        return urljoin(f"{stripped}/", "api/generate")
