from __future__ import annotations

import html
import re

import requests

from adaptive_agent_room.models import FetchedPage, SearchDebugEvent, SearchResultItem


class PageFetcher:
    def __init__(self, max_pages_to_fetch: int, timeout: int = 15) -> None:
        self.max_pages_to_fetch = max_pages_to_fetch
        self.timeout = timeout

    def fetch(self, task_id: int, results: list[SearchResultItem]) -> list[FetchedPage]:
        pages, _ = self.fetch_with_debug(task_id, results)
        return pages

    def fetch_with_debug(self, task_id: int, results: list[SearchResultItem]) -> tuple[list[FetchedPage], list[SearchDebugEvent]]:
        pages: list[FetchedPage] = []
        debug_events: list[SearchDebugEvent] = []
        seen_urls: set[str] = set()

        for item in results:
            if item.url in seen_urls:
                continue
            seen_urls.add(item.url)
            if len(pages) >= self.max_pages_to_fetch:
                break

            try:
                response = requests.get(item.url, timeout=self.timeout, headers={"User-Agent": "dynamic-agent-room/0.1"})
                response.raise_for_status()
                content = self._extract_text(response.text)
                status = "ok" if content else "empty"
            except requests.RequestException as exc:
                content = f"Fetch failed: {exc}"
                status = "error"
                debug_events.append(
                    SearchDebugEvent(
                        level="error",
                        stage="page_fetch",
                        message=f"Page fetch failed for URL: {item.url}",
                        details=str(exc),
                    )
                )

            if status == "empty":
                debug_events.append(
                    SearchDebugEvent(
                        level="warning",
                        stage="page_fetch",
                        message=f"Fetched page had no extractable text: {item.url}",
                    )
                )

            pages.append(
                FetchedPage(
                    task_id=task_id,
                    source_url=item.url,
                    title=item.title,
                    content=content[:12000],
                    status=status,
                )
            )
        return pages, debug_events

    @staticmethod
    def _extract_text(raw_html: str) -> str:
        text = re.sub(r"<script.*?</script>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<style.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
