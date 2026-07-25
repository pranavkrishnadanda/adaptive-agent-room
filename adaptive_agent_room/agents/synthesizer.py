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
        # Do not feed research-process memories into the user-facing answer.
        evidence_text = self._format_evidence(evidence_items)
        conversation = self._format_prior_messages(prior_messages or [])
        evidence_count = len(evidence_items or [])
        if evidence_count == 0:
            logger.warning("synthesize called with empty evidence for input=%r", user_input[:80])
        else:
            logger.info("synthesize with evidence_count=%s", evidence_count)

        system_prompt = (
            "You write the final user-facing answer. "
            "Answer the question directly with concrete facts. "
            "Never replace the answer with a bibliography or 'go visit these websites' instructions. "
            "Web evidence is authoritative for products, dates, and current status."
        )
        prompt = f"""
Answer the user's request using the evidence and discussion.

User task:
{user_input}

Conversation so far:
{conversation}

Detected domain: {domain}
Detected phase: {phase}

Ambiguity summary:
{ambiguity_summary}

Evidence count: {evidence_count}
Evidence (use these facts):
{evidence_text}

Discussion (supporting context only — ignore process talk about where to look):
{discussion}

Hard requirements:
- Answer the user question itself. If they asked for a list, produce a structured list by device type
  (e.g. smartphones, tablets, watches, earbuds, TVs, appliances, laptops — use categories present in evidence).
- ONLY include product/series names that appear in the evidence. Do not invent generations.
- If the user asked for history / since founding / all models ever:
  - Organize by device type, and under each type list major product LINEAGES/series from evidence
    (e.g. Galaxy S / A / Z / Note; Galaxy Tab; Galaxy Watch), not only today's storefront SKUs.
  - Be honest: a literal complete SKU list since company founding is impossible in one answer;
    give the best evidence-backed catalog by type and note gaps.
- Prefer CURRENT lines when the user only asked for "current/now". For historical asks, include lineages + a short current snapshot.
- Put truly vintage one-offs in a separate Historical note if present.
- If evidence is incomplete, give the best partial list AND clearly say what is missing.
- Do NOT tell the user to consult brand websites instead of answering.
- You may cite sources briefly after facts, but sources are not the answer.
- Ignore discussion points that invent models not present in evidence.
- Keep it readable and useful.
""".strip()

        return self.llm.generate(prompt=prompt, system=system_prompt, temperature=0.2)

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
    def _format_evidence(evidence_items: list[dict]) -> str:
        if not evidence_items:
            return "No evidence items available."
        return "\n".join(
            f"- {item['claim']} (source: {item['source_url']}, relevance: {item['relevance_score']})"
            for item in evidence_items[:12]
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
