from __future__ import annotations

from typing import Any

from adaptive_agent_room.db import Database
from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import AgentEvent, AgentSpec, ContextAnalysis


ALLOWED_EVENT_TYPES = {
    "proposal",
    "challenge",
    "support",
    "correction",
    "question",
    "decision",
    "memory_candidate",
}


class AgentRoom:
    def __init__(
        self,
        db: Database,
        llm: LLMClient,
        max_rounds: int,
        max_events_context: int,
    ) -> None:
        self.db = db
        self.llm = llm
        self.max_rounds = max_rounds
        self.max_events_context = max_events_context

    def run_discussion(
        self,
        task_id: int,
        user_input: str,
        context: ContextAnalysis,
        agents: list[AgentSpec],
        evidence_items: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        # The event bus is the database itself: each agent reads recent events, then writes one new event.
        for round_number in range(1, self.max_rounds + 1):
            for agent in agents:
                recent_events = self.db.get_recent_events(task_id, self.max_events_context)
                event = self._generate_agent_event(
                    task_id=task_id,
                    round_number=round_number,
                    user_input=user_input,
                    context=context,
                    agent=agent,
                    recent_events=recent_events,
                    evidence_items=evidence_items,
                )
                self.db.save_event(event)
        return self.db.get_all_events(task_id)

    def generate_event(
        self,
        task_id: int,
        round_number: int,
        user_input: str,
        context: ContextAnalysis,
        agent: AgentSpec,
        recent_events: list[dict[str, Any]],
        evidence_items: list[dict[str, Any]],
        prior_memories: list[dict[str, Any]] | None = None,
    ) -> AgentEvent:
        return self._generate_agent_event(
            task_id=task_id,
            round_number=round_number,
            user_input=user_input,
            context=context,
            agent=agent,
            recent_events=recent_events,
            evidence_items=evidence_items,
            prior_memories=prior_memories or [],
        )

    def _generate_agent_event(
        self,
        task_id: int,
        round_number: int,
        user_input: str,
        context: ContextAnalysis,
        agent: AgentSpec,
        recent_events: list[dict[str, Any]],
        evidence_items: list[dict[str, Any]],
        prior_memories: list[dict[str, Any]] | None = None,
    ) -> AgentEvent:
        event_text = self._format_events(recent_events)
        evidence_text = self._format_evidence(evidence_items)
        memory_text = self._format_memories(prior_memories or [])
        system_prompt = (
            "You are one temporary agent in a local multi-agent room. "
            "Respond with valid JSON only and keep output concise."
        )
        prompt = f"""
You are participating in a multi-agent discussion.

Current task:
{user_input}

Shared context:
- Domain: {context.domain}
- Phase: {context.phase}
- Complexity: {context.complexity}
- Risks: {', '.join(context.risks) if context.risks else 'none'}

Your identity:
- Name: {agent.agent_name}
- Role: {agent.agent_role}
- Responsibility: {agent.responsibility}
- Interrupt rule: {agent.interrupt_rule}
- Exit condition: {agent.exit_condition}

Discussion round: {round_number} of {self.max_rounds}

Evidence items:
{evidence_text}

Prior lessons from memory:
{memory_text}

Recent events:
{event_text}

Return JSON only with this exact shape:
{{
  "event_type": "proposal|challenge|support|correction|question|decision|memory_candidate",
  "content": "one short paragraph, under 100 words"
}}

Rules:
- Add one useful event only.
- Avoid repeating the latest points.
- Separate evidence-backed facts, assumptions, and unknowns when relevant.
- Do not invent facts when evidence is missing.
- Prefer evidence claims over memory or speculation for product lists, dates, and current models.
- When the user asks for a list/catalog, put concrete product names from evidence into your content — do not only propose where to look next.
- Only mention model names that appear in the Evidence items. Do not invent newer generations.
- Do not write process-only advice like "consult Apple.com" or "cross-reference Wikipedia" unless you also include concrete facts from evidence.
- Reference source URLs when practical.
- Apply prior lessons when their triggers match, but never let process lessons replace answering the user.
- If you disagree, be specific.
- If you need more information, ask a precise question.
- Prefer practical progress over abstract commentary.
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.3)
        event_type = str(result.get("event_type", "proposal")).strip().lower()
        if event_type not in ALLOWED_EVENT_TYPES:
            event_type = "proposal"

        content = str(result.get("content", "Provide a useful next step.")).strip() or "Provide a useful next step."
        return AgentEvent(
            task_id=task_id,
            round_number=round_number,
            agent_name=agent.agent_name,
            agent_role=agent.agent_role,
            event_type=event_type,
            content=content,
        )

    @staticmethod
    def _format_events(events: list[dict[str, Any]]) -> str:
        if not events:
            return "No prior events yet."
        lines = []
        for event in events:
            lines.append(
                f"- Round {event['round_number']} | {event['agent_name']} ({event['agent_role']}) | "
                f"{event['event_type']}: {event['content']}"
            )
        return "\n".join(lines)

    @staticmethod
    def _format_evidence(evidence_items: list[dict[str, Any]]) -> str:
        if not evidence_items:
            return "No evidence items available. Treat factual claims as unknown unless clearly marked as assumptions."
        return "\n".join(
            f"- claim: {item['claim']} | source: {item['source_url']} | relevance: {item['relevance_score']}"
            for item in evidence_items[:6]
        )

    @staticmethod
    def _format_memories(memories: list[dict[str, Any]]) -> str:
        if not memories:
            return "No prior lessons available."
        return "\n".join(
            f"- {item.get('memory_type', 'heuristic')}: {item.get('lesson', '')} "
            f"(trigger: {item.get('trigger', '')})"
            for item in memories[:5]
        )
