from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient


class SearchQueryPlanner:
    def __init__(self, llm: LLMClient, max_queries: int) -> None:
        self.llm = llm
        self.max_queries = max_queries

    def plan_queries(self, user_input: str, likely_meaning: str, domain: str, search_hint: str) -> list[str]:
        system_prompt = "You write focused web search queries. Respond with valid JSON only."
        prompt = f"""
Generate 2 to {min(self.max_queries, 3)} focused search queries.

Return JSON only with this exact shape:
{{
  "queries": [
    "query 1",
    "query 2"
  ]
}}

Rules:
- Prefer 2 strong queries over many weak ones.
- Avoid ambiguous phrasing.
- Prefer concrete subject names.
- For product catalogs / "list all devices" / history asks, prefer Wikipedia list pages and official product category pages over stock charts, YouTube, or unlock guides.
- Cover the core fact need first; add one complementary angle if useful.
- Queries must be good for web search, not chat prompts.

Original user input: {user_input}
Likely meaning: {likely_meaning}
Domain: {domain}
Search hint: {search_hint or 'none'}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        queries = []
        for item in result.get("queries", [])[: self.max_queries]:
            query = str(item).strip()
            if query and query not in queries:
                queries.append(query)
        if not queries:
            queries.append(f"{likely_meaning} {user_input}".strip())
        return queries[: self.max_queries]
