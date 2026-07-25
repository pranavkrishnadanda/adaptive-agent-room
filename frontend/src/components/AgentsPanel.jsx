export default function AgentsPanel({ agents }) {
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Agents Panel</h2>
      {agents.length === 0 ? <div>No agents yet.</div> : agents.map((agent, index) => (
        <div key={`${agent.agent_name}-${index}`} style={cardStyle}>
          <div style={{ fontWeight: 700 }}>{agent.agent_name}</div>
          <div style={{ color: "#92a3d9" }}>{agent.agent_role}</div>
          <div style={{ marginTop: 8 }}>{agent.responsibility}</div>
        </div>
      ))}
    </section>
  );
}

const panelStyle = {
  background: "#121936",
  border: "1px solid #26315c",
  borderRadius: 16,
  padding: 16,
};
const titleStyle = { marginTop: 0 };
const cardStyle = {
  padding: 12,
  borderRadius: 12,
  background: "#0f1630",
  border: "1px solid #26315c",
  marginBottom: 10,
};
