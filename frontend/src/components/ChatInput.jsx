export default function ChatInput({ value, onChange, onRun, running }) {
  return (
    <section style={styles.wrap}>
      <div style={styles.promptTitle}>Start a new agent room</div>
      <textarea
        rows={4}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Ask anything... the system will create the right agent room."
        style={styles.textarea}
      />
      <button onClick={onRun} disabled={running} style={styles.button}>
        {running ? "Agent Room Running..." : "Start Agent Room"}
      </button>
    </section>
  );
}

const styles = {
  wrap: {
    display: "flex",
    flexDirection: "column",
    gap: 12,
    background: "rgba(18, 29, 53, 0.96)",
    border: "1px solid #2b3b62",
    borderRadius: 24,
    padding: 14,
    backdropFilter: "blur(12px)",
  },
  promptTitle: {
    color: "#9db0d3",
    fontSize: 14,
  },
  textarea: {
    resize: "vertical",
    minHeight: 84,
    background: "#0b1325",
    color: "#edf3ff",
    border: "1px solid #2b3b62",
    borderRadius: 18,
    padding: 14,
    fontSize: 16,
  },
  button: {
    background: "linear-gradient(135deg, #6c8cff 0%, #7b5cff 100%)",
    color: "white",
    border: "none",
    borderRadius: 16,
    padding: "14px 18px",
    fontWeight: 700,
    cursor: "pointer",
    minWidth: 180,
    alignSelf: "flex-end",
  },
};
