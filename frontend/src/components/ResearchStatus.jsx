export default function ResearchStatus({ running, searchResults, evidenceItems, queries, errors }) {
  const uniqueSources = new Set(searchResults.map((item) => item.url)).size;
  const hasErrors = errors.length > 0;

  return (
    <section style={styles.wrap}>
      <div style={styles.title}>Research</div>
      <div style={styles.row}>
        <StatusChip label={running && queries.length > 0 ? "Researching web..." : "Web research ready"} tone="blue" />
        <StatusChip label={`${uniqueSources} ${uniqueSources === 1 ? "source" : "sources"} found`} tone="green" />
        <StatusChip label={evidenceItems.length > 0 ? "Evidence extracted" : "Evidence pending"} tone="purple" />
        {hasErrors ? <StatusChip label="Search failed" tone="amber" /> : null}
      </div>
    </section>
  );
}

function StatusChip({ label, tone }) {
  const palette = {
    blue: ["#102344", "#73b2ff"],
    green: ["#0d2d25", "#87f3b8"],
    purple: ["#291642", "#d0a8ff"],
    amber: ["#39240f", "#ffd089"],
  };
  const [background, color] = palette[tone];
  return <div style={{ ...styles.chip, background, color }}>{label}</div>;
}

const styles = {
  wrap: {
    background: "#101a31",
    border: "1px solid #25355b",
    borderRadius: 22,
    padding: 16,
  },
  title: {
    color: "#9db0d3",
    fontSize: 14,
    marginBottom: 12,
  },
  row: {
    display: "flex",
    flexWrap: "wrap",
    gap: 10,
  },
  chip: {
    borderRadius: 999,
    padding: "8px 12px",
    fontSize: 14,
  },
};
