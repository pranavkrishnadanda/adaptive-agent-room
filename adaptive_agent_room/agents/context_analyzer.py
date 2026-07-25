from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import AmbiguityAssessment, ContextAnalysis, EvidenceItem, safe_list


ALLOWED_PHASES = frozenset(
    {
        "idea",
        "requirements",
        "clarification",
        "system_design",
        "implementation",
        "testing",
        "deployment",
        "maintenance",
        # Backward-compatible aliases mapped below
        "discovery",
        "planning",
        "architecture",
        "review",
        "operations",
    }
)

PHASE_ALIASES = {
    "discovery": "idea",
    "planning": "requirements",
    "architecture": "system_design",
    "review": "testing",
    "operations": "maintenance",
}


class ContextAnalyzer:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def analyze(
        self,
        user_input: str,
        ambiguity: AmbiguityAssessment | None,
        evidence_items: list[EvidenceItem] | list[dict],
        prior_memories: list[dict] | None = None,
    ) -> ContextAnalysis:
        system_prompt = (
            "You are a context analyzer for a local multi-agent runtime. "
            "Respond with valid JSON only."
        )
        evidence_text = self._format_evidence(evidence_items)
        memory_text = self._format_memories(prior_memories or [])
        ambiguity_block = self._format_ambiguity(ambiguity)
        prompt = f"""
Analyze the user's task and classify it for orchestration.

Return JSON with this exact shape:
{{
  "domain": "short domain label",
  "phase": "idea|requirements|clarification|system_design|implementation|testing|deployment|maintenance",
  "complexity": "low|medium|high",
  "risks": ["risk 1", "risk 2"],
  "reasoning": "one short paragraph"
}}

User task:
{user_input}

Ambiguity assessment:
{ambiguity_block}

Evidence (optional; may be empty when thinking without research):
{evidence_text}

Prior lessons from memory:
{memory_text}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt)
        phase = str(result.get("phase", "requirements")).strip().lower() or "requirements"
        if phase not in ALLOWED_PHASES:
            phase = "requirements"
        phase = PHASE_ALIASES.get(phase, phase)

        return ContextAnalysis(
            domain=str(result.get("domain", "general")).strip() or "general",
            phase=phase,
            complexity=str(result.get("complexity", "medium")).strip() or "medium",
            risks=safe_list(result.get("risks"))[:5],
            reasoning=str(result.get("reasoning", "")).strip(),
        )

    @staticmethod
    def _format_ambiguity(ambiguity: AmbiguityAssessment | None) -> str:
        if ambiguity is None:
            return "No ambiguity assessment (research was not required)."
        return (
            f"- ambiguity_detected: {ambiguity.ambiguity_detected}\n"
            f"- likely_meaning: {ambiguity.likely_meaning}\n"
            f"- confidence: {ambiguity.confidence}\n"
            f"- search_hint: {ambiguity.search_hint or 'none'}"
        )

    @staticmethod
    def _format_evidence(evidence_items: list[EvidenceItem] | list[dict]) -> str:
        if not evidence_items:
            return "No external evidence available."
        lines = []
        for item in evidence_items[:8]:
            if isinstance(item, dict):
                lines.append(f"- {item.get('claim', '')} (source: {item.get('source_url', '')})")
            else:
                lines.append(f"- {item.claim} (source: {item.source_url})")
        return "\n".join(lines)

    @staticmethod
    def _format_memories(memories: list[dict]) -> str:
        if not memories:
            return "No prior lessons available."
        return "\n".join(
            f"- {item.get('memory_type', 'heuristic')}: {item.get('lesson', '')} "
            f"(trigger: {item.get('trigger', '')})"
            for item in memories[:5]
        )
