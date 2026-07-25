export default function ResearchPanel({ queries, sources, evidenceItems, searchErrors }) {
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Research Panel</h2>

      <Section title="Search Queries" items={queries} renderItem={(item) => item} />
      <Section title="Top Sources" items={sources} renderItem={(item) => `${item.title} | ${item.url}`} />
      <Section title="Evidence Items" items={evidenceItems} renderItem={(item) => `${item.claim} | ${item.source_url}`} />
      <Section
        title="Search Errors"
        items={searchErrors}
        renderItem={(item) => `[${item.level}] ${item.stage}: ${item.message}${item.details ? ` | ${item.details}` : ""}`}
      />
    </section>
  );
}

function Section({ title, items, renderItem }) {
  return (
    <div style={{ marginBottom: 14 }}>
      <div style={{ color: "#a8b3cf", marginBottom: 8 }}>{title}</div>
      {items.length === 0 ? <div style={{ color: "#6f7da8" }}>None yet.</div> : items.map((item, index) => (
        <div key={index} style={rowStyle}>{renderItem(item)}</div>
      ))}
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
const rowStyle = {
  padding: 10,
  borderRadius: 10,
  background: "#0f1630",
  border: "1px solid #26315c",
  marginBottom: 8,
};
