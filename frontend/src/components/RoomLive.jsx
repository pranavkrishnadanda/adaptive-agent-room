import AgentAvatar from "./AgentAvatar.jsx";
import { modeStatus } from "../lib/ui";

export default function RoomLive({
  interactionMode,
  agents,
  agentStatuses,
  timeline,
  sourcesOpen,
  onToggleSources,
  queries,
  searchResults,
  evidenceItems,
  running,
}) {
  const mode = interactionMode?.mode;
  const status = modeStatus(mode);
  const showSources =
    mode === "research" || queries.length > 0 || searchResults.length > 0 || evidenceItems.length > 0;

  return (
    <div className="room-live">
      <div className="room-status fade-in-up">
        <div className="status-chip">
          <span className="material-symbols-outlined">{status.icon}</span>
          <span>{status.label}</span>
        </div>

        {agents.length > 0 && (
          <div className="agent-stage">
            {agents.map((agent, index) => {
              const statusValue = agentStatuses[agent.agent_name] || "waiting";
              const speaking = statusValue === "speaking";
              return (
                <div key={agent.agent_name} className={`agent-stage-item ${speaking ? "is-speaking" : "is-listening"}`}>
                  {index > 0 && <div className="agent-connector" aria-hidden />}
                  <div className="agent-stage-card">
                    <AgentAvatar name={agent.agent_name} size={speaking ? 72 : 60} speaking={speaking} muted={!speaking} />
                    <div className="agent-stage-meta">
                      <strong>{agent.agent_name}</strong>
                      <span>{agent.agent_role}</span>
                    </div>
                    {speaking ? (
                      <div className="voice-bars" aria-hidden>
                        <span />
                        <span />
                        <span />
                        <span />
                      </div>
                    ) : (
                      <div className="listening-dots" aria-hidden>
                        <span />
                        <span />
                        <span />
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {showSources && (
        <section className="sources-panel fade-in-up delay-1">
          <button type="button" className="sources-toggle" onClick={onToggleSources}>
            <span className="material-symbols-outlined">menu_book</span>
            <span>Sources used</span>
            <span className="sources-count">{searchResults.length || queries.length}</span>
            <span className="material-symbols-outlined">{sourcesOpen ? "expand_less" : "expand_more"}</span>
          </button>
          {sourcesOpen && (
            <div className="sources-body">
              {queries.map((query) => (
                <div key={query} className="source-row">
                  <span className="material-symbols-outlined">search</span>
                  <span>{query}</span>
                </div>
              ))}
              {searchResults.slice(0, 6).map((item) => (
                <a key={`${item.url}-${item.rank}`} className="source-row" href={item.url} target="_blank" rel="noreferrer">
                  <span className="material-symbols-outlined">link</span>
                  <span>
                    <strong>{item.title || item.url}</strong>
                    {item.snippet ? <em>{item.snippet}</em> : null}
                  </span>
                </a>
              ))}
              {evidenceItems.slice(0, 4).map((item) => (
                <div key={`${item.source_url}-${item.claim}`} className="source-row evidence">
                  <span className="material-symbols-outlined">fact_check</span>
                  <span>{item.claim}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <div className="timeline">
        {timeline.length === 0 && (
          <div className="timeline-empty fade-in-up">
            {running ? "Assembling the room…" : "The conversation will appear here."}
          </div>
        )}
        {timeline.map((item, index) => (
          <article
            key={item.id}
            className={`timeline-item fade-in-up ${item.speakerType === "agent" ? "is-agent" : "is-system"} ${
              agentStatuses[item.name] === "speaking" ? "is-active" : ""
            }`}
            style={{ animationDelay: `${Math.min(index, 8) * 0.04}s` }}
          >
            <AgentAvatar name={item.name} size={40} speaking={agentStatuses[item.name] === "speaking"} />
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
    </div>
  );
}
