from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import MemoryEntry


class MemoryObserver:
    def __init__(self, llm: LLMClient, max_memory_writes: int) -> None:
        self.llm = llm
        self.max_memory_writes = max_memory_writes

    def extract_memories(
        self,
        user_input: str,
        events: list[dict],
        ambiguity_summary: str,
        evidence_items: list[dict],
    ) -> list[MemoryEntry]:
        discussion = self._format_events(events)
        evidence_text = self._format_evidence(evidence_items)
        system_prompt = (
            "You extract reusable lessons from agent discussions. "
            "Respond with valid JSON only."
        )
        prompt = f"""
Review the discussion and extract up to {self.max_memory_writes} reusable lessons.

Return JSON only with this shape:
{{
  "memories": [
    {{
      "memory_type": "pattern|warning|decision_rule|heuristic",
      "context": "short context",
      "lesson": "reusable lesson",
      "trigger": "when to use this lesson",
      "confidence": 0.0
    }}
  ]
}}

Only include lessons that are generalizable beyond this exact task.
Do NOT store research-process advice such as "consult official websites", "cross-reference sources",
"verify credibility", or "start with broad sources". Those are not useful product lessons.
Prefer domain substance (product patterns, technical tradeoffs, decision criteria).

User task:
{user_input}

Ambiguity summary:
{ambiguity_summary}

Evidence summary:
{evidence_text}

Discussion:
{discussion}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        memories: list[MemoryEntry] = []
        for item in result.get("memories", [])[: self.max_memory_writes]:
            confidence = item.get("confidence", 0.5)
            try:
                confidence_value = max(0.0, min(1.0, float(confidence)))
            except (TypeError, ValueError):
                confidence_value = 0.5

            memories.append(
                MemoryEntry(
                    memory_type=str(item.get("memory_type", "heuristic")).strip() or "heuristic",
                    context=str(item.get("context", "general")).strip() or "general",
                    lesson=str(item.get("lesson", "Capture a reusable practice.")).strip()
                    or "Capture a reusable practice.",
                    trigger=str(item.get("trigger", "when similar situations appear")).strip()
                    or "when similar situations appear",
                    confidence=round(confidence_value, 2),
                )
            )
        return memories

    @staticmethod
    def _format_events(events: list[dict]) -> str:
        if not events:
            return "No events available."
        return "\n".join(
            f"- Round {event['round_number']} | {event['agent_name']} | {event['event_type']}: {event['content']}"
            for event in events
        )

    @staticmethod
    def _format_evidence(evidence_items: list[dict]) -> str:
        if not evidence_items:
            return "No evidence available."
        return "\n".join(
            f"- {item['claim']} (source: {item['source_url']})" for item in evidence_items[:6]
        )
