const badgeColors = {
  proposal: "#3b82f6",
  challenge: "#ef4444",
  support: "#22c55e",
  correction: "#f59e0b",
  decision: "#8b5cf6",
  question: "#06b6d4",
  memory_candidate: "#14b8a6",
};

export default function DiscussionStream({ events }) {
  const rounds = groupByRound(events);
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Live Discussion Stream</h2>
      {rounds.length === 0 ? <div>No discussion yet.</div> : rounds.map(([round, roundEvents]) => (
        <div key={round} style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 700, marginBottom: 8 }}>Round {round}</div>
          {roundEvents.map((event, index) => (
            <div key={`${event.agent_name}-${index}`} style={eventStyle}>
              <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 6 }}>
                <span style={{ fontWeight: 700 }}>{event.agent_name}</span>
                <span style={{ color: "#92a3d9" }}>{event.agent_role}</span>
                <span style={{ ...badgeStyle, background: badgeColors[event.event_type] || "#475569" }}>{event.event_type}</span>
              </div>
              <div>{event.content}</div>
            </div>
          ))}
        </div>
      ))}
    </section>
  );
}

function groupByRound(events) {
  const map = new Map();
  events.forEach((event) => {
    const bucket = map.get(event.round_number) || [];
    bucket.push(event);
    map.set(event.round_number, bucket);
  });
  return Array.from(map.entries()).sort((a, b) => a[0] - b[0]);
}

const panelStyle = {
  background: "#121936",
  border: "1px solid #26315c",
  borderRadius: 16,
  padding: 16,
  marginBottom: 16,
};
const titleStyle = { marginTop: 0 };
const eventStyle = {
  padding: 12,
  borderRadius: 12,
  background: "#0f1630",
  border: "1px solid #26315c",
  marginBottom: 10,
};
const badgeStyle = {
  color: "white",
  borderRadius: 999,
  padding: "2px 8px",
  fontSize: 12,
};
