CREATE TABLE IF NOT EXISTS tasks (
    id SERIAL PRIMARY KEY,
    user_input TEXT NOT NULL,
    domain TEXT NOT NULL,
    phase TEXT NOT NULL,
    complexity TEXT NOT NULL,
    session_id INTEGER,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS sessions (
    id SERIAL PRIMARY KEY,
    title TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS session_messages (
    id SERIAL PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    task_id INTEGER REFERENCES tasks(id) ON DELETE SET NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_events (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    round_number INTEGER NOT NULL,
    agent_name TEXT NOT NULL,
    agent_role TEXT NOT NULL,
    event_type TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agent_memory (
    id SERIAL PRIMARY KEY,
    memory_type TEXT NOT NULL,
    context TEXT NOT NULL,
    lesson TEXT NOT NULL,
    trigger TEXT NOT NULL,
    confidence NUMERIC(4, 2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS agents (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    agent_name TEXT NOT NULL,
    agent_role TEXT NOT NULL,
    responsibility TEXT NOT NULL,
    interrupt_rule TEXT NOT NULL,
    exit_condition TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS research_queries (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS research_results (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    query_text TEXT NOT NULL,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    snippet TEXT NOT NULL,
    result_rank INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fetched_pages (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    source_url TEXT NOT NULL,
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS evidence_items (
    id SERIAL PRIMARY KEY,
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    source_url TEXT NOT NULL,
    claim TEXT NOT NULL,
    relevance_score NUMERIC(4, 2) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

-- Migrations for existing databases created before sessions existed.
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS session_id INTEGER;

CREATE INDEX IF NOT EXISTS idx_agent_events_task_round
    ON agent_events (task_id, round_number, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_agents_task_id
    ON agents (task_id);

CREATE INDEX IF NOT EXISTS idx_research_queries_task_id
    ON research_queries (task_id);

CREATE INDEX IF NOT EXISTS idx_research_results_task_id
    ON research_results (task_id);

CREATE INDEX IF NOT EXISTS idx_fetched_pages_task_id
    ON fetched_pages (task_id);

CREATE INDEX IF NOT EXISTS idx_evidence_items_task_id
    ON evidence_items (task_id);

CREATE INDEX IF NOT EXISTS idx_session_messages_session_id
    ON session_messages (session_id, created_at ASC, id ASC);

CREATE INDEX IF NOT EXISTS idx_tasks_session_id
    ON tasks (session_id);
