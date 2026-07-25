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
       |-- research -> ambiguity -> web search evidence -> memory -> context -> factory -> room -> answer
```

### Interaction modes

| Mode | When | What happens |
|---|---|---|
| `direct` | Greeting / trivial / no deliberation needed | One friendly reply |
| `clarify` | Too ambiguous to proceed usefully | One precise question |
| `think` | Planning, design, tradeoffs, coding help | Agent room **without** web search |
| `research` | Needs facts, freshness, or external evidence | Ambiguity check → web search → evidence → room |

### After a room opens

1. Load recent reusable memories.
2. Detect domain, SDLC-like phase, complexity, and risks.
3. Build an adaptive **room plan** (agent count + proposal/reactive rounds).
4. Create **1–N temporary agents** from that plan.
5. Hybrid discussion over a Postgres-backed event bus:
   - Round 1: agents propose **in parallel** (streamed as each finishes)
   - Later rounds (if needed): a lean set of agents react **sequentially**
6. Memory observer stores generalizable lessons.
7. Synthesizer produces the final answer from the discussion.

Complexity drives depth: low work often stops after the proposal round; medium/high may add one or two reactive rounds. Research remains optional and does not force a deep room by itself.

Phases used today: `idea`, `requirements`, `clarification`, `system_design`, `implementation`, `testing`, `deployment`, `maintenance`.

## Built now vs later

**Built now**

- Interaction mode gate before research
- Research only on `research` mode
- Adaptive room plan (hybrid parallel proposals + lean reactive rounds)
- Stage timing telemetry in developer mode
- Variable agent count
- Recent memory read-back into factory / room / synthesizer
- FastAPI + WebSocket streaming
- React UI with user mode + developer mode (Stitch Ethereal Logic)
- OmniRoute LLM gateway + DuckDuckGo web search (`ddgs`, no API key)

**Not built yet** (tracked deliberately)

See [docs/REMAINING_LAYERS.md](docs/REMAINING_LAYERS.md) for:

- mid-discussion join / leave
- enforcing exit / interrupt rules
- phase re-detection mid-room
- interrupt-driven speaking order (beyond hybrid defaults)
- smarter memory retrieval
- multi-turn clarification
- mid-room “now we need research” re-checks
- token streaming from OmniRoute

## Platform

- FastAPI backend
- WebSocket streaming
- PostgreSQL event / memory store
- DuckDuckGo web search for research mode (`ddgs`)
- PostgreSQL durable sessions + optional Valkey hot cache
- React frontend (user + developer modes)
- OpenAI-compatible LLM providers (Groq recommended for speed)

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
- Network access for DuckDuckGo search (`ddgs`) on `research` mode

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

### LLM provider (pick one)

The backend speaks **OpenAI-compatible** chat APIs. For speed on free tiers, use **Groq** or **Cerebras**.

| Provider | Free tier feel | Get a key |
|---|---|---|
| `groq` | Usually fastest for chat/agents | https://console.groq.com |
| `cerebras` | Extremely high tokens/sec | https://cloud.cerebras.ai |
| `gemini` | Strong free model (Flash) | https://aistudio.google.com |
| `nvidia` | NVIDIA NIM catalog | https://build.nvidia.com |
| `openrouter` | Many models, some free | https://openrouter.ai |
| `huggingface` | HF Inference Router | https://huggingface.co/settings/tokens |
| `omniroute` | Local gateway | `omniroute serve` |

```bash
# .env — fastest common setup
LLM_PROVIDER=groq
LLM_API_KEY=gsk_...
# optional: LLM_MODEL=llama-3.3-70b-versatile
```

OmniRoute still works:

```bash
LLM_PROVIDER=omniroute
OMNIROUTE_BASE_URL=http://localhost:20128
OMNIROUTE_MODEL=auto/best-fast
```

### Chat sessions + Valkey

Multi-turn chat is durable in **PostgreSQL** (`sessions`, `session_messages`).  
**Valkey** (open-source Redis-compatible) is an optional hot cache for the active transcript.

```bash
docker run -d --name valkey -p 6379:6379 valkey/valkey:8
# .env
VALKEY_URL=redis://localhost:6379/0
```

API:

- `POST /sessions` → create a chat session
- `POST /sessions/{id}/messages` `{ "user_input": "..." }` → enqueue a turn
- `GET /sessions/{id}/messages` → transcript (Valkey hit, Postgres fallback)
- `POST /tasks` still works for CLI/dev and also creates a session

If Valkey is down, chat continues with Postgres only.

DynamoDB is not used (not open source).

### Web research

Research mode uses DuckDuckGo through the open `ddgs` package — no API key and no local search container.

When a site blocks page fetches, the room keeps the search snippets as evidence instead of spamming fetch errors.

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
- `"Help me think through MVP scope for a notes app"` → `think` room, no web search
- `"What did Apple announce this week about Mac?"` → `research` then room
- Vague one-word product asks → `clarify`

## WebSocket event types

Live stream includes: `interaction_mode`, `room_plan`, `stage_timing`, `clarification`, `ambiguity_detection`, `search_query`, `search_result`, `evidence_item`, `context_detected`, `agent_created`, `agent_event`, `memory_saved`, `final_answer`, `error`.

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
