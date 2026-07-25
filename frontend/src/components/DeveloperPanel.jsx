export default function DeveloperPanel({ taskId, ambiguity, context, queries, sources, evidenceItems, errors, rawEvents }) {
  return (
    <section style={styles.wrap}>
      <div style={styles.title}>Developer Mode</div>
      <Collapsible title="Task ID">
        <pre style={styles.pre}>{taskId || "No task yet"}</pre>
      </Collapsible>
      <Collapsible title="Ambiguity Detection Raw Result">
        <pre style={styles.pre}>{JSON.stringify(ambiguity, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Search Queries">
        <pre style={styles.pre}>{JSON.stringify(queries, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Sources">
        <pre style={styles.pre}>{JSON.stringify(sources, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Evidence Items">
        <pre style={styles.pre}>{JSON.stringify(evidenceItems, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Context Detection">
        <pre style={styles.pre}>{JSON.stringify(context, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Errors">
        <pre style={styles.pre}>{JSON.stringify(errors, null, 2)}</pre>
      </Collapsible>
      <Collapsible title="Raw WebSocket Events">
        <pre style={styles.pre}>{JSON.stringify(rawEvents, null, 2)}</pre>
      </Collapsible>
    </section>
  );
}

function Collapsible({ title, children }) {
  return (
    <details style={styles.details}>
      <summary style={styles.summary}>{title}</summary>
      {children}
    </details>
  );
}

const styles = {
  wrap: {
    background: "#0d1529",
    border: "1px solid #25355b",
    borderRadius: 22,
    padding: 16,
  },
  title: {
    fontWeight: 700,
    marginBottom: 12,
  },
  details: {
    borderTop: "1px solid #25355b",
    padding: "10px 0",
  },
  summary: {
    cursor: "pointer",
    color: "#c9d5ee",
  },
  pre: {
    margin: "10px 0 0",
    whiteSpace: "pre-wrap",
    wordBreak: "break-word",
    color: "#9db0d3",
    fontSize: 13,
  },
};
