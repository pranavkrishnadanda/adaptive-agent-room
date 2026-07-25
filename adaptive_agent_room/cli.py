from __future__ import annotations

import asyncio

from adaptive_agent_room.config import load_config
from adaptive_agent_room.models import SearchResultItem
from adaptive_agent_room.runtime.task_runner import TaskRunner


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
