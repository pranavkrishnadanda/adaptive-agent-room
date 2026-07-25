from __future__ import annotations

from adaptive_agent_room.models import SearchDebugEvent, SearchResultItem


class WebSearch:
    """Open web search via DuckDuckGo (`ddgs`). No API key or local search service required."""

    def __init__(self, max_results_per_query: int, timeout: int = 20) -> None:
        self.max_results_per_query = max_results_per_query
        self.timeout = timeout

    def search(self, task_id: int, queries: list[str]) -> list[SearchResultItem]:
        results, _ = self.search_with_debug(task_id, queries)
        return results

    def search_with_debug(
        self, task_id: int, queries: list[str]
    ) -> tuple[list[SearchResultItem], list[SearchDebugEvent]]:
        debug_events: list[SearchDebugEvent] = []
        unique_queries = [q.strip() for q in queries if q and q.strip()]
        if not unique_queries:
            debug_events.append(
                SearchDebugEvent(level="error", stage="web_search", message="No search queries were provided.")
            )
            return [], debug_events

        results, search_debug = self._search_duckduckgo(task_id, unique_queries)
        debug_events.extend(search_debug)
        results = self._dedupe_results(results)

        if not results:
            debug_events.append(
                SearchDebugEvent(
                    level="error",
                    stage="web_search",
                    message="Web search returned no results.",
                    details="DuckDuckGo (`ddgs`) found nothing for these queries. Try rephrasing.",
                )
            )
        return results, debug_events

    def _search_duckduckgo(
        self, task_id: int, queries: list[str]
    ) -> tuple[list[SearchResultItem], list[SearchDebugEvent]]:
        results: list[SearchResultItem] = []
        debug_events: list[SearchDebugEvent] = []
        try:
            from ddgs import DDGS
        except ImportError:
            debug_events.append(
                SearchDebugEvent(
                    level="error",
                    stage="web_search",
                    message="Web search unavailable (install `ddgs`).",
                )
            )
            return results, debug_events

        try:
            with DDGS(timeout=self.timeout) as ddgs:
                for query_text in queries:
                    raw_results: list[dict] = []
                    last_error: Exception | None = None
                    for backend in ("auto", "html", "lite"):
                        try:
                            raw_results = list(
                                ddgs.text(
                                    query_text,
                                    max_results=self.max_results_per_query,
                                    backend=backend,
                                )
                            )
                            if raw_results:
                                break
                        except Exception as exc:
                            last_error = exc
                            continue

                    if not raw_results:
                        debug_events.append(
                            SearchDebugEvent(
                                level="warning",
                                stage="web_search",
                                message=f"No results for: {query_text}",
                                details=str(last_error) if last_error else "",
                            )
                        )
                        continue

                    for index, item in enumerate(raw_results[: self.max_results_per_query], start=1):
                        url = str(item.get("href") or item.get("link") or "").strip()
                        if not url:
                            continue
                        results.append(
                            SearchResultItem(
                                task_id=task_id,
                                query_text=query_text,
                                title=str(item.get("title", "Untitled")).strip() or "Untitled",
                                url=url,
                                snippet=str(item.get("body") or item.get("snippet") or "").strip(),
                                rank=index,
                            )
                        )
        except Exception as exc:
            debug_events.append(
                SearchDebugEvent(
                    level="error",
                    stage="web_search",
                    message="Web search failed.",
                    details=str(exc),
                )
            )

        return results, debug_events

    @staticmethod
    def _dedupe_results(results: list[SearchResultItem]) -> list[SearchResultItem]:
        seen: set[str] = set()
        deduped: list[SearchResultItem] = []
        for item in results:
            key = item.url.rstrip("/").lower()
            if key in seen:
                continue
            seen.add(key)
            deduped.append(item)
        return deduped
