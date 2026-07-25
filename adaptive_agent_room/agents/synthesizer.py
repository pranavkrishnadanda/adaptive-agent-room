from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.logging_utils import get_logger


logger = get_logger("synthesizer")


class Synthesizer:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def synthesize(
        self,
        user_input: str,
        domain: str,
        phase: str,
        events: list[dict],
        memories: list[dict] | list[object],
        evidence_items: list[dict],
        ambiguity_summary: str,
        prior_memories: list[dict] | None = None,
        prior_messages: list[dict] | None = None,
    ) -> str:
        discussion = self._format_events(events)
        memory_text = self._format_memories(memories)
        prior_text = self._format_memories(prior_memories or [])
        evidence_text = self._format_evidence(evidence_items)
        conversation = self._format_prior_messages(prior_messages or [])
        evidence_count = len(evidence_items or [])
        if evidence_count == 0:
            logger.warning("synthesize called with empty evidence for input=%r", user_input[:80])
        else:
            logger.info("synthesize with evidence_count=%s", evidence_count)

        system_prompt = (
            "You synthesize multi-agent discussions into a practical final answer. "
            "Web evidence is authoritative for factual claims about products, dates, and current status. "
            "Never invent outdated product catalogs when evidence is present."
        )
        prompt = f"""
Create the final answer for the user based on the multi-agent discussion and evidence.

User task:
{user_input}

Conversation so far:
{conversation}

Detected domain: {domain}
Detected phase: {phase}

Ambiguity summary:
{ambiguity_summary}

Evidence count: {evidence_count}
Evidence (authoritative for facts):
{evidence_text}

Prior lessons from memory:
{prior_text}

Discussion:
{discussion}

Newly saved memories:
{memory_text}

Output requirements:
- Give a clear final answer.
- Prefer evidence-backed facts over agent speculation or memory.
- When evidence includes years, model names, or current product lines, use those.
- If evidence is thin or missing dates, say what is unknown instead of inventing a full catalog.
- Mention source URLs briefly when citing concrete product facts.
- Include concrete recommendations and key tradeoffs when relevant.
- Keep it readable and actionable.
- Continue the conversation naturally when prior turns exist.
""".strip()

        return self.llm.generate(prompt=prompt, system=system_prompt, temperature=0.3)

    def direct_answer(self, user_input: str, reason: str) -> str:
        system_prompt = (
            "You give a brief, friendly, direct answer. "
            "Do not invent a multi-agent discussion. Keep it short."
        )
        prompt = f"""
The system classified this message as a direct reply (no agent room, no web research).

Classification reason: {reason}

User message:
{user_input}

Reply naturally and briefly.
""".strip()
        return self.llm.generate(prompt=prompt, system=system_prompt, temperature=0.4)

    @staticmethod
    def _format_events(events: list[dict]) -> str:
        if not events:
            return "No events available."
        return "\n".join(
            f"- Round {event['round_number']} | {event['agent_name']} ({event['agent_role']}) | {event['event_type']}: {event['content']}"
            for event in events
        )

    @staticmethod
    def _format_memories(memories: list[dict] | list[object]) -> str:
        if not memories:
            return "No reusable memories saved."

        lines = []
        for memory in memories:
            if isinstance(memory, dict):
                lines.append(
                    f"- {memory.get('memory_type', 'heuristic')} | {memory.get('lesson', '')} "
                    f"(trigger: {memory.get('trigger', '')}, confidence: {memory.get('confidence', '')})"
                )
            else:
                lines.append(
                    f"- {memory.memory_type} | {memory.lesson} "
                    f"(trigger: {memory.trigger}, confidence: {memory.confidence})"
                )
        return "\n".join(lines)

    @staticmethod
    def _format_evidence(evidence_items: list[dict]) -> str:
        if not evidence_items:
            return "No evidence items available. Do not invent current product catalogs."
        return "\n".join(
            f"- {item['claim']} (source: {item['source_url']}, relevance: {item['relevance_score']})"
            for item in evidence_items[:10]
        )

    @staticmethod
    def _format_prior_messages(messages: list[dict]) -> str:
        if not messages:
            return "No prior turns."
        lines = []
        for message in messages[-20:]:
            role = str(message.get("role", "user")).strip() or "user"
            content = str(message.get("content", "")).strip()
            if content:
                lines.append(f"- {role}: {content}")
        return "\n".join(lines) if lines else "No prior turns."
