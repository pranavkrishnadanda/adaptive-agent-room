from __future__ import annotations

import json
import time
from typing import Any
from urllib.parse import urljoin

import requests

from adaptive_agent_room.logging_utils import clip, get_logger


logger = get_logger("llm")


# OpenAI-compatible chat endpoints. Free/fast options listed first.
PROVIDER_PRESETS: dict[str, dict[str, str]] = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
    },
    "cerebras": {
        "base_url": "https://api.cerebras.ai/v1",
        "model": "llama-3.3-70b",
    },
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
        "model": "gemini-2.5-flash",
    },
    "nvidia": {
        "base_url": "https://integrate.api.nvidia.com/v1",
        "model": "meta/llama-3.3-70b-instruct",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "model": "meta-llama/llama-3.3-70b-instruct:free",
    },
    "huggingface": {
        "base_url": "https://router.huggingface.co/v1",
        "model": "meta-llama/Llama-3.3-70B-Instruct",
    },
    "omniroute": {
        "base_url": "http://localhost:20128",
        "model": "auto/best-fast",
    },
}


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


class OpenAICompatibleClient(LLMClient):
    """Works with Groq, Cerebras, Gemini, NVIDIA, OpenRouter, Hugging Face, OmniRoute, etc."""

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

        logger.debug(
            "LLM request model=%s temp=%.2f prompt_chars=%d system_chars=%d prompt=%r",
            self.model,
            temperature,
            len(prompt or ""),
            len(system or ""),
            clip(prompt, 180),
        )
        started = time.perf_counter()
        try:
            response = requests.post(
                self.endpoint, headers=headers, json=payload, timeout=self.timeout
            )
            response.raise_for_status()
            data = response.json()
            content = self._extract_content(data)
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "LLM ok model=%s %.0fms chars=%d reply=%r",
                self.model,
                elapsed_ms,
                len(content),
                clip(content, 160),
            )
            return content
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.error(
                "LLM failed model=%s %.0fms error=%s",
                self.model,
                elapsed_ms,
                exc,
            )
            raise

    @staticmethod
    def _normalize_base_url(base_url: str) -> str:
        stripped = base_url.rstrip("/")
        if stripped.endswith("/v1/chat/completions"):
            return stripped
        if stripped.endswith("/chat/completions"):
            return stripped
        if stripped.endswith("/v1"):
            return urljoin(f"{stripped}/", "chat/completions")
        if stripped.endswith("/openai"):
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


# Backward-compatible alias
OmniRouteClient = OpenAICompatibleClient


def build_llm_client(provider: str, base_url: str, model: str, api_key: str = "", timeout: int = 90) -> LLMClient:
    normalized = provider.strip().lower()
    if normalized not in PROVIDER_PRESETS and normalized not in {"openai", "compatible"}:
        supported = ", ".join(sorted({*PROVIDER_PRESETS, "openai", "compatible"}))
        raise ValueError(f"Unsupported LLM provider: {provider}. Supported: {supported}")
    if not base_url:
        raise ValueError("LLM base URL is required.")
    if not model:
        raise ValueError("LLM model is required.")
    logger.info(
        "LLM client ready provider=%s model=%s endpoint=%s key=%s",
        normalized,
        model,
        OpenAICompatibleClient._normalize_base_url(base_url),
        "set" if api_key else "missing",
    )
    return OpenAICompatibleClient(base_url=base_url, model=model, api_key=api_key, timeout=timeout)
