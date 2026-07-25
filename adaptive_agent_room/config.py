from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

from adaptive_agent_room.models import AppConfig


def load_config() -> AppConfig:
    env_path = Path(__file__).with_name(".env")
    load_dotenv(env_path if env_path.exists() else None)
    default_user = os.getenv("USER", "postgres")

    return AppConfig(
        database_url=os.getenv("DATABASE_URL", ""),
        postgres_db=os.getenv("POSTGRES_DB", "dynamic_agent_room"),
        postgres_user=os.getenv("POSTGRES_USER", default_user),
        postgres_password=os.getenv("POSTGRES_PASSWORD", ""),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        llm_provider=os.getenv("LLM_PROVIDER", "omniroute"),
        llm_base_url=os.getenv("OMNIROUTE_BASE_URL", "http://localhost:20128"),
        llm_api_key=os.getenv("OMNIROUTE_API_KEY", ""),
        llm_model=os.getenv("OMNIROUTE_MODEL", "auto/chat"),
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "90")),
        searxng_base_url=os.getenv("SEARXNG_BASE_URL", "http://localhost:8080"),
        max_agents=int(os.getenv("MAX_AGENTS", "5")),
        max_rounds=int(os.getenv("MAX_ROUNDS", "3")),
        max_events_context=int(os.getenv("MAX_EVENTS_CONTEXT", "10")),
        max_memory_writes=int(os.getenv("MAX_MEMORY_WRITES", "3")),
        max_queries=int(os.getenv("MAX_QUERIES", "5")),
        max_results_per_query=int(os.getenv("MAX_RESULTS_PER_QUERY", "5")),
        max_pages_to_fetch=int(os.getenv("MAX_PAGES_TO_FETCH", "5")),
    )
