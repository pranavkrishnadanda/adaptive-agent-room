from __future__ import annotations

from ambiguity_detector import AmbiguityDetector
from db import Database
from evidence_extractor import EvidenceExtractor
from models import AmbiguityAssessment, AppConfig, EvidenceItem, FetchedPage, SearchResultItem
from page_fetcher import PageFetcher
from search_query_planner import SearchQueryPlanner
from web_search import WebSearch


class ResearchAgent:
    def __init__(
        self,
        db: Database,
        ambiguity_detector: AmbiguityDetector,
        query_planner: SearchQueryPlanner,
        web_search: WebSearch,
        page_fetcher: PageFetcher,
        evidence_extractor: EvidenceExtractor,
        config: AppConfig,
    ) -> None:
        self.db = db
        self.ambiguity_detector = ambiguity_detector
        self.query_planner = query_planner
        self.web_search = web_search
        self.page_fetcher = page_fetcher
        self.evidence_extractor = evidence_extractor
        self.config = config

    def run(self, task_id: int, user_input: str) -> tuple[AmbiguityAssessment, list[str], list[SearchResultItem], list[FetchedPage], list[EvidenceItem]]:
        ambiguity = self.ambiguity_detector.analyze(user_input)
        domain_hint = ambiguity.likely_meaning
        queries = self.query_planner.plan_queries(
            user_input=user_input,
            likely_meaning=ambiguity.likely_meaning,
            domain=domain_hint,
            search_hint=ambiguity.search_hint,
        )[: self.config.max_queries]

        self.db.save_research_queries(task_id, queries)
        results = self.web_search.search(task_id, queries)
        self.db.save_search_results(results)

        pages = self.page_fetcher.fetch(task_id, results)
        self.db.save_fetched_pages(pages)

        evidence_items = self.evidence_extractor.extract(task_id, user_input, pages)
        self.db.save_evidence_items(evidence_items)

        return ambiguity, queries, results, pages, evidence_items
