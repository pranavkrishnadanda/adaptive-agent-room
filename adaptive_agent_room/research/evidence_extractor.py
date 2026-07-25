from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import EvidenceItem, FetchedPage, SearchDebugEvent


class EvidenceExtractor:
    def __init__(self, llm: LLMClient) -> None:
        self.llm = llm

    def extract(self, task_id: int, user_input: str, pages: list[FetchedPage]) -> list[EvidenceItem]:
        evidence_items, _ = self.extract_with_debug(task_id, user_input, pages)
        return evidence_items

    def extract_with_debug(
        self,
        task_id: int,
        user_input: str,
        pages: list[FetchedPage],
    ) -> tuple[list[EvidenceItem], list[SearchDebugEvent]]:
        evidence_items: list[EvidenceItem] = []
        debug_events: list[SearchDebugEvent] = []
        for page in pages:
            if page.status != "ok" or not page.content:
                continue
            try:
                page_items = self._extract_from_page(task_id, user_input, page)
            except Exception as exc:
                debug_events.append(
                    SearchDebugEvent(
                        level="error",
                        stage="evidence_extraction",
                        message=f"Evidence extraction failed for URL: {page.source_url}",
                        details=str(exc),
                    )
                )
                continue
            if not page_items:
                debug_events.append(
                    SearchDebugEvent(
                        level="warning",
                        stage="evidence_extraction",
                        message=f"No evidence items extracted from URL: {page.source_url}",
                    )
                )
            evidence_items.extend(page_items)
        evidence_items.sort(key=lambda item: item.relevance_score, reverse=True)
        if not evidence_items:
            debug_events.append(
                SearchDebugEvent(
                    level="warning",
                    stage="evidence_extraction",
                    message="No evidence items were extracted from fetched pages.",
                )
            )
        return evidence_items[:10], debug_events

    def _extract_from_page(self, task_id: int, user_input: str, page: FetchedPage) -> list[EvidenceItem]:
        system_prompt = "You extract evidence claims from web pages. Respond with valid JSON only."
        prompt = f"""
Extract up to 3 useful evidence items from this page for the user's task.

Return JSON only with this exact shape:
{{
  "evidence_items": [
    {{
      "claim": "short factual claim",
      "relevance_score": 0.0
    }}
  ]
}}

Rules:
- Claims must be grounded in the page content.
- Prefer facts relevant to the user task.
- Skip speculation.

User task:
{user_input}

Source URL:
{page.source_url}

Page title:
{page.title}

Page content:
{page.content[:6000]}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        items: list[EvidenceItem] = []
        for item in result.get("evidence_items", [])[:3]:
            try:
                score = max(0.0, min(1.0, float(item.get("relevance_score", 0.5))))
            except (TypeError, ValueError):
                score = 0.5
            claim = str(item.get("claim", "")).strip()
            if not claim:
                continue
            items.append(EvidenceItem(task_id=task_id, source_url=page.source_url, claim=claim, relevance_score=round(score, 2)))
        return items
