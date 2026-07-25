# Google Stitch UI Prompt

Copy everything below the line into Google Stitch to generate user-facing screens.
After screens are generated, share them back so the React frontend can be rebuilt against them.

---

## Product

**Dynamic Agent Room** — a thinking-first workspace where temporary specialist agents are created for the user’s task, discuss live, and a final answer is synthesized. Research is optional, not default. Roles are generated from context (not fixed Builder/Critic/Reviewer).

Brand name: **Dynamic Agent Room** (hero-level, not a tiny nav label).

## Design direction

- Calm, modern product UI with a clear visual atmosphere (subtle depth, soft gradients or textured light — not flat gray).
- Expressive typography (not Inter/Roboto/Arial/system defaults).
- One composition per primary screen; first viewport is not a dashboard.
- Avoid: purple-on-white / indigo glow themes; warm cream + terracotta serif; dense newspaper/broadsheet layouts; dark-mode neon glow; emoji decoration; pill clusters; stat strips.
- Cards only when they contain a real interaction; no cards in the hero.
- Desktop and mobile variants for each screen.
- User mode is primary. Developer mode is secondary and visually quieter.

## Screens to generate

### 1) Home / Ask

Purpose: invite the user to ask something.

Layout:

- Full-bleed atmospheric background as the dominant visual plane.
- Brand name as the strongest text signal.
- One short supporting sentence: “A temporary room of specialists for your task — thinking first, research only when needed.”
- One primary input (multiline friendly) + one primary CTA (“Open the room” / “Ask”).
- No stats, no schedules, no source lists, no agent roster on this screen.
- Optional tiny text link: “Developer mode” (not a prominent control).

### 2) Room live (thinking)

Purpose: make the conversation feel alive when the system chose **think** mode (no web search).

Show:

- Soft status chip/line: “Thinking together” (not “Searching…”).
- Agents appear as named speakers with short role titles (e.g. “Maya · Product Thinker”).
- Conversation as a natural timeline / message stream (bubbles or spoken turns), not a table.
- Agents can look “listening” vs “speaking” with subtle motion (2–3 intentional motions max).
- No raw JSON, no debug panels, no forced research sidebar.

### 3) Room live (research when needed)

Purpose: same room feel, but when research ran.

Show:

- Status: “Checking sources, then discussing.”
- Collapsible “Sources used” section — only present when research happened; collapsed by default.
- After sources, the same human conversation timeline as screen 2.
- Sources should feel light and secondary, never the main stage.

### 4) Answer

Purpose: deliver the synthesized result.

Show:

- Clear final answer as the main content.
- Soft “Lessons remembered” notice (1–3 short lessons), not a database dump.
- Secondary actions: “Ask a follow-up”, “New question”.
- If the path was direct/clarify, show a simple reply without inventing fake agents.

### 5) Clarification

Purpose: ask one precise question when intent is unclear.

Show:

- Brand remains visible but quieter than on home.
- One clarifying question.
- Reply input + continue CTA.
- No agent roster yet.

### 6) Developer mode (secondary)

Purpose: power users inspect internals without poisoning user mode.

Show:

- Toggle from a discreet control.
- Panels for: interaction mode JSON, ambiguity, queries, sources, evidence, context, raw websocket events.
- Visually distinct from the user conversation — denser, monospace-friendly, but still readable.
- Must not be the default look of the product.

## Motion notes for Stitch

Include light intentional motion:

1. Status line fade/slide when mode is chosen.
2. New agent turn arrives with a short soft entrance.
3. Final answer resolves with a calm reveal (not flashy confetti).

## Component inventory to output

For each screen, also list reusable components:

- Brand mark / wordmark
- Ask input + CTA
- Mode status line
- Agent turn / message
- Agent listening/speaking indicator
- Collapsible sources
- Final answer block
- Memory notice
- Developer panel stack

## Output request

Generate high-fidelity desktop and mobile mockups for screens 1–6, plus a short style tile (colors, type, spacing). Prefer a cohesive series that could be implemented in React without redesigning from scratch.
