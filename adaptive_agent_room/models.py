from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(slots=True)
class AppConfig:
    database_url: str
    postgres_db: str
    postgres_user: str
    postgres_password: str
    postgres_host: str
    postgres_port: int
    llm_provider: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    llm_timeout_seconds: int
    max_agents: int
    max_rounds: int
    reactive_max_speakers: int
    max_events_context: int
    max_memory_writes: int
    max_queries: int
    max_results_per_query: int
    max_pages_to_fetch: int
    valkey_url: str


@dataclass(slots=True)
class RoomPlan:
    agent_count: int
    proposal_rounds: int
    reactive_rounds: int
    reactive_speakers: int


@dataclass(slots=True)
class TaskRecord:
    id: int
    user_input: str
    domain: str
    phase: str
    complexity: str
    created_at: datetime


@dataclass(slots=True)
class InteractionModeDecision:
    mode: str  # direct | clarify | think | research
    reason: str
    needs_web: bool
    suggested_agent_count: int
    confidence: float
    clarifying_question: str = ""


ALLOWED_INTERACTION_MODES = frozenset({"direct", "clarify", "think", "research"})


@dataclass(slots=True)
class ContextAnalysis:
    domain: str
    phase: str
    complexity: str
    risks: list[str]
    reasoning: str


@dataclass(slots=True)
class AgentSpec:
    agent_name: str
    agent_role: str
    responsibility: str
    interrupt_rule: str
    exit_condition: str


@dataclass(slots=True)
class AgentEvent:
    task_id: int
    round_number: int
    agent_name: str
    agent_role: str
    event_type: str
    content: str
    created_at: datetime | None = None


@dataclass(slots=True)
class MemoryEntry:
    memory_type: str
    context: str
    lesson: str
    trigger: str
    confidence: float


@dataclass(slots=True)
class AmbiguityAssessment:
    ambiguity_detected: bool
    possible_meanings: list[str]
    likely_meaning: str
    confidence: float
    should_ask_user: bool
    search_hint: str


@dataclass(slots=True)
class ResearchQuery:
    task_id: int
    query_text: str


@dataclass(slots=True)
class SearchResultItem:
    task_id: int
    query_text: str
    title: str
    url: str
    snippet: str
    rank: int


@dataclass(slots=True)
class FetchedPage:
    task_id: int
    source_url: str
    title: str
    content: str
    status: str


@dataclass(slots=True)
class EvidenceItem:
    task_id: int
    source_url: str
    claim: str
    relevance_score: float


@dataclass(slots=True)
class SearchDebugEvent:
    level: str
    stage: str
    message: str
    details: str = ""


def safe_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return []
