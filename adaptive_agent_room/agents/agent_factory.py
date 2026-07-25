from __future__ import annotations

from adaptive_agent_room.llm.client import LLMClient
from adaptive_agent_room.models import AgentSpec


class AgentFactory:
    def __init__(self, llm: LLMClient, max_agents: int) -> None:
        self.llm = llm
        self.max_agents = max_agents

    def create_agents(
        self,
        user_input: str,
        domain: str,
        phase: str,
        complexity: str,
        risks: list[str],
        evidence_items: list[dict],
    ) -> list[AgentSpec]:
        system_prompt = (
            "You design temporary agents for a dynamic multi-agent room. "
            "Do not hardcode fixed teams. Respond with valid JSON only."
        )
        evidence_text = self._format_evidence(evidence_items)
        prompt = f"""
Create between 3 and {self.max_agents} temporary agents for the task below.

Rules:
- Agents must be specialized for the domain and current phase.
- Include diverse viewpoints, not redundant roles.
- Prefer practical roles for an MVP discussion.
- Use concise names and responsibilities.
- Return JSON only.

JSON shape:
{{
  "agents": [
    {{
      "agent_name": "short memorable name",
      "agent_role": "role title",
      "responsibility": "what this agent covers",
      "interrupt_rule": "when this agent should challenge others",
      "exit_condition": "when this agent is satisfied"
    }}
  ]
}}

Task: {user_input}
Domain: {domain}
Phase: {phase}
Complexity: {complexity}
Risks: {', '.join(risks) if risks else 'none'}
Evidence summary:
{evidence_text}
""".strip()

        result = self.llm.generate_json(prompt=prompt, system=system_prompt)
        raw_agents = result.get("agents", [])

        agents: list[AgentSpec] = []
        for item in raw_agents[: self.max_agents]:
            agents.append(
                AgentSpec(
                    agent_name=str(item.get("agent_name", "Agent")).strip() or "Agent",
                    agent_role=str(item.get("agent_role", "Generalist")).strip() or "Generalist",
                    responsibility=str(item.get("responsibility", "Contribute useful ideas.")).strip()
                    or "Contribute useful ideas.",
                    interrupt_rule=str(item.get("interrupt_rule", "Interrupt when an important gap appears.")).strip()
                    or "Interrupt when an important gap appears.",
                    exit_condition=str(item.get("exit_condition", "Exit when your concerns are addressed.")).strip()
                    or "Exit when your concerns are addressed.",
                )
            )

        if len(agents) < 3:
            raise ValueError("Agent factory returned fewer than 3 agents.")

        return agents

    @staticmethod
    def _format_evidence(evidence_items: list[dict]) -> str:
        if not evidence_items:
            return "No external evidence available."
        return "\n".join(
            f"- {item['claim']} (source: {item['source_url']})" for item in evidence_items[:5]
        )
