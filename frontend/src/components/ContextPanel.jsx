export default function ContextPanel({ ambiguity, context }) {
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Ambiguity / Context Panel</h2>
      <Row label="Ambiguity detected" value={ambiguity ? String(ambiguity.ambiguity_detected) : "-"} />
      <Row label="Possible meanings" value={ambiguity?.possible_meanings?.join(", ") || "-"} />
      <Row label="Likely meaning" value={ambiguity?.likely_meaning || "-"} />
      <Row label="Confidence" value={ambiguity?.confidence ?? "-"} />
      <Row label="Phase" value={context?.phase || "-"} />
      <Row label="Domain" value={context?.domain || "-"} />
      <Row label="Complexity" value={context?.complexity || "-"} />
      <Row label="Risks" value={context?.risks?.join(", ") || "-"} />
    </section>
  );
}

function Row({ label, value }) {
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ color: "#a8b3cf", fontSize: 13 }}>{label}</div>
      <div>{value}</div>
    </div>
  );
}

const panelStyle = {
  background: "#121936",
  border: "1px solid #26315c",
  borderRadius: 16,
  padding: 16,
};

const titleStyle = { marginTop: 0 };
