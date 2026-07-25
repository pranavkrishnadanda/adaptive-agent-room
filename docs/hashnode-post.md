# Building a Thinking-First Multi-Agent Room (Not Another Fake Agent Demo)

Most multi-agent demos feel the same.

They start with a fixed cast:

- Builder
- Critic
- Reviewer

Then they run a fixed pipeline, often with web search on every request, and call that “orchestration.”

I wanted something closer to how real collaborative work feels.

So I built **Dynamic Agent Room**.

## The idea

When you ask a question, the system should not always open a research lab.

It should first decide **how** to respond:

| Mode | Meaning |
|---|---|
| `direct` | Greeting / trivial → answer immediately |
| `clarify` | Too ambiguous → ask one precise question |
| `think` | Planning / design / tradeoffs → temporary specialists, **no web search** |
| `research` | Needs facts or freshness → search, then open the room |

That control layer is the difference between a mechanical agent product and something that feels human.

## What makes it different

1. **Roles are generated, not hardcoded**  
   Depending on the task and phase, the room might create a Product Thinker, Security Reviewer, Data Engineer, or Test Engineer. Those names come from context, not a permanent Python enum.

2. **Research is optional**  
   “Help me think through an MVP” should not automatically scrape the web. “What did Apple announce this week?” should.

3. **Memory stores lessons, not chat logs**  
   Useful mistakes, corrected assumptions, and reusable decision patterns get saved and read back into later rooms. Process fluff like “consult official websites” is filtered out so memory does not poison answers.

4. **Chat continuity, not one-shot tasks**  
   Sessions persist in Postgres. Active transcripts can sit in Valkey. The UI is a continuous chat with an expandable agent discussion after each answer.

5. **Evidence should answer the question**  
   Research mode now prefers concrete claims from page text over thin snippets, and the synthesizer is forced to answer directly instead of dumping a bibliography.

## Architecture (simplified)

```text
User input
  -> Interaction mode detection
       |-- direct   -> short answer
       |-- clarify  -> one question
       |-- think    -> memory -> context -> agent factory -> room -> synthesize
       |-- research -> ambiguity -> web search -> pages -> evidence -> room -> synthesize
```

Stack today:

- FastAPI + WebSockets
- PostgreSQL for sessions, events, and memory
- Valkey (Redis-compatible) as an optional hot session cache
- OpenAI-compatible LLM providers (Groq by default for speed)
- DuckDuckGo via `ddgs` for open web search (pluggable; stronger providers like Brave/Tavily/SearXNG are the next quality step)
- React frontend (“Ethereal Logic” from Google Stitch screens)

## What broke (and what we learned)

Early research answers often looked smart and were wrong:

- Agents proposed *process* (“go check Apple.com”) instead of facts
- Search returned noisy SERP junk (YouTube, Find My Device, unrelated wiki lists)
- Page excerpts grabbed encyclopedia intros (Apple I / II) instead of current product sections
- Poisoned memories taught later rooms to prefer citations over catalogs

The fix was not “switch the LLM.” It was retrieval + grounding:

- smarter page excerpts and product-mention heuristics
- answer-first synthesis rules
- filter process memories out of the user-facing path

Search quality is still the bottleneck. Free DuckDuckGo scraping is convenient, but ChatGPT-like research needs a better search backend (SearXNG, Brave, Tavily, etc.) behind the same interface — not brand-specific hardcoding.

## What’s still missing

A typical research run still means several LLM stages:

mode → ambiguity → queries → search → evidence → context → factory → room → memory → synthesizer

Next priorities:

- pluggable search providers with higher result quality
- fewer rounds for simple catalog / factual tasks
- mid-room research only when an unknown blocks progress
- join/leave as the discussion evolves

I tracked those deferred layers intentionally instead of pretending the MVP already does everything.

## Why this matters

Agent products will not win by adding more permanent personas.

They will win by choosing the **right temporary collaboration** for the moment — and knowing when *not* to collaborate at all.

If you’re building multi-agent systems too, I’d love to hear how you decide between:

- answer now
- think first
- research first

---

**Published:** https://pranavkrishna.hashnode.dev/building-a-thinking-first-multi-agent-room-not-another-fake-agent-demo

**Repo:** https://github.com/pranavkrishnadanda/adaptive-agent-room

**Tags:** AI, Multi-Agent Systems, LLM, Build In Public, Product Engineering, FastAPI, React, RAG, Web Search
