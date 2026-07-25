export default function FinalAnswer({ answer, running }) {
  return (
    <section style={styles.wrap}>
      <div style={styles.kicker}>Final Answer</div>
      {answer ? (
        <div style={styles.answer}>{answer}</div>
      ) : (
        <div style={styles.placeholder}>{running ? "The room is still discussing your question..." : "Your final answer will appear here."}</div>
      )}
    </section>
  );
}

const styles = {
  wrap: {
    background: "linear-gradient(135deg, #1a2550 0%, #101a31 100%)",
    border: "1px solid #32457b",
    borderRadius: 24,
    padding: 20,
    boxShadow: "0 18px 40px rgba(0, 0, 0, 0.2)",
  },
  kicker: {
    fontSize: 13,
    letterSpacing: "0.08em",
    textTransform: "uppercase",
    color: "#9db0d3",
    marginBottom: 12,
  },
  answer: {
    whiteSpace: "pre-wrap",
    lineHeight: 1.8,
    fontSize: 16,
  },
  placeholder: {
    color: "#b7c7e6",
  },
};
