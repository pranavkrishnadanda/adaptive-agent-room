import AgentMessage from "./AgentMessage.jsx";

export default function AgentTimeline({ timeline, running }) {
  return (
    <section style={styles.wrap}>
      <div style={styles.header}>
        <div style={styles.title}>Agent Room Timeline</div>
        {running && <div style={styles.live}>Live discussion</div>}
      </div>

      <div style={styles.list}>
        {timeline.length === 0 ? (
          <div style={styles.empty}>Start a question to watch the room come alive.</div>
        ) : (
          timeline.map((message) => <AgentMessage key={message.id} message={message} />)
        )}
      </div>
    </section>
  );
}

const styles = {
  wrap: {
    background: "#101a31",
    border: "1px solid #25355b",
    borderRadius: 24,
    padding: 16,
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  title: {
    fontWeight: 700,
    fontSize: 18,
  },
  live: {
    color: "#89c9ff",
    fontSize: 13,
  },
  list: {
    display: "flex",
    flexDirection: "column",
    gap: 12,
  },
  empty: {
    color: "#9db0d3",
    padding: "28px 6px",
  },
};
