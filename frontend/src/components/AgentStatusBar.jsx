export default function AgentStatusBar({ agents, statuses, running }) {
  if (!agents.length && !running) return null;

  return (
    <section style={styles.wrap}>
      <div style={styles.label}>Agent Room</div>
      <div style={styles.row}>
        {agents.length === 0 ? (
          <div style={styles.placeholder}>Creating specialist agents...</div>
        ) : (
          agents.map((agent) => (
            <div key={agent.agent_name} style={styles.card}>
              <div style={styles.name}>{agent.agent_name}</div>
              <div style={styles.role}>{agent.agent_role}</div>
              <div style={styles.status}>{statuses[agent.agent_name] || "thinking"}</div>
            </div>
          ))
        )}
      </div>
    </section>
  );
}

const styles = {
  wrap: {
    background: "#101a31",
    border: "1px solid #25355b",
    borderRadius: 22,
    padding: 16,
  },
  label: {
    color: "#9db0d3",
    marginBottom: 12,
    fontSize: 14,
  },
  row: {
    display: "flex",
    gap: 10,
    overflowX: "auto",
  },
  placeholder: {
    color: "#c5d2eb",
  },
  card: {
    minWidth: 160,
    background: "#0d1529",
    border: "1px solid #25355b",
    borderRadius: 18,
    padding: 12,
  },
  name: {
    fontWeight: 700,
  },
  role: {
    color: "#9db0d3",
    fontSize: 13,
    marginTop: 4,
  },
  status: {
    marginTop: 10,
    textTransform: "capitalize",
    color: "#80e5b2",
    fontSize: 13,
  },
};
