from __future__ import annotations

import os
import asyncio
from pathlib import Path

from dotenv import load_dotenv

from models import AppConfig, SearchResultItem
from task_runner import TaskRunner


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
        searxng_base_url=os.getenv("SEARXNG_BASE_URL", "http://localhost:8080"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", os.getenv("OLLAMA_URL", "http://localhost:11434")),
        ollama_model=os.getenv("OLLAMA_MODEL", "gemma2:2b"),
        max_agents=int(os.getenv("MAX_AGENTS", "5")),
        max_rounds=int(os.getenv("MAX_ROUNDS", "3")),
        max_events_context=int(os.getenv("MAX_EVENTS_CONTEXT", "10")),
        max_memory_writes=int(os.getenv("MAX_MEMORY_WRITES", "3")),
        max_queries=int(os.getenv("MAX_QUERIES", "5")),
        max_results_per_query=int(os.getenv("MAX_RESULTS_PER_QUERY", "5")),
        max_pages_to_fetch=int(os.getenv("MAX_PAGES_TO_FETCH", "5")),
    )


def print_header(title: str) -> None:
    print(f"\n{'=' * 12} {title} {'=' * 12}")


def summarize_events(events: list[dict]) -> str:
    lines = []
    for event in events:
        lines.append(
            f"Round {event['round_number']} | {event['agent_name']} ({event['agent_role']}) | "
            f"{event['event_type']}: {event['content']}"
        )
    return "\n".join(lines)


def summarize_sources(results: list[SearchResultItem]) -> str:
    if not results:
        return "No sources found."
    lines = []
    seen_urls: set[str] = set()
    for item in results:
        if item.url in seen_urls:
            continue
        seen_urls.add(item.url)
        lines.append(f"- {item.title} | {item.url}")
        if len(lines) >= 5:
            break
    return "\n".join(lines)


def summarize_evidence(evidence_items: list[dict]) -> str:
    if not evidence_items:
        return "No evidence items extracted."
    return "\n".join(
        f"- {item['claim']} | source: {item['source_url']} | relevance: {item['relevance_score']}"
        for item in evidence_items[:8]
    )


def summarize_errors(errors: list[dict]) -> str:
    if not errors:
        return "No research errors reported."
    lines = []
    for item in errors:
        details = f" | {item['details']}" if item.get("details") else ""
        lines.append(f"- [{item['level']}] {item['stage']}: {item['message']}{details}")
    return "\n".join(lines)


def main() -> None:
    config = load_config()
    runner = TaskRunner(config)

    user_input = input("Enter your task or question: ").strip()
    if not user_input:
        raise SystemExit("Input is required.")

    task_id = asyncio.run(runner.create_task(user_input))
    state = asyncio.run(runner.run_task(task_id, user_input))
    ambiguity = state["ambiguity"]
    queries = state["queries"]
    search_results = state["search_results"]
    evidence_items = state["evidence_items"]
    context = state["context"]
    agents = state["agents"]
    events = state["events"]
    memories = state["memories"]
    final_answer = state["final_answer"]
    errors = state["errors"]

    print_header("Ambiguity Detection")
    print(f"Ambiguity detected: {ambiguity.ambiguity_detected}")
    print(f"Possible meanings: {', '.join(ambiguity.possible_meanings) if ambiguity.possible_meanings else 'none'}")
    print(f"Likely meaning: {ambiguity.likely_meaning}")
    print(f"Confidence: {ambiguity.confidence}")
    print(f"Should ask user: {ambiguity.should_ask_user}")
    print(f"Search hint: {ambiguity.search_hint or 'none'}")

    print_header("Search Queries")
    for query in queries:
        print(f"- {query}")

    print_header("Top Sources")
    print(summarize_sources(search_results))

    print_header("Evidence Items")
    print(summarize_evidence(evidence_items))

    print_header("Research Errors")
    print(summarize_errors(errors))

    print_header("Detected Context")
    print(f"Phase: {context.phase}")
    print(f"Domain: {context.domain}")
    print(f"Complexity: {context.complexity}")
    print(f"Risks: {', '.join(context.risks) if context.risks else 'none'}")

    print_header("Created Agents")
    for agent in agents:
        print(f"- {agent.agent_name} | {agent.agent_role} | {agent.responsibility}")

    print_header("Discussion Summary")
    print(summarize_events(events))

    print_header("Saved Memories")
    if memories:
        for memory in memories:
            print(f"- {memory.memory_type} | {memory.lesson} | trigger: {memory.trigger} | confidence: {memory.confidence}")
    else:
        print("No reusable memories saved.")

    print_header("Final Answer")
    print(final_answer)


if __name__ == "__main__":
    main()
