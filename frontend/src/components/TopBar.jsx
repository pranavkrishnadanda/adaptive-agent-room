export default function TopBar({ brand = "Agent Room", onNewQuestion, developerMode, onToggleDeveloper }) {
  return (
    <header className="topbar">
      <div className="topbar-brand">{brand}</div>
      <nav className="topbar-nav" aria-label="Primary">
        <span className="is-active">Workspace</span>
        <span>Memory</span>
        <span>Resources</span>
      </nav>
      <div className="topbar-actions">
        {onNewQuestion && (
          <button type="button" className="icon-btn" onClick={onNewQuestion} title="New question" aria-label="New question">
            <span className="material-symbols-outlined">add</span>
          </button>
        )}
        <button
          type="button"
          className={`icon-btn ${developerMode ? "is-on" : ""}`}
          onClick={onToggleDeveloper}
          title="Developer mode"
          aria-label="Developer mode"
        >
          <span className="material-symbols-outlined">terminal</span>
        </button>
      </div>
    </header>
  );
}
