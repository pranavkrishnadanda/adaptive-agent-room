from __future__ import annotations

import json
from typing import Any
from urllib.parse import urljoin

import requests


class LLMClient:
    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.2) -> str:
        raise NotImplementedError

    def generate_json(self, prompt: str, system: str | None = None, temperature: float = 0.1) -> dict[str, Any]:
        raw = self.generate(prompt=prompt, system=system, temperature=temperature)
        cleaned = self._extract_json(raw)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Failed to parse JSON output: {raw}") from exc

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


class OmniRouteClient(LLMClient):
    def __init__(self, base_url: str, model: str, api_key: str = "", timeout: int = 90) -> None:
        self.endpoint = self._normalize_base_url(base_url)
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    def generate(self, prompt: str, system: str | None = None, temperature: float = 0.2) -> str:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "temperature": temperature,
        }

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        response = requests.post(self.endpoint, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return self._extract_content(data)

    @staticmethod
    def _normalize_base_url(base_url: str) -> str:
        stripped = base_url.rstrip("/")
        if stripped.endswith("/v1/chat/completions"):
            return stripped
        if stripped.endswith("/v1"):
            return urljoin(f"{stripped}/", "chat/completions")
        return urljoin(f"{stripped}/", "v1/chat/completions")

    @staticmethod
    def _extract_content(payload: dict[str, Any]) -> str:
        choices = payload.get("choices", [])
        if not choices:
            return ""

        message = choices[0].get("message", {})
        content = message.get("content", "")
        if isinstance(content, list):
            text_parts = []
            for item in content:
                if isinstance(item, dict) and item.get("type") == "text":
                    text_parts.append(str(item.get("text", "")))
                else:
                    text_parts.append(str(item))
            return "\n".join(part for part in text_parts if part).strip()
        return str(content).strip()


def build_llm_client(provider: str, base_url: str, model: str, api_key: str = "", timeout: int = 90) -> LLMClient:
    normalized = provider.strip().lower()
    if normalized == "omniroute":
        return OmniRouteClient(base_url=base_url, model=model, api_key=api_key, timeout=timeout)
    raise ValueError(f"Unsupported LLM provider: {provider}")
