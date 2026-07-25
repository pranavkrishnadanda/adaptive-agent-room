function Panel({ title, icon, children, accent }) {
  return (
    <section className={`dev-panel ${accent || ""}`}>
      <header>
        <h3>
          <span className="material-symbols-outlined">{icon}</span>
          {title}
        </h3>
      </header>
      <div className="dev-panel-body">{children}</div>
    </section>
  );
}

export default function DeveloperPanel({
  taskId,
  interactionMode,
  ambiguity,
  context,
  queries,
  sources,
  evidenceItems,
  errors,
  rawEvents,
  onReturn,
}) {
  return (
    <div className="developer-view atmospheric">
      <div className="developer-shell">
        <aside className="developer-side glass">
          <div className="developer-brand">
            <div className="developer-mark">
              <span className="material-symbols-outlined">memory</span>
            </div>
            <div>
              <strong>System-1</strong>
              <p>
                <span className="pulse-dot" /> Technical Serenity Active
              </p>
            </div>
          </div>
          <nav>
            <span className="is-active">
              <span className="material-symbols-outlined">list_alt</span>
              Logs
            </span>
            <span>
              <span className="material-symbols-outlined">terminal</span>
              Environment
            </span>
            <span>
              <span className="material-symbols-outlined">speed</span>
              Performance
            </span>
            <span>
              <span className="material-symbols-outlined">memory</span>
              State
            </span>
          </nav>
        </aside>

        <main className="developer-main">
          <header className="developer-header">
            <div>
              <h2>Developer Mode</h2>
              <span className="live-badge">
                <span className="material-symbols-outlined">warning</span>
                Live Data
              </span>
            </div>
            <button type="button" className="btn-secondary" onClick={onReturn}>
              <span className="material-symbols-outlined">arrow_back</span>
              Return to User Mode
            </button>
          </header>

          <div className="developer-grid">
            <Panel title="Raw Events" icon="data_object">
              <div className="event-stream">
                {rawEvents.length === 0 && <p className="muted">No events yet.</p>}
                {rawEvents.slice(-40).map((event, index) => (
                  <div key={`${event.type}-${index}`} className="event-line">
                    <span className="time">{(event.created_at || "").slice(11, 19) || "--:--:--"}</span>
                    <span className="type">{event.type}</span>
                    <span className="payload">{summarize(event)}</span>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title="Interaction Mode" icon="code">
              <pre>{JSON.stringify({ taskId, interactionMode }, null, 2)}</pre>
            </Panel>

            <Panel title="Ambiguity" icon="alt_route" accent="warn">
              <pre>{JSON.stringify(ambiguity, null, 2)}</pre>
            </Panel>

            <Panel title="Context" icon="hub">
              <pre>{JSON.stringify(context, null, 2)}</pre>
            </Panel>

            <Panel title="Queries" icon="search">
              <pre>{JSON.stringify(queries, null, 2)}</pre>
            </Panel>

            <Panel title="Sources & Evidence" icon="source">
              <pre>{JSON.stringify({ sources, evidenceItems }, null, 2)}</pre>
            </Panel>

            <Panel title="Errors" icon="error" accent="warn">
              <pre>{JSON.stringify(errors, null, 2)}</pre>
            </Panel>
          </div>
        </main>
      </div>
    </div>
  );
}

function summarize(event) {
  const payload = event.payload || {};
  if (event.type === "interaction_mode") return `mode=${payload.mode}`;
  if (event.type === "agent_event") return `${payload.agent_name}: ${payload.event_type}`;
  if (event.type === "final_answer") return String(payload.answer || "").slice(0, 80);
  if (event.type === "search_query") return payload.query;
  if (event.type === "error") return payload.message;
  return JSON.stringify(payload).slice(0, 100);
}
