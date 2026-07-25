# LinkedIn post — Dynamic Agent Room

Most multi-agent demos are the same cast on repeat:

Builder. Critic. Reviewer. Fixed pipeline. Search on every prompt.

I wanted something closer to how people actually work — so I built **Dynamic Agent Room**.

Before it opens a “room,” it decides *how* to respond:

→ direct (just answer)  
→ clarify (ask one precise question)  
→ think (temporary specialists, no web)  
→ research (search → evidence → room)

Roles are generated for the task, not hardcoded forever.  
Memory stores reusable lessons — not chat dumps.  
Sessions are continuous chat, with the agent discussion expandable after the answer.

The hard lesson from research mode: bad answers were rarely “the wrong model.”  
They were thin search results, bad page excerpts, and process memories that taught agents to say “go check the website” instead of answering.

Next up: a stronger pluggable web search backend. Free DuckDuckGo is fine for an MVP — not for ChatGPT-like research quality.

Wrote it up here:  
https://pranavkrishna.hashnode.dev/building-a-thinking-first-multi-agent-room-not-another-fake-agent-demo

Repo:  
https://github.com/pranavkrishnadanda/adaptive-agent-room

If you’re building multi-agent systems: how do you decide answer now vs think first vs research first?

#AI #MultiAgent #LLM #BuildInPublic #FastAPI #ProductEngineering
