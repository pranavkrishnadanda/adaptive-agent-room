export default function MemoryPanel({ memories }) {
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Memory Panel</h2>
      {memories.length === 0 ? <div>No memories yet.</div> : memories.map((memory, index) => (
        <div key={index} style={cardStyle}>
          <div style={{ fontWeight: 700 }}>{memory.lesson}</div>
          <div style={{ color: "#92a3d9", marginTop: 4 }}>Trigger: {memory.trigger}</div>
          <div style={{ color: "#92a3d9" }}>Confidence: {memory.confidence}</div>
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
