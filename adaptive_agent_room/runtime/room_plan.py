from __future__ import annotations

from adaptive_agent_room.models import AppConfig, ContextAnalysis, InteractionModeDecision, RoomPlan


def build_room_plan(
    mode: InteractionModeDecision,
    context: ContextAnalysis,
    config: AppConfig,
) -> RoomPlan:
    """Adaptive depth: fewer agents/rounds for simple work, hybrid discussion shape."""
    complexity = (context.complexity or "medium").strip().lower()
    suggested = mode.suggested_agent_count if mode.suggested_agent_count > 0 else 2

    if complexity == "low":
        agent_count = min(suggested, 2)
        reactive_rounds = 0
        reactive_speakers = 0
    elif complexity == "high":
        agent_count = max(suggested, min(3, config.max_agents))
        if mode.mode == "research":
            agent_count = min(config.max_agents, max(agent_count, 3))
        reactive_rounds = min(2, max(0, config.max_rounds - 1))
        reactive_speakers = min(3, config.reactive_max_speakers, agent_count)
    else:
        # medium
        agent_count = min(max(suggested, 2), 3, config.max_agents)
        if mode.mode == "think":
            agent_count = min(agent_count, 3)
        reactive_rounds = 1 if config.max_rounds > 1 else 0
        reactive_speakers = min(2, config.reactive_max_speakers, agent_count)

    agent_count = max(1, min(config.max_agents, agent_count))
    proposal_rounds = 1
    # Hard ceiling: proposal + reactive cannot exceed max_rounds.
    reactive_rounds = min(reactive_rounds, max(0, config.max_rounds - proposal_rounds))
    if reactive_rounds == 0:
        reactive_speakers = 0
    else:
        reactive_speakers = max(1, min(reactive_speakers, agent_count))

    return RoomPlan(
        agent_count=agent_count,
        proposal_rounds=proposal_rounds,
        reactive_rounds=reactive_rounds,
        reactive_speakers=reactive_speakers,
    )
