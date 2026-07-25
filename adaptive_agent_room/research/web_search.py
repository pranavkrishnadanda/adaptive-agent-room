from __future__ import annotations

from urllib.parse import urljoin

import requests

from adaptive_agent_room.models import SearchDebugEvent, SearchResultItem


class WebSearch:
    def __init__(self, base_url: str, max_results_per_query: int, timeout: int = 20) -> None:
        self.base_url = base_url.rstrip("/")
        self.max_results_per_query = max_results_per_query
        self.timeout = timeout

    def search(self, task_id: int, queries: list[str]) -> list[SearchResultItem]:
        results, _ = self.search_with_debug(task_id, queries)
        return results

    def search_with_debug(self, task_id: int, queries: list[str]) -> tuple[list[SearchResultItem], list[SearchDebugEvent]]:
        results: list[SearchResultItem] = []
        debug_events: list[SearchDebugEvent] = []
        if not self.base_url:
            debug_events.append(
                SearchDebugEvent(level="error", stage="web_search", message="SEARXNG_BASE_URL is missing.")
            )
            return results, debug_events

        endpoint = urljoin(f"{self.base_url}/", "search")
        for query_text in queries:
            try:
                response = requests.get(
                    endpoint,
                    params={
                        "q": query_text,
                        "format": "json",
                        "language": "en",
                    },
                    timeout=self.timeout,
                )
                response.raise_for_status()
            except requests.RequestException as exc:
                debug_events.append(
                    SearchDebugEvent(
                        level="error",
                        stage="web_search",
                        message=f"SearXNG request failed for query: {query_text}",
                        details=str(exc),
                    )
                )
                continue

            try:
                payload = response.json()
            except ValueError as exc:
                debug_events.append(
                    SearchDebugEvent(
                        level="error",
                        stage="web_search",
                        message=f"SearXNG response was not JSON for query: {query_text}",
                        details=str(exc),
                    )
                )
                continue

            query_results = payload.get("results", [])
            if not isinstance(query_results, list):
                debug_events.append(
                    SearchDebugEvent(
                        level="error",
                        stage="web_search",
                        message=f"SearXNG JSON response had no result list for query: {query_text}",
                    )
                )
                continue
            if not query_results:
                debug_events.append(
                    SearchDebugEvent(
                        level="warning",
                        stage="web_search",
                        message=f"SearXNG returned an empty result list for query: {query_text}",
                    )
                )

            for index, item in enumerate(query_results[: self.max_results_per_query], start=1):
                url = str(item.get("url", "")).strip()
                if not url:
                    continue
                results.append(
                    SearchResultItem(
                        task_id=task_id,
                        query_text=query_text,
                        title=str(item.get("title", "Untitled")).strip() or "Untitled",
                        url=url,
                        snippet=str(item.get("content", "")).strip(),
                        rank=index,
                    )
                )
        if not results:
            debug_events.append(
                SearchDebugEvent(level="warning", stage="web_search", message="No search results were collected across all queries.")
            )
        return results, debug_events
