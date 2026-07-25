from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import AmbiguityAssessment, safe_list


class AmbiguityDetector:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def analyze(self, user_input: str) -> AmbiguityAssessment:
        system_prompt = "You detect ambiguity in user questions for web research. Respond with valid JSON only."
        prompt = f"""
Analyze the user input for ambiguous terms before web search.

Return JSON only with this exact shape:
{{
  "ambiguity_detected": true,
  "possible_meanings": ["meaning 1", "meaning 2"],
  "likely_meaning": "best current interpretation",
  "confidence": 0.0,
  "should_ask_user": false,
  "search_hint": "short search disambiguation hint"
}}

Guidelines:
- Detect multiple plausible meanings if they exist.
- Set should_ask_user to true only when the likely meaning is too weak for responsible research.
- If meaning is fairly clear, still mention the ambiguity but provide a practical likely meaning.

User input:
{user_input}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        confidence = result.get("confidence", 0.5)
        try:
            confidence_value = max(0.0, min(1.0, float(confidence)))
        except (TypeError, ValueError):
            confidence_value = 0.5

        return AmbiguityAssessment(
            ambiguity_detected=bool(result.get("ambiguity_detected", False)),
            possible_meanings=safe_list(result.get("possible_meanings"))[:5],
            likely_meaning=str(result.get("likely_meaning", user_input)).strip() or user_input,
            confidence=round(confidence_value, 2),
            should_ask_user=bool(result.get("should_ask_user", False)),
            search_hint=str(result.get("search_hint", "")).strip(),
        )
