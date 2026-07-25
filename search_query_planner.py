from __future__ import annotations

from ollama_client import OllamaClient


class SearchQueryPlanner:
    def __init__(self, ollama: OllamaClient, max_queries: int) -> None:
        self.ollama = ollama
        self.max_queries = max_queries

    def plan_queries(self, user_input: str, likely_meaning: str, domain: str, search_hint: str) -> list[str]:
        system_prompt = "You write focused web search queries for SearXNG. Respond with valid JSON only."
        prompt = f"""
Generate 3 to {self.max_queries} focused search queries.

Return JSON only with this exact shape:
{{
  "queries": [
    "query 1",
    "query 2"
  ]
}}

Rules:
- Avoid ambiguous phrasing.
- Prefer concrete subject names.
- Cover current facts, historical context, and practical specifics when useful.
- Queries must be good for web search, not chat prompts.

Original user input: {user_input}
Likely meaning: {likely_meaning}
Domain: {domain}
Search hint: {search_hint or 'none'}
""".strip()

        result = self.ollama.generate_json(prompt=prompt, system=system_prompt, temperature=0.1)
        queries = []
        for item in result.get("queries", [])[: self.max_queries]:
            query = str(item).strip()
            if query and query not in queries:
                queries.append(query)
        if not queries:
            queries.append(f"{likely_meaning} {user_input}".strip())
        return queries[: self.max_queries]
