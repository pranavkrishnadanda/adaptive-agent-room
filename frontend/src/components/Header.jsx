export default function Header({ developerMode, onToggleDeveloperMode }) {
  return (
    <header style={styles.header}>
      <div>
        <h1 style={styles.title}>Dynamic Agent Room</h1>
        <p style={styles.subtitle}>Ask a question and watch specialist agents discuss it live.</p>
      </div>
      <div style={styles.toggleWrap}>
        <span style={styles.modeLabel(developerMode === false)}>User Mode</span>
        <button onClick={onToggleDeveloperMode} style={styles.toggleTrack} aria-label="Toggle developer mode">
          <span style={styles.toggleThumb(developerMode)} />
        </button>
        <span style={styles.modeLabel(developerMode === true)}>Developer Mode</span>
      </div>
    </header>
  );
}

const styles = {
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: 16,
    marginBottom: 20,
  },
  title: {
    margin: 0,
    fontSize: "clamp(28px, 4vw, 40px)",
  },
  subtitle: {
    margin: "8px 0 0",
    color: "#9db0d3",
    fontSize: 16,
  },
  toggleWrap: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    whiteSpace: "nowrap",
  },
  modeLabel: (active) => ({
    color: active ? "#edf3ff" : "#7f90b7",
    fontSize: 14,
  }),
  toggleTrack: {
    width: 54,
    height: 30,
    borderRadius: 999,
    border: "1px solid #2b3b62",
    background: "#141f38",
    padding: 3,
    cursor: "pointer",
  },
  toggleThumb: (developerMode) => ({
    display: "block",
    width: 22,
    height: 22,
    borderRadius: "50%",
    background: "linear-gradient(135deg, #6c8cff 0%, #7b5cff 100%)",
    transform: developerMode ? "translateX(24px)" : "translateX(0)",
    transition: "transform 160ms ease",
  }),
};
