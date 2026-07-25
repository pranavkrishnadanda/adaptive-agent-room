from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import AmbiguityAssessment, ContextAnalysis, EvidenceItem, safe_list


class ContextAnalyzer:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def analyze(
        self,
        user_input: str,
        ambiguity: AmbiguityAssessment,
        evidence_items: list[EvidenceItem] | list[dict],
    ) -> ContextAnalysis:
        system_prompt = (
            "You are a context analyzer for a local multi-agent runtime. "
            "Respond with valid JSON only."
        )
        evidence_text = self._format_evidence(evidence_items)
        prompt = f"""
Analyze the user's task and classify it for orchestration.

Return JSON with this exact shape:
{{
  "domain": "short domain label",
  "phase": "discovery|planning|architecture|implementation|testing|review|operations",
  "complexity": "low|medium|high",
  "risks": ["risk 1", "risk 2"],
  "reasoning": "one short paragraph"
}}

User task:
{user_input}

Ambiguity assessment:
- ambiguity_detected: {ambiguity.ambiguity_detected}
- likely_meaning: {ambiguity.likely_meaning}
- confidence: {ambiguity.confidence}
- search_hint: {ambiguity.search_hint or 'none'}

Evidence:
{evidence_text}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt)
        return ContextAnalysis(
            domain=str(result.get("domain", "general")).strip() or "general",
            phase=str(result.get("phase", "planning")).strip() or "planning",
            complexity=str(result.get("complexity", "medium")).strip() or "medium",
            risks=safe_list(result.get("risks"))[:5],
            reasoning=str(result.get("reasoning", "")).strip(),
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
