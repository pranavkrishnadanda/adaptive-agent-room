# Remaining Layers

This file tracks architecture layers that are part of the product vision but **not built yet**
(or only partially built). The control layer and v2 hybrid latency model are the current foundation.

## Status legend

- `deferred` — intentionally out of scope for the current pass
- `next` — candidate for the next implementation pass
- `blocked` — depends on another deferred item
- `built` — shipped in a recent pass (kept here for orientation)

---

## 0. Hybrid latency room (v2)

| Field | Value |
|---|---|
| Status | `built` |
| Depends on | Control layer |

**What shipped**

- Adaptive `RoomPlan` from mode + complexity
- Round 1 parallel proposals (`asyncio.as_completed` streaming)
- Lean sequential reactive rounds (0–2) with capped speakers
- `stage_timing` WebSocket events + Developer Mode timing panel

**Still open after this**

- Smarter reactive speaker selection (not just first N on the roster)
- Token streaming from OmniRoute
- Further merging of setup LLM calls (mode/context/factory)

---

## 1. Mid-discussion join / leave

| Field | Value |
|---|---|
| Status | `deferred` |
| Depends on | Stable control layer + agent roster events |
| Why deferred | Control layer must decide *whether* a room exists before the room can evolve |

**Acceptance criteria**

- An agent whose `exit_condition` is met stops speaking and is marked left.
- If the discussion shifts topic/phase, the room can spawn 1–2 new temporary agents.
- WebSocket emits `agent_left` / `agent_joined` events.
- User mode shows roster changes without raw debug noise.

---

## 2. Enforce `exit_condition` / `interrupt_rule`

| Field | Value |
|---|---|
| Status | `deferred` |
| Depends on | Join/leave mechanics |
| Why deferred | Today these fields are prompt metadata only |

**Acceptance criteria**

- Runtime evaluates exit/interrupt signals after each event (LLM or heuristic).
- Interrupt rules can reorder who speaks next instead of pure round-robin.
- Agents do not speak after they have exited.

---

## 3. Phase re-detection mid-room

| Field | Value |
|---|---|
| Status | `deferred` |
| Depends on | Control layer + join/leave |
| Why deferred | Current runs assume one phase for the whole task |

**Acceptance criteria**

- After N events or a clear topic shift, re-run phase detection.
- Phase change can trigger roster adjustments.
- Final synthesizer receives the phase timeline, not only the last phase.

---

## 4. Interrupt-driven / non-round-robin speaking

| Field | Value |
|---|---|
| Status | `next` |
| Depends on | Hybrid room (built) |
| Why deferred | v2 uses hybrid defaults; true interrupt ranking is next |

**Acceptance criteria**

- Speaking order is chosen from relevance / interrupt need, not fixed roster prefix.
- Quiet agents can stay silent for a round without looking “stuck.”
- Room still finishes within bounded LLM call limits.

---

## 5. Smarter memory retrieval

| Field | Value |
|---|---|
| Status | `next` |
| Depends on | Control layer memory read-back (done: recent-N) |
| Why deferred | v1 injects recent lessons only |

**Acceptance criteria**

- Retrieve memories by trigger / similarity to the current task, not only recency.
- Low-confidence or irrelevant lessons are filtered out.
- Retrieved lessons visibly influence factory, room, and synthesizer prompts.

---

## 6. Richer clarify UX (multi-turn)

| Field | Value |
|---|---|
| Status | `deferred` |
| Depends on | Frontend redesign + control layer `clarify` mode |
| Why deferred | v1 returns one clarifying question and stops (UI can continue as a new task) |

**Acceptance criteria**

- User can answer the clarification in the same thread.
- Task resumes into `think` or `research` with the clarified intent.
- Ambiguity from research path can also continue as multi-turn.

---

## 7. Epistemic re-check mid-room

| Field | Value |
|---|---|
| Status | `blocked` |
| Depends on | Mid-discussion evolution + research gating |
| Why deferred | Room currently cannot decide “we now need the web” mid-flight |

**Acceptance criteria**

- Agents can request research when an unknown blocks progress.
- System may run a bounded research side-quest, then continue the room.
- Think-mode tasks do not silently become research-first by default.

---

## Built now (for orientation)

- Interaction / epistemic mode detection (`direct` | `clarify` | `think` | `research`)
- Research only on `research` mode
- Variable agent count (1–N)
- Adaptive hybrid discussion (parallel proposals + lean reactive rounds)
- Stage timing telemetry
- Recent memory read-back into factory / room / synthesizer
- Dynamic role generation (not hardcoded Builder/Critic/Reviewer)
- Stitch-based Ethereal Logic UI
