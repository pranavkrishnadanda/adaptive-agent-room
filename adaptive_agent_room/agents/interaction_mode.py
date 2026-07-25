from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import ALLOWED_INTERACTION_MODES, InteractionModeDecision


class InteractionModeDetector:
    """Classify how the system should respond before research or agent creation."""

    def __init__(self, llm: LLMClient, max_agents: int) -> None:
        self.llm = llm
        self.max_agents = max_agents

    def classify(self, user_input: str, prior_messages: list[dict] | None = None) -> InteractionModeDecision:
        system_prompt = (
            "You are the interaction-mode gate for a thinking-first multi-agent runtime. "
            "Research is optional, not default. Respond with valid JSON only."
        )
        conversation = self._format_prior(prior_messages or [])
        prompt = f"""
Classify the user's message into exactly one interaction mode.

Modes:
- direct: greeting, thanks, trivial chit-chat, or a question answerable immediately without deliberation or web search
- clarify: the request is too ambiguous to proceed usefully; ask one precise clarifying question
- think: planning, design, brainstorming, tradeoffs, coding help, or internal reasoning that does not need fresh external facts
- research: needs current facts, news, citations, product specs, or freshness-dependent evidence from the web

Rules:
- Prefer think over research when the user wants reasoning, architecture, or planning.
- Prefer research when the user asks for lists of products/devices, current catalogs, release history, news, specs, prices, or anything freshness-dependent.
- Examples that MUST be research: "list all Apple devices", "current iPhone models", "what did X announce", "compare prices today".
- Prefer direct for greetings and one-line social messages.
- Prefer clarify only when you cannot choose a responsible interpretation.
- For follow-ups in an existing conversation, prefer think unless new fresh facts are required.
- suggested_agent_count: 0 for direct/clarify; 1 for simple think tasks; 2-3 for medium; up to {self.max_agents} for complex multi-perspective work.
- needs_web must be true only for research.

Return JSON with this exact shape:
{{
  "mode": "direct|clarify|think|research",
  "reason": "one short sentence",
  "needs_web": false,
  "suggested_agent_count": 0,
  "confidence": 0.0,
  "clarifying_question": "only for clarify mode, otherwise empty string"
}}

Conversation so far:
{conversation}

User message:
{user_input}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        mode = str(result.get("mode", "think")).strip().lower()
        if mode not in ALLOWED_INTERACTION_MODES:
            mode = "think"

        needs_web = bool(result.get("needs_web", False))
        if mode == "research":
            needs_web = True
        elif mode in {"direct", "clarify", "think"}:
            needs_web = False

        try:
            suggested = int(result.get("suggested_agent_count", 0))
        except (TypeError, ValueError):
            suggested = 0

        if mode in {"direct", "clarify"}:
            suggested = 0
        else:
            suggested = max(1, min(self.max_agents, suggested or 2))

        try:
            confidence = max(0.0, min(1.0, float(result.get("confidence", 0.5))))
        except (TypeError, ValueError):
            confidence = 0.5

        clarifying_question = str(result.get("clarifying_question", "")).strip()
        if mode == "clarify" and not clarifying_question:
            clarifying_question = "Could you clarify what you want help with?"

        return InteractionModeDecision(
            mode=mode,
            reason=str(result.get("reason", "")).strip() or "Classified from user intent.",
            needs_web=needs_web,
            suggested_agent_count=suggested,
            confidence=round(confidence, 2),
            clarifying_question=clarifying_question if mode == "clarify" else "",
        )

    @staticmethod
    def _format_prior(messages: list[dict]) -> str:
        if not messages:
            return "No prior turns."
        lines = []
        for message in messages[-12:]:
            role = str(message.get("role", "user")).strip() or "user"
            content = str(message.get("content", "")).strip()
            if content:
                lines.append(f"- {role}: {content[:400]}")
        return "\n".join(lines) if lines else "No prior turns."
