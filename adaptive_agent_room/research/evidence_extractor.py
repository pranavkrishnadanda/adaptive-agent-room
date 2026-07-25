from __future__ import annotations

import re

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.logging_utils import get_logger
from adaptive_agent_room.models import EvidenceItem, FetchedPage, SearchDebugEvent, SearchResultItem


logger = get_logger("evidence")

_YEAR_OR_MODEL = re.compile(
    r"\b(20\d{2}|iphone\s?\d+|ipad\s?(pro|air|mini)?|series\s?\d+|m[1-4]\b|apple\s?watch)\b",
    re.IGNORECASE,
)


class EvidenceExtractor:
    """Snippet-first evidence; one LLM pass when snippets lack specificity."""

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
        search_results: list[SearchResultItem] | None = None,
    ) -> tuple[list[EvidenceItem], list[SearchDebugEvent]]:
        debug_events: list[SearchDebugEvent] = []
        evidence_items = self._evidence_from_snippets(task_id, search_results or [])

        if evidence_items:
            debug_events.append(
                SearchDebugEvent(
                    level="warning",
                    stage="evidence_extraction",
                    message="Using search snippets as evidence (fast path).",
                    details=f"{len(evidence_items)} snippet-backed claims.",
                )
            )

        needs_llm = len(evidence_items) < 2 or not self._snippets_look_specific(evidence_items)
        if needs_llm:
            page_items = self._extract_from_top_pages(task_id, user_input, pages)
            if page_items:
                debug_events.append(
                    SearchDebugEvent(
                        level="warning",
                        stage="evidence_extraction",
                        message="Ran one LLM evidence pass over top page content.",
                        details=f"Added {len(page_items)} page-backed claims.",
                    )
                )
                evidence_items.extend(page_items)
            elif pages:
                for page in pages[:1]:
                    if page.status == "ok" and page.content:
                        try:
                            evidence_items.extend(self._extract_from_page(task_id, user_input, page))
                        except Exception as exc:
                            debug_events.append(
                                SearchDebugEvent(
                                    level="error",
                                    stage="evidence_extraction",
                                    message=f"Evidence extraction failed for URL: {page.source_url}",
                                    details=str(exc),
                                )
                            )

        evidence_items.sort(key=lambda item: item.relevance_score, reverse=True)
        if not evidence_items:
            debug_events.append(
                SearchDebugEvent(
                    level="warning",
                    stage="evidence_extraction",
                    message="No evidence items were extracted from fetched pages or snippets.",
                )
            )
            logger.warning("task=%s no evidence extracted", task_id)
        else:
            logger.info("task=%s evidence_count=%s", task_id, len(evidence_items))
        return evidence_items[:10], debug_events

    def _extract_from_top_pages(
        self, task_id: int, user_input: str, pages: list[FetchedPage]
    ) -> list[EvidenceItem]:
        ok_pages = [page for page in pages if page.status == "ok" and page.content][:2]
        if not ok_pages:
            return []
        if len(ok_pages) == 1:
            return self._extract_from_page(task_id, user_input, ok_pages[0])

        # One LLM call over concatenated top-2 excerpts.
        combined = "\n\n".join(
            f"Source: {page.source_url}\nTitle: {page.title}\n{page.content[:2000]}" for page in ok_pages
        )
        system_prompt = "You extract evidence claims from web pages. Respond with valid JSON only."
        prompt = f"""
Extract up to 5 useful evidence items for the user's task from these page excerpts.

Return JSON only with this exact shape:
{{
  "evidence_items": [
    {{
      "claim": "short factual claim including years/model names when present",
      "source_url": "url the claim came from",
      "relevance_score": 0.0
    }}
  ]
}}

Rules:
- Claims must be grounded in the excerpts.
- Prefer current/recent product generations, release years, and dated facts.
- Skip speculation.

User task:
{user_input}

Excerpts:
{combined[:4000]}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        items: list[EvidenceItem] = []
        allowed_urls = {page.source_url for page in ok_pages}
        for item in result.get("evidence_items", [])[:5]:
            claim = str(item.get("claim", "")).strip()
            if not claim:
                continue
            source = str(item.get("source_url", "")).strip() or ok_pages[0].source_url
            if source not in allowed_urls:
                source = ok_pages[0].source_url
            try:
                score = max(0.0, min(1.0, float(item.get("relevance_score", 0.6))))
            except (TypeError, ValueError):
                score = 0.6
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=source,
                    claim=claim,
                    relevance_score=round(score, 2),
                )
            )
        return items

    def _extract_from_page(self, task_id: int, user_input: str, page: FetchedPage) -> list[EvidenceItem]:
        system_prompt = "You extract evidence claims from web pages. Respond with valid JSON only."
        prompt = f"""
Extract up to 4 useful evidence items from this page for the user's task.

Return JSON only with this exact shape:
{{
  "evidence_items": [
    {{
      "claim": "short factual claim including years/model names when present",
      "relevance_score": 0.0
    }}
  ]
}}

Rules:
- Claims must be grounded in the page content.
- Prefer current/recent product generations and dated facts.
- Skip speculation.

User task:
{user_input}

Source URL:
{page.source_url}

Page title:
{page.title}

Page content:
{page.content[:4000]}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        items: list[EvidenceItem] = []
        for item in result.get("evidence_items", [])[:4]:
            claim = str(item.get("claim", "")).strip()
            if not claim:
                continue
            try:
                score = max(0.0, min(1.0, float(item.get("relevance_score", 0.5))))
            except (TypeError, ValueError):
                score = 0.5
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=page.source_url,
                    claim=claim,
                    relevance_score=round(score, 2),
                )
            )
        return items

    @staticmethod
    def _snippets_look_specific(items: list[EvidenceItem]) -> bool:
        specific = 0
        for item in items[:6]:
            if _YEAR_OR_MODEL.search(item.claim or ""):
                specific += 1
        return specific >= 2

    @staticmethod
    def _evidence_from_snippets(task_id: int, search_results: list[SearchResultItem]) -> list[EvidenceItem]:
        items: list[EvidenceItem] = []
        seen: set[str] = set()
        for result in search_results:
            snippet = (result.snippet or "").strip()
            if len(snippet) < 40:
                continue
            key = snippet.lower()
            if key in seen:
                continue
            seen.add(key)
            score = max(0.35, min(0.75, 0.7 - (result.rank - 1) * 0.05))
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=result.url,
                    claim=f"{result.title}: {snippet}" if result.title else snippet,
                    relevance_score=round(score, 2),
                )
            )
            if len(items) >= 8:
                break
        return items
