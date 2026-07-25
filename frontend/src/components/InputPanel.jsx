export default function InputPanel({ value, onChange, onRun, running, taskId }) {
  return (
    <section style={panelStyle}>
      <h2 style={titleStyle}>Input Panel</h2>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder="Enter a question or task"
        rows={5}
        style={textareaStyle}
      />
      <div style={{ display: "flex", gap: 12, alignItems: "center" }}>
        <button onClick={onRun} disabled={running} style={buttonStyle}>
          {running ? "Running..." : "Run"}
        </button>
        <span style={{ color: "#a8b3cf" }}>Task ID: {taskId || "not started"}</span>
      </div>
    </section>
  );
}

const panelStyle = {
  background: "#121936",
  border: "1px solid #26315c",
  borderRadius: 16,
  padding: 16,
  marginBottom: 16,
};

const titleStyle = { marginTop: 0 };
const textareaStyle = {
  width: "100%",
  marginBottom: 12,
  background: "#0b1020",
  color: "#ebf2ff",
  border: "1px solid #2e3b6f",
  borderRadius: 12,
  padding: 12,
};
const buttonStyle = {
  background: "#5b7cff",
  color: "white",
  border: "none",
  borderRadius: 10,
  padding: "10px 16px",
  cursor: "pointer",
};
