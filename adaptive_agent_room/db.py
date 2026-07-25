from __future__ import annotations

from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

from adaptive_agent_room.models import (
    AgentEvent,
    AgentSpec,
    AppConfig,
    EvidenceItem,
    FetchedPage,
    MemoryEntry,
    SearchResultItem,
    TaskRecord,
)


class Database:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def connect(self):
        if self.config.database_url:
            return psycopg2.connect(self.config.database_url, cursor_factory=RealDictCursor)

        params = {
            "dbname": self.config.postgres_db,
            "user": self.config.postgres_user,
            "host": self.config.postgres_host,
            "port": self.config.postgres_port,
            "cursor_factory": RealDictCursor,
        }
        if self.config.postgres_password:
            params["password"] = self.config.postgres_password
        return psycopg2.connect(**params)

    def init_schema(self) -> None:
        # Keep schema management simple for the MVP by applying the SQL file at startup.
        schema_path = Path(__file__).with_name("schema.sql")
        schema_sql = schema_path.read_text(encoding="utf-8")
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(schema_sql)
            conn.commit()

    def create_task(
        self,
        user_input: str,
        domain: str,
        phase: str,
        complexity: str,
        session_id: int | None = None,
    ) -> TaskRecord:
        query = """
        INSERT INTO tasks (user_input, domain, phase, complexity, session_id)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id, user_input, domain, phase, complexity, created_at
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (user_input, domain, phase, complexity, session_id))
                row = cur.fetchone()
            conn.commit()
        return TaskRecord(**row)

    def create_task_stub(self, user_input: str, session_id: int | None = None) -> TaskRecord:
        return self.create_task(
            user_input=user_input,
            domain="pending",
            phase="pending",
            complexity="pending",
            session_id=session_id,
        )

    def create_session(self, title: str = "") -> dict:
        query = """
        INSERT INTO sessions (title)
        VALUES (%s)
        RETURNING id, title, created_at, updated_at
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (title or "",))
                row = cur.fetchone()
            conn.commit()
        return dict(row)

    def touch_session(self, session_id: int, title: str | None = None) -> None:
        if title:
            query = "UPDATE sessions SET updated_at = NOW(), title = %s WHERE id = %s"
            params = (title[:120], session_id)
        else:
            query = "UPDATE sessions SET updated_at = NOW() WHERE id = %s"
            params = (session_id,)
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, params)
            conn.commit()

    def session_exists(self, session_id: int) -> bool:
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM sessions WHERE id = %s", (session_id,))
                return cur.fetchone() is not None

    def append_session_message(
        self,
        session_id: int,
        role: str,
        content: str,
        task_id: int | None = None,
    ) -> dict:
        query = """
        INSERT INTO session_messages (session_id, role, content, task_id)
        VALUES (%s, %s, %s, %s)
        RETURNING id, session_id, role, content, task_id, created_at
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (session_id, role, content, task_id))
                row = cur.fetchone()
            conn.commit()
        self.touch_session(session_id)
        return dict(row)

    def get_session_messages(self, session_id: int, limit: int = 40) -> list[dict]:
        query = """
        SELECT id, session_id, role, content, task_id, created_at
        FROM session_messages
        WHERE session_id = %s
        ORDER BY created_at ASC, id ASC
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (session_id,))
                rows = cur.fetchall()
        messages = [dict(row) for row in rows]
        if limit and len(messages) > limit:
            return messages[-limit:]
        return messages

    def update_task_context(self, task_id: int, domain: str, phase: str, complexity: str) -> None:
        query = """
        UPDATE tasks
        SET domain = %s, phase = %s, complexity = %s
        WHERE id = %s
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (domain, phase, complexity, task_id))
            conn.commit()

    def save_agents(self, task_id: int, agents: list[AgentSpec]) -> None:
        query = """
        INSERT INTO agents (task_id, agent_name, agent_role, responsibility, interrupt_rule, exit_condition)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for agent in agents:
                    cur.execute(
                        query,
                        (
                            task_id,
                            agent.agent_name,
                            agent.agent_role,
                            agent.responsibility,
                            agent.interrupt_rule,
                            agent.exit_condition,
                        ),
                    )
            conn.commit()

    def save_event(self, event: AgentEvent) -> None:
        query = """
        INSERT INTO agent_events (task_id, round_number, agent_name, agent_role, event_type, content)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    query,
                    (
                        event.task_id,
                        event.round_number,
                        event.agent_name,
                        event.agent_role,
                        event.event_type,
                        event.content,
                    ),
                )
            conn.commit()

    def get_recent_events(self, task_id: int, limit: int) -> list[dict]:
        query = """
        SELECT task_id, round_number, agent_name, agent_role, event_type, content, created_at
        FROM agent_events
        WHERE task_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (task_id, limit))
                rows = cur.fetchall()
        return list(reversed(rows))

    def save_memories(self, memories: list[MemoryEntry]) -> None:
        if not memories:
            return

        query = """
        INSERT INTO agent_memory (memory_type, context, lesson, trigger, confidence)
        VALUES (%s, %s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for memory in memories:
                    cur.execute(
                        query,
                        (
                            memory.memory_type,
                            memory.context,
                            memory.lesson,
                            memory.trigger,
                            memory.confidence,
                        ),
                    )
            conn.commit()

    def save_research_queries(self, task_id: int, queries: list[str]) -> None:
        if not queries:
            return

        query = """
        INSERT INTO research_queries (task_id, query_text)
        VALUES (%s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for query_text in queries:
                    cur.execute(query, (task_id, query_text))
            conn.commit()

    def save_search_results(self, results: list[SearchResultItem]) -> None:
        if not results:
            return

        query = """
        INSERT INTO research_results (task_id, query_text, title, url, snippet, result_rank)
        VALUES (%s, %s, %s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for item in results:
                    cur.execute(
                        query,
                        (item.task_id, item.query_text, item.title, item.url, item.snippet, item.rank),
                    )
            conn.commit()

    def save_fetched_pages(self, pages: list[FetchedPage]) -> None:
        if not pages:
            return

        query = """
        INSERT INTO fetched_pages (task_id, source_url, title, content, status)
        VALUES (%s, %s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for page in pages:
                    cur.execute(query, (page.task_id, page.source_url, page.title, page.content, page.status))
            conn.commit()

    def save_evidence_items(self, evidence_items: list[EvidenceItem]) -> None:
        if not evidence_items:
            return

        query = """
        INSERT INTO evidence_items (task_id, source_url, claim, relevance_score)
        VALUES (%s, %s, %s, %s)
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                for item in evidence_items:
                    cur.execute(query, (item.task_id, item.source_url, item.claim, item.relevance_score))
            conn.commit()

    def get_all_events(self, task_id: int) -> list[dict]:
        query = """
        SELECT task_id, round_number, agent_name, agent_role, event_type, content, created_at
        FROM agent_events
        WHERE task_id = %s
        ORDER BY round_number ASC, created_at ASC, id ASC
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (task_id,))
                rows = cur.fetchall()
        return rows

    def get_agents(self, task_id: int) -> list[dict]:
        query = """
        SELECT agent_name, agent_role, responsibility, interrupt_rule, exit_condition, created_at
        FROM agents
        WHERE task_id = %s
        ORDER BY id ASC
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (task_id,))
                rows = cur.fetchall()
        return rows

    def get_evidence_items(self, task_id: int, limit: int = 10) -> list[dict]:
        query = """
        SELECT task_id, source_url, claim, relevance_score, created_at
        FROM evidence_items
        WHERE task_id = %s
        ORDER BY relevance_score DESC, id ASC
        LIMIT %s
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (task_id, limit))
                rows = cur.fetchall()
        return rows

    def get_memory_entries(self, limit: int = 20) -> list[dict]:
        query = """
        SELECT memory_type, context, lesson, trigger, confidence, created_at
        FROM agent_memory
        ORDER BY created_at DESC, id DESC
        LIMIT %s
        """
        with self.connect() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (limit,))
                rows = cur.fetchall()
        return rows
