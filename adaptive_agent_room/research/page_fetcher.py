from __future__ import annotations

import html
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

from adaptive_agent_room.models import FetchedPage, SearchDebugEvent, SearchResultItem


class PageFetcher:
    def __init__(self, max_pages_to_fetch: int, timeout: int = 10) -> None:
        self.max_pages_to_fetch = max_pages_to_fetch
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }

    def fetch(self, task_id: int, results: list[SearchResultItem]) -> list[FetchedPage]:
        pages, _ = self.fetch_with_debug(task_id, results)
        return pages

    def fetch_with_debug(
        self, task_id: int, results: list[SearchResultItem]
    ) -> tuple[list[FetchedPage], list[SearchDebugEvent]]:
        debug_events: list[SearchDebugEvent] = []
        candidates: list[SearchResultItem] = []
        seen_urls: set[str] = set()
        ranked = sorted(results, key=self._result_priority, reverse=True)
        for item in ranked:
            if item.url in seen_urls:
                continue
            seen_urls.add(item.url)
            candidates.append(item)
            if len(candidates) >= self.max_pages_to_fetch:
                break

        if not candidates:
            return [], debug_events

        pages_by_url: dict[str, FetchedPage] = {}
        failed_urls: list[str] = []

        with ThreadPoolExecutor(max_workers=min(4, len(candidates))) as pool:
            futures = {
                pool.submit(self._fetch_one, task_id, item): item for item in candidates
            }
            for future in as_completed(futures):
                item = futures[future]
                page = future.result()
                pages_by_url[item.url] = page
                if page.status == "error":
                    failed_urls.append(item.url)

        # Preserve search-rank order.
        pages = [pages_by_url[item.url] for item in candidates if item.url in pages_by_url]

        ok_count = sum(1 for page in pages if page.status in {"ok", "snippet"} and page.content)
        if failed_urls and ok_count == 0:
            debug_events.append(
                SearchDebugEvent(
                    level="error",
                    stage="page_fetch",
                    message="Could not open any source pages.",
                    details=f"{len(failed_urls)} URL(s) failed; relying on search snippets only.",
                )
            )
        elif failed_urls:
            debug_events.append(
                SearchDebugEvent(
                    level="warning",
                    stage="page_fetch",
                    message=f"Skipped {len(failed_urls)} blocked or unreachable page(s).",
                    details="Using search snippets and the pages that did open.",
                )
            )

        return pages, debug_events

    def _fetch_one(self, task_id: int, item: SearchResultItem) -> FetchedPage:
        try:
            response = requests.get(item.url, timeout=self.timeout, headers=self.headers)
            response.raise_for_status()
            content = self._extract_text(response.text)
            status = "ok" if content else "empty"
        except requests.RequestException as exc:
            snippet = (item.snippet or "").strip()
            if len(snippet) >= 40:
                return FetchedPage(
                    task_id=task_id,
                    source_url=item.url,
                    title=item.title,
                    content=snippet[:12000],
                    status="snippet",
                )
            return FetchedPage(
                task_id=task_id,
                source_url=item.url,
                title=item.title,
                content=f"Fetch failed: {exc}",
                status="error",
            )

        if status == "empty":
            snippet = (item.snippet or "").strip()
            if len(snippet) >= 40:
                content = snippet
                status = "snippet"

        return FetchedPage(
            task_id=task_id,
            source_url=item.url,
            title=item.title,
            content=content[:12000],
            status=status,
        )

    @staticmethod
    def _result_priority(item: SearchResultItem) -> tuple[int, int]:
        host = (item.url or "").lower()
        title = (item.title or "").lower()
        path = host
        boost = 0
        # Prefer encyclopedia / list pages and deep product URLs over homepages and junk.
        if "wikipedia.org" in host and "list_of_" in path:
            boost = 18
        elif "wikipedia.org" in host:
            boost = 12
        elif any(
            junk in host
            for junk in ("youtube.com", "youtu.be", "pinterest.com", "marketwatch.com", "icloud.com", "twrp.me")
        ):
            boost = -5
        elif "list of" in title and any(noise in title for noise in ("mediatek", "qualcomm", "unlock")):
            boost = -8
        elif any(part in path for part in ("/shop/", "/smartphones", "/mobile/", "/products", "/buy-")):
            boost = 10
        elif path.rstrip("/").count("/") <= 2 and path.rstrip("/").endswith(
            (".com", ".com/", "www.apple.com", "www.samsung.com")
        ):
            boost = 3  # bare homepage is weak for catalogs
        else:
            boost = 5
        return (boost, -int(item.rank if item.rank is not None else 99))

    @staticmethod
    def _extract_text(raw_html: str) -> str:
        text = re.sub(r"<script.*?</script>", " ", raw_html, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<style.*?</style>", " ", text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
        text = re.sub(r"\s+", " ", text)
        return text.strip()
