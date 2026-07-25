from __future__ import annotations

from ollama_client import OllamaClient


class Synthesizer:
    def __init__(self, ollama: OllamaClient) -> None:
        self.ollama = ollama

    def synthesize(
        self,
        user_input: str,
        domain: str,
        phase: str,
        events: list[dict],
        memories: list[dict] | list[object],
        evidence_items: list[dict],
        ambiguity_summary: str,
    ) -> str:
        discussion = self._format_events(events)
        memory_text = self._format_memories(memories)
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

Discussion:
{discussion}

Saved memories:
{memory_text}

Output requirements:
- Give a clear final answer.
- Include concrete recommendations.
- Mention key tradeoffs or risks.
- Distinguish evidence-backed facts from assumptions or unknowns.
- Keep it readable and actionable.
""".strip()

        return self.ollama.generate(prompt=prompt, system=system_prompt, temperature=0.3)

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
