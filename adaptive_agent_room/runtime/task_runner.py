from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from adaptive_agent_room.agents.agent_factory import AgentFactory
from adaptive_agent_room.agents.agent_room import AgentRoom
from adaptive_agent_room.agents.context_analyzer import ContextAnalyzer
from adaptive_agent_room.agents.interaction_mode import InteractionModeDetector
from adaptive_agent_room.agents.memory_observer import MemoryObserver
from adaptive_agent_room.agents.synthesizer import Synthesizer
from adaptive_agent_room.db import Database
from adaptive_agent_room.llm.client import build_llm_client
from adaptive_agent_room.models import (
    AmbiguityAssessment,
    AgentSpec,
    AppConfig,
    ContextAnalysis,
    RoomPlan,
    SearchDebugEvent,
)
from adaptive_agent_room.research.ambiguity_detector import AmbiguityDetector
from adaptive_agent_room.research.evidence_extractor import EvidenceExtractor
from adaptive_agent_room.research.page_fetcher import PageFetcher
from adaptive_agent_room.research.search_query_planner import SearchQueryPlanner
from adaptive_agent_room.research.web_search import WebSearch
from adaptive_agent_room.runtime.room_plan import build_room_plan
from adaptive_agent_room.logging_utils import clip, get_logger
from adaptive_agent_room.cache.session_cache import SessionCache


Emitter = Callable[[dict], Awaitable[None]]
logger = get_logger("task_runner")


class TaskRunner:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.db = Database(config)
        self.db.init_schema()
        self.session_cache = SessionCache(config.valkey_url)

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
        self.web_search = WebSearch(config.max_results_per_query)
        self.page_fetcher = PageFetcher(config.max_pages_to_fetch)
        self.evidence_extractor = EvidenceExtractor(llm)
        self.context_analyzer = ContextAnalyzer(llm)
        self.agent_factory = AgentFactory(llm, config.max_agents)
        self.agent_room = AgentRoom(self.db, llm, config.max_rounds, config.max_events_context)
        self.memory_observer = MemoryObserver(llm, config.max_memory_writes)
        self.synthesizer = Synthesizer(llm)

    async def create_task(self, user_input: str, session_id: int | None = None) -> int:
        task = await asyncio.to_thread(self.db.create_task_stub, user_input, session_id)
        return task.id

    def load_prior_messages(self, session_id: int | None) -> list[dict]:
        if not session_id:
            return []
        cached = self.session_cache.get_messages(session_id)
        if cached is not None:
            return cached
        messages = self.db.get_session_messages(session_id, limit=40)
        normalized = [
            {
                "role": row["role"],
                "content": row["content"],
                "task_id": row.get("task_id"),
            }
            for row in messages
        ]
        if normalized:
            self.session_cache.set_messages(session_id, normalized)
            logger.debug("session_cache=miss session=%s hydrated count=%s", session_id, len(normalized))
        return normalized

    def persist_session_message(
        self,
        session_id: int | None,
        role: str,
        content: str,
        task_id: int | None = None,
    ) -> list[dict]:
        if not session_id:
            return []
        self.db.append_session_message(session_id, role, content, task_id=task_id)
        messages = self.db.get_session_messages(session_id, limit=40)
        normalized = [
            {
                "role": row["role"],
                "content": row["content"],
                "task_id": row.get("task_id"),
            }
            for row in messages
        ]
        self.session_cache.set_messages(session_id, normalized)
        return normalized

    async def run_task(
        self,
        task_id: int,
        user_input: str,
        emit: Emitter | None = None,
        session_id: int | None = None,
        prior_messages: list[dict] | None = None,
    ) -> dict:
        state: dict = {
            "task_id": task_id,
            "session_id": session_id,
            "user_input": user_input,
            "interaction_mode": None,
            "room_plan": None,
            "ambiguity": None,
            "queries": [],
            "search_results": [],
            "evidence_items": [],
            "prior_memories": [],
            "prior_messages": prior_messages or [],
            "context": None,
            "agents": [],
            "events": [],
            "memories": [],
            "final_answer": "",
            "errors": [],
            "timings": [],
        }
        total_started = time.perf_counter()
        logger.info(
            "task=%s START session=%s input=%r prior_turns=%s",
            task_id,
            session_id,
            clip(user_input, 140),
            len(prior_messages or []),
        )
        if session_id:
            self.session_cache.set_turn_status(session_id, "running", task_id=task_id)

        async def publish(message_type: str, payload: dict) -> None:
            message = {
                "type": message_type,
                "task_id": str(task_id),
                "payload": payload,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            if emit:
                await emit(message)

        async def publish_timing(stage: str, duration_ms: float, details: str = "") -> None:
            payload = {
                "stage": stage,
                "duration_ms": round(duration_ms, 1),
                "details": details,
            }
            state["timings"].append(payload)
            logger.info(
                "task=%s timing stage=%s %.0fms %s",
                task_id,
                stage,
                duration_ms,
                details or "",
            )
            await publish("stage_timing", payload)

        async def publish_error(debug_event: SearchDebugEvent) -> None:
            payload = {
                "stage": debug_event.stage,
                "level": debug_event.level,
                "message": debug_event.message,
                "details": debug_event.details,
            }
            # Dedupe repeated failures; only surface true errors in the room feed.
            signature = (payload["stage"], payload["message"])
            existing = {(item.get("stage"), item.get("message")) for item in state["errors"]}
            if signature in existing:
                return
            state["errors"].append(payload)
            log_fn = logger.error if debug_event.level == "error" else logger.warning
            log_fn(
                "task=%s %s/%s: %s %s",
                task_id,
                debug_event.level,
                debug_event.stage,
                debug_event.message,
                clip(debug_event.details or "", 120),
            )
            if debug_event.level == "error":
                await publish("error", payload)
            elif debug_event.level == "warning":
                await publish("research_notice", payload)

        try:
            started = time.perf_counter()
            logger.debug("task=%s stage=interaction_mode", task_id)
            mode_decision = await asyncio.to_thread(
                self.interaction_mode_detector.classify,
                user_input,
                prior_messages or [],
            )
            await publish_timing("interaction_mode", (time.perf_counter() - started) * 1000)
            state["interaction_mode"] = mode_decision
            logger.info(
                "task=%s mode=%s needs_web=%s agents_suggested=%s confidence=%.2f reason=%r",
                task_id,
                mode_decision.mode,
                mode_decision.needs_web,
                mode_decision.suggested_agent_count,
                mode_decision.confidence,
                clip(mode_decision.reason, 120),
            )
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
                started = time.perf_counter()
                final_answer = await asyncio.to_thread(
                    self.synthesizer.direct_answer,
                    user_input,
                    mode_decision.reason,
                )
                await publish_timing("synthesize", (time.perf_counter() - started) * 1000, "direct")
                state["final_answer"] = final_answer
                if session_id:
                    await asyncio.to_thread(
                        self.persist_session_message, session_id, "assistant", final_answer, task_id
                    )
                    self.session_cache.set_turn_status(session_id, "idle", task_id=task_id)
                await publish("final_answer", {"answer": final_answer})
                await publish_timing("total", (time.perf_counter() - total_started) * 1000, "direct")
                return state

            if mode_decision.mode == "clarify":
                question = mode_decision.clarifying_question or "Could you clarify what you want help with?"
                await publish("clarification", {"question": question, "reason": mode_decision.reason})
                state["final_answer"] = question
                if session_id:
                    await asyncio.to_thread(
                        self.persist_session_message, session_id, "assistant", question, task_id
                    )
                    self.session_cache.set_turn_status(session_id, "idle", task_id=task_id)
                await publish("final_answer", {"answer": question})
                await publish_timing("total", (time.perf_counter() - total_started) * 1000, "clarify")
                return state

            # Follow-ups stay leaner than first-turn research rooms.
            if prior_messages:
                mode_decision.suggested_agent_count = min(2, mode_decision.suggested_agent_count or 2)
            prior_memories = await asyncio.to_thread(self.db.get_memory_entries, 8)
            prior_memories = self._filter_actionable_memories(prior_memories)
            state["prior_memories"] = prior_memories

            ambiguity: AmbiguityAssessment | None = None
            evidence_rows: list[dict] = []

            if mode_decision.mode == "research":
                research_started = time.perf_counter()
                logger.debug("task=%s stage=ambiguity", task_id)
                ambiguity = await asyncio.to_thread(self.ambiguity_detector.analyze, user_input)
                state["ambiguity"] = ambiguity
                logger.info(
                    "task=%s ambiguity=%s ask_user=%s likely=%r",
                    task_id,
                    ambiguity.ambiguity_detected,
                    ambiguity.should_ask_user,
                    clip(ambiguity.likely_meaning, 100),
                )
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
                    if session_id:
                        await asyncio.to_thread(
                            self.persist_session_message, session_id, "assistant", question, task_id
                        )
                        self.session_cache.set_turn_status(session_id, "idle", task_id=task_id)
                    await publish("final_answer", {"answer": question})
                    await publish_timing("total", (time.perf_counter() - total_started) * 1000, "clarify_research")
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
                logger.info("task=%s queries=%s", task_id, queries)
                for query in queries:
                    await publish("search_query", {"query": query})

                logger.debug("task=%s stage=web_search", task_id)
                search_results, search_debug = await asyncio.to_thread(
                    self.web_search.search_with_debug, task_id, queries
                )
                await asyncio.to_thread(self.db.save_search_results, search_results)
                state["search_results"] = search_results
                logger.info("task=%s search_hits=%s", task_id, len(search_results))
                for debug_event in search_debug:
                    await publish_error(debug_event)
                for result in search_results:
                    logger.debug(
                        "task=%s hit rank=%s title=%r url=%s",
                        task_id,
                        result.rank,
                        clip(result.title, 80),
                        result.url,
                    )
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

                logger.debug("task=%s stage=page_fetch", task_id)
                pages, page_debug = await asyncio.to_thread(
                    self.page_fetcher.fetch_with_debug, task_id, search_results
                )
                await asyncio.to_thread(self.db.save_fetched_pages, pages)
                logger.info(
                    "task=%s pages=%s statuses=%s",
                    task_id,
                    len(pages),
                    [page.status for page in pages],
                )
                for debug_event in page_debug:
                    await publish_error(debug_event)

                logger.debug("task=%s stage=evidence", task_id)
                evidence_items, evidence_debug = await asyncio.to_thread(
                    self.evidence_extractor.extract_with_debug,
                    task_id,
                    user_input,
                    pages,
                    search_results,
                )
                await asyncio.to_thread(self.db.save_evidence_items, evidence_items)
                logger.info("task=%s evidence_items=%s", task_id, len(evidence_items))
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
                await publish_timing("research", (time.perf_counter() - research_started) * 1000)

            started = time.perf_counter()
            logger.debug("task=%s stage=context", task_id)
            context = await asyncio.to_thread(
                self.context_analyzer.analyze,
                user_input,
                ambiguity,
                evidence_rows,
                prior_memories,
            )
            await publish_timing("context", (time.perf_counter() - started) * 1000)
            logger.info(
                "task=%s context domain=%s phase=%s complexity=%s",
                task_id,
                context.domain,
                context.phase,
                context.complexity,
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

            room_plan = build_room_plan(mode_decision, context, self.config)
            state["room_plan"] = room_plan
            logger.info(
                "task=%s room_plan agents=%s proposal=%s reactive=%s speakers=%s",
                task_id,
                room_plan.agent_count,
                room_plan.proposal_rounds,
                room_plan.reactive_rounds,
                room_plan.reactive_speakers,
            )
            await publish(
                "room_plan",
                {
                    "agent_count": room_plan.agent_count,
                    "proposal_rounds": room_plan.proposal_rounds,
                    "reactive_rounds": room_plan.reactive_rounds,
                    "reactive_speakers": room_plan.reactive_speakers,
                },
            )

            started = time.perf_counter()
            logger.debug("task=%s stage=factory requested_agents=%s", task_id, room_plan.agent_count)
            agents = await asyncio.to_thread(
                self.agent_factory.create_agents,
                user_input,
                context.domain,
                context.phase,
                context.complexity,
                context.risks,
                evidence_rows,
                room_plan.agent_count,
                prior_memories,
            )
            await publish_timing(
                "factory",
                (time.perf_counter() - started) * 1000,
                f"agents={len(agents)}",
            )
            await asyncio.to_thread(self.db.save_agents, task_id, agents)
            state["agents"] = agents
            for agent in agents:
                logger.info(
                    "task=%s agent_created name=%s role=%s responsibility=%r",
                    task_id,
                    agent.agent_name,
                    agent.agent_role,
                    clip(agent.responsibility, 100),
                )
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

            logger.info("task=%s discussion start agents=%s", task_id, len(agents))
            all_events = await self._run_hybrid_discussion(
                task_id=task_id,
                user_input=user_input,
                context=context,
                agents=agents,
                room_plan=room_plan,
                evidence_rows=evidence_rows,
                prior_memories=prior_memories,
                publish=publish,
                publish_timing=publish_timing,
            )
            state["events"] = all_events

            ambiguity_summary = self._ambiguity_summary(ambiguity, mode_decision.mode)
            started = time.perf_counter()
            memories = await asyncio.to_thread(
                self.memory_observer.extract_memories,
                user_input,
                all_events,
                ambiguity_summary,
                evidence_rows,
            )
            await publish_timing("memory", (time.perf_counter() - started) * 1000)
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

            started = time.perf_counter()
            final_answer = await asyncio.to_thread(
                self.synthesizer.synthesize,
                user_input,
                context.domain,
                context.phase,
                all_events,
                [],  # do not inject newly saved process memories into the user answer
                evidence_rows,
                ambiguity_summary,
                [],  # prior process memories already filtered for agents; keep answer clean
                prior_messages or [],
            )
            await publish_timing("synthesize", (time.perf_counter() - started) * 1000)
            state["final_answer"] = final_answer
            logger.info(
                "task=%s final_answer chars=%s preview=%r",
                task_id,
                len(final_answer or ""),
                clip(final_answer, 160),
            )
            if session_id:
                await asyncio.to_thread(
                    self.persist_session_message,
                    session_id,
                    "assistant",
                    final_answer,
                    task_id,
                )
                self.session_cache.set_turn_status(session_id, "idle", task_id=task_id)
            await publish("final_answer", {"answer": final_answer})
            await publish_timing("total", (time.perf_counter() - total_started) * 1000)
            logger.info("task=%s DONE", task_id)
            return state
        except Exception as exc:
            logger.exception("task=%s FAILED: %s", task_id, exc)
            if session_id:
                self.session_cache.set_turn_status(session_id, "error", task_id=task_id)
            await publish(
                "error",
                {"stage": "task_runner", "level": "error", "message": str(exc), "details": ""},
            )
            state["errors"].append(
                {"stage": "task_runner", "level": "error", "message": str(exc), "details": ""}
            )
            await publish_timing("total", (time.perf_counter() - total_started) * 1000, "error")
            return state

    async def _run_hybrid_discussion(
        self,
        task_id: int,
        user_input: str,
        context: ContextAnalysis,
        agents: list[AgentSpec],
        room_plan: RoomPlan,
        evidence_rows: list[dict],
        prior_memories: list[dict],
        publish: Callable[[str, dict], Awaitable[None]],
        publish_timing: Callable[..., Awaitable[None]],
    ) -> list[dict]:
        all_events: list[dict] = []

        # Round 1: parallel proposals from the same event snapshot.
        for proposal_round in range(1, room_plan.proposal_rounds + 1):
            round_started = time.perf_counter()
            logger.info(
                "task=%s proposal round=%s parallel agents=%s",
                task_id,
                proposal_round,
                [agent.agent_name for agent in agents],
            )
            snapshot = await asyncio.to_thread(
                self.db.get_recent_events, task_id, self.config.max_events_context
            )

            async def generate_one(agent: AgentSpec) -> dict[str, Any]:
                logger.debug(
                    "task=%s agent=%s speaking round=%s (proposal)",
                    task_id,
                    agent.agent_name,
                    proposal_round,
                )
                event = await asyncio.to_thread(
                    self.agent_room.generate_event,
                    task_id,
                    proposal_round,
                    user_input,
                    context,
                    agent,
                    snapshot,
                    evidence_rows,
                    prior_memories,
                )
                await asyncio.to_thread(self.db.save_event, event)
                return {
                    "round_number": event.round_number,
                    "agent_name": event.agent_name,
                    "agent_role": event.agent_role,
                    "event_type": event.event_type,
                    "content": event.content,
                }

            tasks = [asyncio.create_task(generate_one(agent)) for agent in agents]
            for finished in asyncio.as_completed(tasks):
                event_payload = await finished
                all_events.append(event_payload)
                logger.info(
                    "task=%s agent_event round=%s agent=%s type=%s content=%r",
                    task_id,
                    event_payload["round_number"],
                    event_payload["agent_name"],
                    event_payload["event_type"],
                    clip(event_payload["content"], 140),
                )
                await publish("agent_event", event_payload)

            await publish_timing(
                "room_round",
                (time.perf_counter() - round_started) * 1000,
                f"proposal parallel agents={len(agents)} round={proposal_round}",
            )

        # Later rounds: lean sequential reactions so agents can respond to newest events.
        reactive_agents = agents[: room_plan.reactive_speakers]
        for offset in range(room_plan.reactive_rounds):
            round_number = room_plan.proposal_rounds + offset + 1
            round_started = time.perf_counter()
            logger.info(
                "task=%s reactive round=%s speakers=%s",
                task_id,
                round_number,
                [agent.agent_name for agent in reactive_agents],
            )
            for agent in reactive_agents:
                logger.debug(
                    "task=%s agent=%s speaking round=%s (reactive)",
                    task_id,
                    agent.agent_name,
                    round_number,
                )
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
                logger.info(
                    "task=%s agent_event round=%s agent=%s type=%s content=%r",
                    task_id,
                    event_payload["round_number"],
                    event_payload["agent_name"],
                    event_payload["event_type"],
                    clip(event_payload["content"], 140),
                )
                await publish("agent_event", event_payload)

            await publish_timing(
                "room_round",
                (time.perf_counter() - round_started) * 1000,
                f"reactive sequential speakers={len(reactive_agents)} round={round_number}",
            )

        return all_events

    @staticmethod
    def _filter_actionable_memories(memories: list[dict]) -> list[dict]:
        """Drop research-process heuristics that make agents point at websites instead of answering."""
        banned = (
            "consult",
            "cross-reference",
            "official website",
            "official sources",
            "reputable source",
            "credibility",
            "verify information",
            "multiple sources",
            "start with broad",
            "outdated sources",
            "apple.com",
            "wikipedia",
        )
        kept: list[dict] = []
        for memory in memories:
            lesson = str(memory.get("lesson", "")).lower()
            trigger = str(memory.get("trigger", "")).lower()
            blob = f"{lesson} {trigger}"
            if any(token in blob for token in banned):
                continue
            kept.append(memory)
        return kept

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
