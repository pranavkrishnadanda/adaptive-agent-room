from __future__ import annotations

import re

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.logging_utils import get_logger
from adaptive_agent_room.models import EvidenceItem, FetchedPage, SearchDebugEvent, SearchResultItem


logger = get_logger("evidence")

_PRODUCTISH = re.compile(
    r"\b("
    r"iphone\s?(?:\d{1,2}(?:\s?(?:pro|max|plus|mini|e))?|se(?:\s?\(?\d{4}\))??)|"
    r"ipad\s?(?:pro|air|mini)?(?:\s?\(?\d+(?:st|nd|rd|th)?\s?generation\)?)?|"
    r"macbook(?:\s?(?:air|pro))?|"
    r"imac|mac\s?mini|mac\s?studio|mac\s?pro|"
    r"apple\s?watch(?:\s?series\s?\d+|\s?ultra(?:\s?\d+)?|\s?se)?|"
    r"airpods(?:\s?(?:pro|max))?|"
    r"homepod(?:\s?mini)?|"
    r"apple\s?tv(?:\s?\d+K)?|"
    r"vision\s?pro|"
    r"apple\s?pencil|"
    r"magic\s?(?:keyboard|mouse|trackpad)"
    r")\b",
    re.IGNORECASE,
)
_LIST_INTENT = re.compile(
    r"\b(list|catalog|all|every|complete|history|timeline|devices?|products?|models?)\b",
    re.IGNORECASE,
)
_SECTION_HINTS = (
    "iphone",
    "ipad",
    "macbook",
    "imac",
    "mac mini",
    "mac studio",
    "apple watch",
    "airpods",
    "homepod",
    "apple tv",
    "vision pro",
    "current",
    "smartphones",
    "tablets",
)


class EvidenceExtractor:
    """Build substantive product evidence from pages — not TOC fluff or ancient intros."""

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
        evidence_items: list[EvidenceItem] = []

        # Deterministic product mentions from page text (high signal for catalogs).
        heuristic_items = self._evidence_from_page_products(task_id, pages)
        if heuristic_items:
            evidence_items.extend(heuristic_items)
            debug_events.append(
                SearchDebugEvent(
                    level="warning",
                    stage="evidence_extraction",
                    message="Extracted product names directly from page text.",
                    details=f"Added {len(heuristic_items)} product mentions.",
                )
            )

        needs_llm = (
            len(evidence_items) < 8
            or bool(_LIST_INTENT.search(user_input or ""))
        )
        if needs_llm:
            page_items = self._extract_from_top_pages(task_id, user_input, pages)
            if page_items:
                debug_events.append(
                    SearchDebugEvent(
                        level="warning",
                        stage="evidence_extraction",
                        message="Ran LLM evidence pass over targeted page sections.",
                        details=f"Added {len(page_items)} page-backed claims.",
                    )
                )
                evidence_items.extend(page_items)

        # Snippets only as weak backup if still thin.
        if len(evidence_items) < 4 and search_results:
            snippet_items = self._evidence_from_snippets(task_id, search_results)
            if snippet_items:
                evidence_items.extend(snippet_items)

        evidence_items = self._dedupe_claims(evidence_items)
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
        return evidence_items[:20], debug_events

    def _extract_from_top_pages(
        self, task_id: int, user_input: str, pages: list[FetchedPage]
    ) -> list[EvidenceItem]:
        ok_pages = [page for page in pages if page.status == "ok" and page.content]
        ok_pages.sort(key=lambda page: self._page_priority(page.source_url), reverse=True)
        ok_pages = ok_pages[:3]
        if not ok_pages:
            return []

        combined_parts = []
        for page in ok_pages:
            excerpt = self._smart_excerpt(page.content, max_chars=3500)
            combined_parts.append(f"Source: {page.source_url}\nTitle: {page.title}\n{excerpt}")
        combined = "\n\n".join(combined_parts)

        system_prompt = (
            "You extract concrete CURRENT product facts from web pages. "
            "Respond with valid JSON only."
        )
        prompt = f"""
Extract up to 12 concrete evidence items for the user's task.

Return JSON only:
{{
  "evidence_items": [
    {{
      "claim": "Category: product names (include generations/chips/years when present)",
      "source_url": "url the claim came from",
      "relevance_score": 0.0
    }}
  ]
}}

Rules:
- Prefer CURRENT / recently sold product families: iPhone, iPad, Mac, Watch, AirPods, Vision, TV, Home.
- Group related models in one claim when possible (e.g. "iPhone: iPhone 16, iPhone 16 Pro, iPhone 16 Pro Max").
- Do NOT list only Apple I / Apple II / Lisa unless the user asked for vintage history.
- Do NOT invent model numbers that are not in the excerpts.
- Do NOT write process advice ("consult Apple.com").

User task:
{user_input}

Excerpts:
{combined[:9000]}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        items: list[EvidenceItem] = []
        allowed_urls = {page.source_url for page in ok_pages}
        for item in result.get("evidence_items", [])[:12]:
            claim = str(item.get("claim", "")).strip()
            if not claim or self._is_process_advice(claim) or self._is_vintage_only(claim):
                continue
            source = str(item.get("source_url", "")).strip() or ok_pages[0].source_url
            if source not in allowed_urls:
                source = ok_pages[0].source_url
            try:
                score = max(0.0, min(1.0, float(item.get("relevance_score", 0.75))))
            except (TypeError, ValueError):
                score = 0.75
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=source,
                    claim=claim,
                    relevance_score=round(score, 2),
                )
            )
        return items

    @classmethod
    def _smart_excerpt(cls, content: str, max_chars: int = 3500) -> str:
        text = re.sub(r"\s+", " ", content or "").strip()
        if len(text) <= max_chars:
            return text

        # Prefer windows that mention modern product families.
        window = 1200
        step = 600
        scored: list[tuple[int, int, str]] = []
        for start in range(0, max(1, len(text) - window + 1), step):
            chunk = text[start : start + window]
            lowered = chunk.lower()
            score = sum(3 for hint in _SECTION_HINTS if hint in lowered)
            score += len(_PRODUCTISH.findall(chunk))
            # Penalize early encyclopedia intros that are mostly vintage.
            if start < 1500 and any(v in lowered for v in ("apple i ", "apple ii", "apple lisa", "macintosh 128k")):
                score -= 5
            scored.append((score, start, chunk))

        scored.sort(key=lambda row: (row[0], -row[1]), reverse=True)
        chosen: list[tuple[int, str]] = []
        used = 0
        seen_starts: set[int] = set()
        for score, start, chunk in scored:
            if score <= 0:
                continue
            # Avoid heavily overlapping windows.
            if any(abs(start - prev) < 500 for prev in seen_starts):
                continue
            chosen.append((start, chunk))
            seen_starts.add(start)
            used += len(chunk)
            if used >= max_chars or len(chosen) >= 4:
                break

        if not chosen:
            # Fall back to middle/late page rather than ancient intro.
            mid = max(0, len(text) // 4)
            return text[mid : mid + max_chars]

        chosen.sort(key=lambda row: row[0])
        return " … ".join(chunk for _, chunk in chosen)[:max_chars]

    @classmethod
    def _evidence_from_page_products(cls, task_id: int, pages: list[FetchedPage]) -> list[EvidenceItem]:
        counts: dict[str, tuple[int, str]] = {}
        for page in pages:
            if page.status != "ok" or not page.content:
                continue
            # Search the full page for product tokens, not just the intro.
            for match in _PRODUCTISH.finditer(page.content):
                name = re.sub(r"\s+", " ", match.group(0)).strip()
                key = name.lower()
                # Skip ultra-generic lone family words without specificity when possible.
                if key in {"ipad", "macbook", "airpods", "imac"}:
                    continue
                prev = counts.get(key)
                if prev:
                    counts[key] = (prev[0] + 1, prev[1])
                else:
                    counts[key] = (1, page.source_url)

        # Keep frequent / distinctive names.
        ranked = sorted(counts.items(), key=lambda row: row[1][0], reverse=True)
        items: list[EvidenceItem] = []
        for key, (count, url) in ranked[:24]:
            # Restore a readable label from first match casing via key.
            label = key.title().replace("Iphone", "iPhone").replace("Ipad", "iPad")
            label = label.replace("Macbook", "MacBook").replace("Imac", "iMac")
            label = label.replace("Airpods", "AirPods").replace("Homepod", "HomePod")
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=url,
                    claim=f"Product mentioned on page: {label}",
                    relevance_score=round(min(0.9, 0.55 + min(count, 6) * 0.05), 2),
                )
            )
        return items

    @staticmethod
    def _page_priority(url: str) -> int:
        host = (url or "").lower()
        if "everymac.com" in host and "current" in host:
            return 60
        if "list_of_iphone" in host:
            return 58
        if "list_of_apple_products" in host:
            return 55
        if "/shop/buy-iphone" in host or "/iphone/" in host:
            return 52
        if "/ipad/" in host or "/mac/" in host or "/watch/" in host:
            return 50
        if "everymac.com" in host:
            return 48
        if "blakespot.com" in host:
            return 45
        if "wikipedia.org" in host:
            return 40
        if "apple.com" == host.replace("https://", "").replace("http://", "").split("/")[0]:
            return 15  # bare homepage is weak for catalogs
        if "apple.com" in host:
            return 35
        if "marketwatch.com" in host or "pinterest.com" in host:
            return 0
        return 5

    @staticmethod
    def _is_process_advice(claim: str) -> bool:
        lowered = claim.lower()
        bad = (
            "consult",
            "check the official",
            "visit apple.com",
            "cross-reference",
            "reliable sources",
            "reputable sources",
        )
        return any(token in lowered for token in bad)

    @staticmethod
    def _is_vintage_only(claim: str) -> bool:
        lowered = claim.lower().strip()
        vintage = {"apple i", "apple ii", "apple iii", "apple lisa", "macintosh 128k", "macintosh performa"}
        # Reject claims that are only vintage names with no modern products.
        if any(v == lowered or lowered.startswith(v + " ") for v in vintage):
            return True
        if any(v in lowered for v in vintage) and not _PRODUCTISH.search(claim):
            return True
        return False

    @staticmethod
    def _dedupe_claims(items: list[EvidenceItem]) -> list[EvidenceItem]:
        seen: set[str] = set()
        out: list[EvidenceItem] = []
        for item in items:
            key = re.sub(r"\s+", " ", (item.claim or "").lower()).strip()
            if not key or key in seen:
                continue
            seen.add(key)
            out.append(item)
        return out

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
            score = max(0.35, min(0.7, 0.65 - (result.rank - 1) * 0.05))
            items.append(
                EvidenceItem(
                    task_id=task_id,
                    source_url=result.url,
                    claim=f"{result.title}: {snippet}" if result.title else snippet,
                    relevance_score=round(score, 2),
                )
            )
            if len(items) >= 6:
                break
        return items
