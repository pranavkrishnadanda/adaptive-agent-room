const badgeColors = {
  proposal: "#3b82f6",
  challenge: "#ef4444",
  support: "#22c55e",
  correction: "#f59e0b",
  decision: "#8b5cf6",
  question: "#06b6d4",
  research: "#14b8a6",
  memory: "#a855f7",
  clarification: "#64748b",
  room: "#475569",
  error: "#dc2626",
  memory_candidate: "#14b8a6",
};

export default function AgentMessage({ message }) {
  const initials = message.name
    .split(" ")
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();

  return (
    <article style={styles.row(message.speakerType)}>
      <div style={styles.avatar}>{initials}</div>
      <div style={styles.card(message.speakerType)}>
        <div style={styles.topRow}>
          <div>
            <div style={styles.name}>{message.name}</div>
            <div style={styles.role}>{message.role}</div>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
            {message.roundNumber ? <span style={styles.round}>Round {message.roundNumber}</span> : null}
            <span style={styles.badge(badgeColors[message.badge] || "#475569")}>{message.badge}</span>
          </div>
        </div>
        <div style={styles.content}>{message.content}</div>
      </div>
    </article>
  );
}

const styles = {
  row: (speakerType) => ({
    display: "flex",
    gap: 12,
    justifyContent: speakerType === "agent" ? "flex-start" : "flex-start",
  }),
  card: (speakerType) => ({
    flex: 1,
    padding: 14,
    borderRadius: 20,
    border: "1px solid #25355b",
    background: speakerType === "agent" ? "#0d1529" : "#121c33",
  }),
  avatar: {
    width: 42,
    height: 42,
    borderRadius: 14,
    background: "linear-gradient(135deg, #5f7cff 0%, #7e57ff 100%)",
    display: "grid",
    placeItems: "center",
    fontWeight: 700,
    flexShrink: 0,
  },
  topRow: {
    display: "flex",
    justifyContent: "space-between",
    gap: 12,
    alignItems: "flex-start",
    marginBottom: 10,
  },
  name: {
    fontWeight: 700,
  },
  role: {
    color: "#9db0d3",
    fontSize: 13,
    marginTop: 2,
  },
  round: {
    color: "#9db0d3",
    fontSize: 12,
  },
  badge: (background) => ({
    background,
    color: "white",
    borderRadius: 999,
    padding: "4px 10px",
    fontSize: 12,
    textTransform: "capitalize",
  }),
  content: {
    lineHeight: 1.6,
    color: "#eef3ff",
    whiteSpace: "pre-wrap",
  },
};
