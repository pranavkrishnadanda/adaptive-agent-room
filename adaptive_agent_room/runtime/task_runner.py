from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable

from adaptive_agent_room.agents.agent_factory import AgentFactory
from adaptive_agent_room.agents.agent_room import AgentRoom
from adaptive_agent_room.agents.context_analyzer import ContextAnalyzer
from adaptive_agent_room.agents.interaction_mode import InteractionModeDetector
from adaptive_agent_room.agents.memory_observer import MemoryObserver
from adaptive_agent_room.agents.synthesizer import Synthesizer
from adaptive_agent_room.db import Database
from adaptive_agent_room.llm.client import build_llm_client
from adaptive_agent_room.models import AmbiguityAssessment, AppConfig, ContextAnalysis, SearchDebugEvent
from adaptive_agent_room.research.ambiguity_detector import AmbiguityDetector
from adaptive_agent_room.research.evidence_extractor import EvidenceExtractor
from adaptive_agent_room.research.page_fetcher import PageFetcher
from adaptive_agent_room.research.search_query_planner import SearchQueryPlanner
from adaptive_agent_room.research.web_search import WebSearch


Emitter = Callable[[dict], Awaitable[None]]


class TaskRunner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.db = Database(config)
        self.db.init_schema()

        llm = build_llm_client(
            provider=config.llm_provider,
            base_url=config.llm_base_url,
            model=config.llm_model,
            api_key=config.llm_api_key,
            timeout=config.llm_timeout_seconds,
        )
        self.interaction_mode_detector = InteractionModeDetector(llm, config.max_agents)
        self.ambiguity_detector = AmbiguityDetector(llm)
        self.query_planner = SearchQueryPlanner(llm, config.max_queries)
        self.web_search = WebSearch(config.searxng_base_url, config.max_results_per_query)
        self.page_fetcher = PageFetcher(config.max_pages_to_fetch)
        self.evidence_extractor = EvidenceExtractor(llm)
        self.context_analyzer = ContextAnalyzer(llm)
        self.agent_factory = AgentFactory(llm, config.max_agents)
        self.agent_room = AgentRoom(self.db, llm, config.max_rounds, config.max_events_context)
        self.memory_observer = MemoryObserver(llm, config.max_memory_writes)
        self.synthesizer = Synthesizer(llm)

    async def create_task(self, user_input: str) -> int:
        task = await asyncio.to_thread(self.db.create_task_stub, user_input)
        return task.id

    async def run_task(self, task_id: int, user_input: str, emit: Emitter | None = None) -> dict:
        state: dict = {
            "task_id": task_id,
            "user_input": user_input,
            "interaction_mode": None,
            "ambiguity": None,
            "queries": [],
            "search_results": [],
            "evidence_items": [],
            "prior_memories": [],
            "context": None,
            "agents": [],
            "events": [],
            "memories": [],
            "final_answer": "",
            "errors": [],
        }

        async def publish(message_type: str, payload: dict) -> None:
            message = {
                "type": message_type,
                "task_id": str(task_id),
                "payload": payload,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            if emit:
                await emit(message)

        async def publish_error(debug_event: SearchDebugEvent) -> None:
            payload = {
                "stage": debug_event.stage,
                "level": debug_event.level,
                "message": debug_event.message,
                "details": debug_event.details,
            }
            state["errors"].append(payload)
            await publish("error", payload)

        try:
            mode_decision = await asyncio.to_thread(self.interaction_mode_detector.classify, user_input)
            state["interaction_mode"] = mode_decision
            await publish(
                "interaction_mode",
                {
                    "mode": mode_decision.mode,
                    "reason": mode_decision.reason,
                    "needs_web": mode_decision.needs_web,
                    "suggested_agent_count": mode_decision.suggested_agent_count,
                    "confidence": mode_decision.confidence,
                    "clarifying_question": mode_decision.clarifying_question,
                },
            )

            if mode_decision.mode == "direct":
                final_answer = await asyncio.to_thread(
                    self.synthesizer.direct_answer,
                    user_input,
                    mode_decision.reason,
                )
                state["final_answer"] = final_answer
                await publish("final_answer", {"answer": final_answer})
                return state

            if mode_decision.mode == "clarify":
                question = mode_decision.clarifying_question or "Could you clarify what you want help with?"
                await publish("clarification", {"question": question, "reason": mode_decision.reason})
                state["final_answer"] = question
                await publish("final_answer", {"answer": question})
                return state

            prior_memories = await asyncio.to_thread(self.db.get_memory_entries, 8)
            state["prior_memories"] = prior_memories

            ambiguity: AmbiguityAssessment | None = None
            evidence_rows: list[dict] = []

            if mode_decision.mode == "research":
                ambiguity = await asyncio.to_thread(self.ambiguity_detector.analyze, user_input)
                state["ambiguity"] = ambiguity
                await publish(
                    "ambiguity_detection",
                    {
                        "ambiguity_detected": ambiguity.ambiguity_detected,
                        "possible_meanings": ambiguity.possible_meanings,
                        "likely_meaning": ambiguity.likely_meaning,
                        "confidence": ambiguity.confidence,
                        "should_ask_user": ambiguity.should_ask_user,
                        "search_hint": ambiguity.search_hint,
                    },
                )

                if ambiguity.should_ask_user:
                    question = (
                        f"Before I research this, which meaning did you intend? "
                        f"Likely options: {', '.join(ambiguity.possible_meanings) or ambiguity.likely_meaning}"
                    )
                    await publish("clarification", {"question": question, "reason": "Ambiguity too high for research."})
                    state["final_answer"] = question
                    await publish("final_answer", {"answer": question})
                    return state

                queries = await asyncio.to_thread(
                    self.query_planner.plan_queries,
                    user_input,
                    ambiguity.likely_meaning,
                    ambiguity.likely_meaning,
                    ambiguity.search_hint,
                )
                state["queries"] = queries
                await asyncio.to_thread(self.db.save_research_queries, task_id, queries)
                for query in queries:
                    await publish("search_query", {"query": query})

                search_results, search_debug = await asyncio.to_thread(
                    self.web_search.search_with_debug, task_id, queries
                )
                await asyncio.to_thread(self.db.save_search_results, search_results)
                state["search_results"] = search_results
                for debug_event in search_debug:
                    await publish_error(debug_event)
                for result in search_results:
                    await publish(
                        "search_result",
                        {
                            "query_text": result.query_text,
                            "title": result.title,
                            "url": result.url,
                            "snippet": result.snippet,
                            "rank": result.rank,
                        },
                    )

                pages, page_debug = await asyncio.to_thread(
                    self.page_fetcher.fetch_with_debug, task_id, search_results
                )
                await asyncio.to_thread(self.db.save_fetched_pages, pages)
                for debug_event in page_debug:
                    await publish_error(debug_event)

                evidence_items, evidence_debug = await asyncio.to_thread(
                    self.evidence_extractor.extract_with_debug,
                    task_id,
                    user_input,
                    pages,
                )
                await asyncio.to_thread(self.db.save_evidence_items, evidence_items)
                for debug_event in evidence_debug:
                    await publish_error(debug_event)

                evidence_rows = await asyncio.to_thread(self.db.get_evidence_items, task_id, 10)
                state["evidence_items"] = evidence_rows
                for evidence in evidence_rows:
                    await publish(
                        "evidence_item",
                        {
                            "source_url": evidence["source_url"],
                            "claim": evidence["claim"],
                            "relevance_score": float(evidence["relevance_score"]),
                        },
                    )

            context = await asyncio.to_thread(
                self.context_analyzer.analyze,
                user_input,
                ambiguity,
                evidence_rows,
                prior_memories,
            )
            await asyncio.to_thread(
                self.db.update_task_context,
                task_id,
                context.domain,
                context.phase,
                context.complexity,
            )
            state["context"] = context
            await publish(
                "context_detected",
                {
                    "domain": context.domain,
                    "phase": context.phase,
                    "complexity": context.complexity,
                    "risks": context.risks,
                    "reasoning": context.reasoning,
                },
            )

            target_count = self._resolve_agent_count(mode_decision.suggested_agent_count, context)
            agents = await asyncio.to_thread(
                self.agent_factory.create_agents,
                user_input,
                context.domain,
                context.phase,
                context.complexity,
                context.risks,
                evidence_rows,
                target_count,
                prior_memories,
            )
            await asyncio.to_thread(self.db.save_agents, task_id, agents)
            state["agents"] = agents
            for agent in agents:
                await publish(
                    "agent_created",
                    {
                        "agent_name": agent.agent_name,
                        "agent_role": agent.agent_role,
                        "responsibility": agent.responsibility,
                        "interrupt_rule": agent.interrupt_rule,
                        "exit_condition": agent.exit_condition,
                    },
                )

            all_events: list[dict] = []
            for round_number in range(1, self.config.max_rounds + 1):
                for agent in agents:
                    recent_events = await asyncio.to_thread(
                        self.db.get_recent_events, task_id, self.config.max_events_context
                    )
                    event = await asyncio.to_thread(
                        self.agent_room.generate_event,
                        task_id,
                        round_number,
                        user_input,
                        context,
                        agent,
                        recent_events,
                        evidence_rows,
                        prior_memories,
                    )
                    await asyncio.to_thread(self.db.save_event, event)
                    event_payload = {
                        "round_number": event.round_number,
                        "agent_name": event.agent_name,
                        "agent_role": event.agent_role,
                        "event_type": event.event_type,
                        "content": event.content,
                    }
                    all_events.append(event_payload)
                    await publish("agent_event", event_payload)
            state["events"] = all_events

            ambiguity_summary = self._ambiguity_summary(ambiguity, mode_decision.mode)
            memories = await asyncio.to_thread(
                self.memory_observer.extract_memories,
                user_input,
                all_events,
                ambiguity_summary,
                evidence_rows,
            )
            await asyncio.to_thread(self.db.save_memories, memories)
            state["memories"] = memories
            for memory in memories:
                await publish(
                    "memory_saved",
                    {
                        "memory_type": memory.memory_type,
                        "context": memory.context,
                        "lesson": memory.lesson,
                        "trigger": memory.trigger,
                        "confidence": memory.confidence,
                    },
                )

            final_answer = await asyncio.to_thread(
                self.synthesizer.synthesize,
                user_input,
                context.domain,
                context.phase,
                all_events,
                memories,
                evidence_rows,
                ambiguity_summary,
                prior_memories,
            )
            state["final_answer"] = final_answer
            await publish("final_answer", {"answer": final_answer})
            return state
        except Exception as exc:
            await publish(
                "error",
                {"stage": "task_runner", "level": "error", "message": str(exc), "details": ""},
            )
            state["errors"].append(
                {"stage": "task_runner", "level": "error", "message": str(exc), "details": ""}
            )
            return state

    def _resolve_agent_count(self, suggested: int, context: ContextAnalysis) -> int:
        count = suggested if suggested > 0 else 2
        if context.complexity == "low":
            count = min(count, 2)
        elif context.complexity == "high":
            count = max(count, min(3, self.config.max_agents))
        return max(1, min(self.config.max_agents, count))

    @staticmethod
    def _ambiguity_summary(ambiguity: AmbiguityAssessment | None, mode: str) -> str:
        if ambiguity is None:
            return f"mode={mode}; research skipped; no ambiguity assessment"
        return (
            f"mode={mode}; ambiguity_detected={ambiguity.ambiguity_detected}; "
            f"likely_meaning={ambiguity.likely_meaning}; confidence={ambiguity.confidence}; "
            f"should_ask_user={ambiguity.should_ask_user}; "
            f"possible_meanings="
            f"{', '.join(ambiguity.possible_meanings) if ambiguity.possible_meanings else 'none'}"
        )
