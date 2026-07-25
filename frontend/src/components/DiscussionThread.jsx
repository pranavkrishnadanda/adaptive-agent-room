import AgentAvatar from "./AgentAvatar.jsx";

export default function DiscussionThread({ timeline, agentStatuses = {}, compact = false }) {
  if (!timeline?.length) {
    return <div className="timeline-empty">No agent discussion for this turn.</div>;
  }

  return (
    <div className={`timeline ${compact ? "is-compact" : ""}`}>
      {timeline.map((item, index) => (
        <article
          key={item.id}
          className={`timeline-item fade-in-up ${item.speakerType === "agent" ? "is-agent" : "is-system"} ${
            agentStatuses[item.name] === "speaking" ? "is-active" : ""
          }`}
          style={{ animationDelay: `${Math.min(index, 8) * 0.04}s` }}
        >
          <AgentAvatar name={item.name} size={compact ? 32 : 40} speaking={agentStatuses[item.name] === "speaking"} />
          <div className="timeline-body">
            <div className="timeline-meta">
              <strong>{item.name}</strong>
              <span>
                {item.role}
                {item.badge ? ` · ${item.badge}` : ""}
                {item.roundNumber ? ` · round ${item.roundNumber}` : ""}
              </span>
            </div>
            <div className="timeline-bubble">
              <p>{item.content}</p>
            </div>
          </div>
        </article>
      ))}
    </div>
  );
}
