# Dynamic Agent Room

A thinking-first multi-agent runtime that creates a **temporary specialist room** for the user’s task — not a fixed pipeline of hardcoded agents.

Roles are generated from context. Web research is optional. Useful lessons are stored as reusable memory.

## What this product is

Most agent demos are:

- static agents (Builder, Critic, Reviewer forever)
- fixed flow
- search on every request

This system aims to be:

- **dynamic roles** — generated for the current domain and phase
- **evolving workflow** — mode decides how heavy the run should be
- **persistent learning** — lessons, not raw chat dumps
- **human-like routing** — think first; research only when needed

## Core principle

Agents should not be hardcoded. A Product Thinker, Security Reviewer, or Test Engineer may appear when the phase calls for them — but those names come from context, not from a permanent roster in Python.

## Core workflow

```text
User input
  -> Interaction / epistemic mode detection
       |-- direct   -> short answer (no room, no search)
       |-- clarify  -> one clarifying question (stop)
       |-- think    -> memory -> context -> agent factory -> room -> memory write -> answer
       |-- research -> ambiguity -> SearXNG evidence -> memory -> context -> factory -> room -> answer
```

### Interaction modes

| Mode | When | What happens |
|---|---|---|
| `direct` | Greeting / trivial / no deliberation needed | One friendly reply |
| `clarify` | Too ambiguous to proceed usefully | One precise question |
| `think` | Planning, design, tradeoffs, coding help | Agent room **without** web search |
| `research` | Needs facts, freshness, or external evidence | Ambiguity check → SearXNG → evidence → room |

### After a room opens

1. Load recent reusable memories.
2. Detect domain, SDLC-like phase, complexity, and risks.
3. Create **1–N temporary agents** (count follows mode + complexity).
4. Agents discuss through a Postgres-backed event bus.
5. Memory observer stores generalizable lessons.
6. Synthesizer produces the final answer from the discussion.

Phases used today: `idea`, `requirements`, `clarification`, `system_design`, `implementation`, `testing`, `deployment`, `maintenance`.

## Built now vs later

**Built in this control-layer pass**

- Interaction mode gate before research
- Research only on `research` mode
- Variable agent count
- Recent memory read-back into factory / room / synthesizer
- FastAPI + WebSocket streaming
- React UI with user mode + developer mode
- OmniRoute LLM gateway + optional SearXNG

**Not built yet** (tracked deliberately)

See [docs/REMAINING_LAYERS.md](docs/REMAINING_LAYERS.md) for:

- mid-discussion join / leave
- enforcing exit / interrupt rules
- phase re-detection mid-room
- interrupt-driven speaking order
- smarter memory retrieval
- multi-turn clarification
- mid-room “now we need research” re-checks

## Platform

- FastAPI backend
- WebSocket streaming
- PostgreSQL event / memory store
- SearXNG for optional research
- React frontend (user + developer modes)
- OmniRoute as the LLM gateway (**not Ollama**)

## Project structure

```text
dynamic-agent-room/
  README.md
  docs/
    REMAINING_LAYERS.md
    stitch-ui-prompt.md
  app.py
  main.py
  adaptive_agent_room/
    api.py
    cli.py
    config.py
    db.py
    models.py
    schema.sql
    llm/
    runtime/
      task_runner.py
      websocket_manager.py
    research/
    agents/
      interaction_mode.py   # control layer
      context_analyzer.py
      agent_factory.py
      agent_room.py
      memory_observer.py
      synthesizer.py
  frontend/
```

## Setup

### Requirements

- Python 3.11+
- PostgreSQL
- OmniRoute running locally
- SearXNG running locally (only required for `research` mode)

### Install

```bash
uv venv --python 3.11
source .venv/bin/activate
uv sync
cp .env.example .env
```

For Homebrew PostgreSQL on macOS, `POSTGRES_USER` is often your macOS username. You can use `DATABASE_URL` or the individual `POSTGRES_*` fields.

### Database

```bash
createdb dynamic_agent_room
# or:
psql -U "$USER" -h localhost -d postgres -c "CREATE DATABASE dynamic_agent_room;"
```

### OmniRoute

```bash
npm install -g omniroute
omniroute serve
curl http://localhost:20128/v1/models
```

### SearXNG (optional until a research task runs)

```bash
docker run --rm -d \
  --name searxng \
  -p 8080:8080 \
  -e BASE_URL=http://localhost:8080/ \
  searxng/searxng
```

### Run

Backend:

```bash
uv run uvicorn app:app --reload --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

CLI:

```bash
uv run main.py
```

## Example behaviors

- `"hi"` → `direct` reply, no agents, no search
- `"Help me think through MVP scope for a notes app"` → `think` room, no SearXNG
- `"What did Apple announce this week about Mac?"` → `research` then room
- Vague one-word product asks → `clarify`

## WebSocket event types

Live stream includes: `interaction_mode`, `clarification`, `ambiguity_detection`, `search_query`, `search_result`, `evidence_item`, `context_detected`, `agent_created`, `agent_event`, `memory_saved`, `final_answer`, `error`.

Research-related events only appear on the `research` path.

## Database tables

Created from `schema.sql` on startup:

- `tasks`
- `research_queries`
- `research_results`
- `fetched_pages`
- `evidence_items`
- `agent_events`
- `agent_memory`
- `agents`

## UI redesign note

The current React UI is functional but still developer-leaning.
A Google Stitch prompt for a user-friendly redesign lives at [docs/stitch-ui-prompt.md](docs/stitch-ui-prompt.md).
Implement the polished frontend after those screens are generated.

## Notes

- The event bus is PostgreSQL: agents write/read `agent_events`.
- Guardrails (`MAX_AGENTS`, `MAX_ROUNDS`, etc.) are configurable in `.env`.
- Invalid LLM JSON fails fast to make prompt/model issues obvious.
- `requirements.txt` remains for compatibility; preferred workflow is `uv` via `pyproject.toml`.
