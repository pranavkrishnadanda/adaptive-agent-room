from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient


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
    ) -> str:
        discussion = self._format_events(events)
        memory_text = self._format_memories(memories)
        prior_text = self._format_memories(prior_memories or [])
        evidence_text = self._format_evidence(evidence_items)
        system_prompt = "You synthesize multi-agent discussions into a practical final answer."
        prompt = f"""
Create the final answer for the user based on the multi-agent discussion.

User task:
{user_input}

Detected domain: {domain}
Detected phase: {phase}

Ambiguity summary:
{ambiguity_summary}

Evidence:
{evidence_text}

Prior lessons from memory:
{prior_text}

Discussion:
{discussion}

Newly saved memories:
{memory_text}

Output requirements:
- Give a clear final answer.
- Include concrete recommendations.
- Mention key tradeoffs or risks.
- Distinguish evidence-backed facts from assumptions or unknowns.
- Keep it readable and actionable.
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
            return "No evidence items available."
        return "\n".join(
            f"- {item['claim']} (source: {item['source_url']}, relevance: {item['relevance_score']})"
            for item in evidence_items[:8]
        )
