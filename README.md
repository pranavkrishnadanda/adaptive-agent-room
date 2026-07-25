# Dynamic Agent Room

Dynamic Python runtime for a live multi-agent room using:

- OmniRoute as the LLM gateway
- PostgreSQL as an event bus and persistence layer
- SearXNG for open-source web search
- FastAPI + WebSocket backend for live streaming
- React UI for real-time visibility into agent flow
- CLI and web entrypoints

## What It Does

1. Reads a user task from the CLI.
2. Uses an `AmbiguityDetector` to resolve unclear terms before search.
3. Uses a `SearchQueryPlanner` to generate focused SearXNG queries.
4. Searches the web through local SearXNG.
5. Fetches top pages and extracts evidence through the configured LLM gateway.
6. Uses a `ContextAnalyzer` to detect domain, phase, complexity, and risks.
7. Uses an `AgentFactory` to dynamically generate 3 to 5 temporary agents.
8. Runs 3 discussion rounds through a Postgres-backed event bus.
9. Uses a `MemoryObserver` to extract up to 3 reusable lessons.
10. Uses a `Synthesizer` to produce the final answer.
11. Prints ambiguity, queries, sources, evidence, context, agents, discussion summary, memories, and final answer.

The runtime is dynamic because agent roles are generated from task context instead of being hardcoded in Python.

## Project Structure

```text
dynamic-agent-room/
  README.md
  requirements.txt
  .env.example
  app.py                # thin uvicorn entrypoint
  main.py               # thin CLI entrypoint
  adaptive_agent_room/
    api.py
    cli.py
    config.py
    db.py
    models.py
    schema.sql
    llm/
      client.py
    runtime/
      task_runner.py
      websocket_manager.py
    research/
      ambiguity_detector.py
      search_query_planner.py
      web_search.py
      page_fetcher.py
      evidence_extractor.py
    agents/
      context_analyzer.py
      agent_factory.py
      agent_room.py
      memory_observer.py
      synthesizer.py
  frontend/
```

## Requirements

- Python 3.11+
- PostgreSQL running locally
- OmniRoute installed and running locally
- SearXNG running locally

## Setup

1. Create the project virtual environment:

```bash
uv venv --python 3.11
source .venv/bin/activate
uv sync
```

2. Copy the environment file:

```bash
cp .env.example .env
```

For Homebrew PostgreSQL on macOS, the database role is often your macOS username rather than `postgres`.
If needed, set `POSTGRES_USER` in `.env` to your local role name and leave `POSTGRES_PASSWORD` blank if your local setup does not require one.
You can use either `DATABASE_URL` or the individual `POSTGRES_*` fields.

3. Create the PostgreSQL database:

```bash
createdb dynamic_agent_room
```

If you need a one-line PostgreSQL setup command with explicit user details:

```bash
psql -U "$USER" -h localhost -d postgres -c "CREATE DATABASE dynamic_agent_room;"
```

4. Install and start OmniRoute locally:

```bash
npm install -g omniroute
omniroute serve
```

5. Confirm OmniRoute is responding:

```bash
curl http://localhost:20128/v1/models
```

6. Run SearXNG locally with Docker:

```bash
docker run --rm -d \
  --name searxng \
  -p 8080:8080 \
  -e BASE_URL=http://localhost:8080/ \
  searxng/searxng
```

7. Set the base URL in `.env` if needed:

```bash
SEARXNG_BASE_URL=http://localhost:8080
```

8. Test the SearXNG endpoint:

```bash
curl "http://localhost:8080/search?q=apple+mac+history&format=json"
```

9. Set the LLM gateway in `.env` if needed:

```bash
LLM_PROVIDER=omniroute
OMNIROUTE_BASE_URL=http://localhost:20128
OMNIROUTE_MODEL=auto/chat
```

10. Start the FastAPI backend:

```bash
uv run uvicorn app:app --reload --port 8000
```

11. Start the React frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## How To Run

### Backend

```bash
uv sync
uv run uvicorn app:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### CLI

```bash
uv run main.py
```

Then enter a task when prompted.

## Example Run

```text
Enter your task or question: Design an MVP architecture for a local AI note-taking app with offline search.

============ Ambiguity Detection ============
Ambiguity detected: False
Possible meanings: none
Likely meaning: local AI note-taking app with offline search
Confidence: 0.91
Should ask user: False
Search hint: note-taking software architecture and offline search

============ Search Queries ============
- local AI note-taking app offline search architecture
- offline-first note taking semantic search architecture

============ Top Sources ============
- Example Source | https://example.com/notes-architecture

============ Evidence Items ============
- Offline-first search systems usually separate metadata storage from full-text or semantic indexes. | source: https://example.com/notes-architecture | relevance: 0.88

============ Detected Context ============
Phase: architecture
Domain: ai note-taking application
Complexity: medium
Risks: offline indexing quality, data privacy, local resource limits

============ Created Agents ============
- Blueprint | System Architect | Define the core architecture and component boundaries.
- Shield | Security Reviewer | Identify privacy and local data handling risks.
- Pipeline | Data Engineer | Define ingestion, storage, and retrieval flow.

============ Discussion Summary ============
Round 1 | Blueprint (System Architect) | proposal: Start with a CLI and modular services around ingestion, indexing, and search.
Round 1 | Shield (Security Reviewer) | challenge: Avoid storing raw embeddings or notes without a local encryption plan.
Round 1 | Pipeline (Data Engineer) | proposal: Use SQLite for metadata and a local vector index for semantic retrieval.
...

============ Saved Memories ============
- heuristic | Start with modular local storage boundaries before optimizing the retrieval stack. | trigger: early architecture design | confidence: 0.82

============ Final Answer ============
Start with a simple modular architecture...
```

## Database Schema

The app creates these tables from `schema.sql` on startup:

- `tasks`
- `research_queries`
- `research_results`
- `fetched_pages`
- `evidence_items`
- `agent_events`
- `agent_memory`
- `agents`

## Notes

- The event bus is implemented by writing and reading events from PostgreSQL.
- Web research happens before context analysis and agent creation.
- Agents receive evidence items and are instructed to separate evidence-backed facts, assumptions, and unknowns.
- WebSocket events stream these message types live: `ambiguity_detection`, `search_query`, `search_result`, `evidence_item`, `context_detected`, `agent_created`, `agent_event`, `memory_saved`, `final_answer`, and `error`.
- Search debugging is surfaced when SearXNG is missing, unreachable, non-JSON, empty, when page fetches fail, or when evidence extraction fails.
- The runtime uses a provider abstraction, with OmniRoute as the default production path.
- Guardrails are configurable in `.env`.
- If the active model returns invalid JSON, the run fails fast so prompt tuning or model changes are easy.
- `requirements.txt` is kept for compatibility, but the recommended workflow is `uv` via `pyproject.toml`.
- On Homebrew PostgreSQL, `psql` may default to a database named after your user. If that database does not exist, connect explicitly with `-d postgres`.
