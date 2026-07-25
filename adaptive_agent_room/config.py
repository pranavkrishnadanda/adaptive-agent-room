from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv
import os

from adaptive_agent_room.llm.client import PROVIDER_PRESETS
from adaptive_agent_room.models import AppConfig


def load_config() -> AppConfig:
    package_env = Path(__file__).with_name(".env")
    project_env = Path(__file__).resolve().parents[1] / ".env"
    # Project-root .env is canonical; package .env can fill missing keys only.
    if project_env.exists():
        load_dotenv(project_env, override=True)
    if package_env.exists():
        load_dotenv(package_env, override=False)
    if not project_env.exists() and not package_env.exists():
        load_dotenv()

    default_user = os.getenv("USER", "postgres")
    provider = os.getenv("LLM_PROVIDER", "omniroute").strip().lower()
    preset = PROVIDER_PRESETS.get(provider, {})

    # Prefer unified LLM_* vars; fall back to OMNIROUTE_* and provider presets.
    base_url = (
        os.getenv("LLM_BASE_URL")
        or os.getenv("OMNIROUTE_BASE_URL")
        or preset.get("base_url", "http://localhost:20128")
    )
    api_key = os.getenv("LLM_API_KEY") or os.getenv("OMNIROUTE_API_KEY") or ""
    model = (
        os.getenv("LLM_MODEL")
        or os.getenv("OMNIROUTE_MODEL")
        or preset.get("model", "auto/best-fast")
    )

    return AppConfig(
        database_url=os.getenv("DATABASE_URL", ""),
        postgres_db=os.getenv("POSTGRES_DB", "dynamic_agent_room"),
        postgres_user=os.getenv("POSTGRES_USER", default_user),
        postgres_password=os.getenv("POSTGRES_PASSWORD", ""),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        llm_provider=provider,
        llm_base_url=base_url,
        llm_api_key=api_key,
        llm_model=model,
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "90")),
        max_agents=int(os.getenv("MAX_AGENTS", "5")),
        max_rounds=int(os.getenv("MAX_ROUNDS", "3")),
        reactive_max_speakers=int(os.getenv("REACTIVE_MAX_SPEAKERS", "2")),
        max_events_context=int(os.getenv("MAX_EVENTS_CONTEXT", "10")),
        max_memory_writes=int(os.getenv("MAX_MEMORY_WRITES", "3")),
        max_queries=int(os.getenv("MAX_QUERIES", "2")),
        max_results_per_query=int(os.getenv("MAX_RESULTS_PER_QUERY", "4")),
        max_pages_to_fetch=int(os.getenv("MAX_PAGES_TO_FETCH", "3")),
        valkey_url=os.getenv("VALKEY_URL", os.getenv("REDIS_URL", "")),
    )
