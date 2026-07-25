export default function MemoryNotice({ memories }) {
  if (!memories.length) return null;

  const latest = memories[memories.length - 1];
  return (
    <section style={styles.wrap}>
      <div style={styles.label}>Lesson saved</div>
      <div style={styles.text}>{latest.lesson}</div>
    </section>
  );
}

const styles = {
  wrap: {
    background: "rgba(117, 93, 255, 0.12)",
    border: "1px solid rgba(149, 129, 255, 0.35)",
    borderRadius: 18,
    padding: 14,
  },
  label: {
    color: "#c7b8ff",
    fontSize: 13,
    marginBottom: 6,
    textTransform: "uppercase",
    letterSpacing: "0.06em",
  },
  text: {
    color: "#eef3ff",
  },
};
