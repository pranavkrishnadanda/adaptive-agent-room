export default function HomeAsk({ value, onChange, onRun, running, onOpenDeveloper }) {
  return (
    <div className="home-ask atmospheric">
      <main className="home-ask-main fade-in-up">
        <header className="home-ask-hero">
          <h1>Dynamic Agent Room</h1>
          <p>A temporary room of specialists for your task — thinking first, research only when needed.</p>
        </header>

        <div className={`ask-shell ${value ? "is-active" : ""}`}>
          <label className="sr-only" htmlFor="ask-input">
            Your question
          </label>
          <textarea
            id="ask-input"
            value={value}
            onChange={(event) => onChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
                event.preventDefault();
                onRun();
              }
            }}
            placeholder="Describe your objective. The room will assemble the right specialists..."
            rows={5}
            disabled={running}
          />
          <div className="ask-actions">
            <span className="ask-hint">
              <span className="material-symbols-outlined">keyboard_command_key</span>
              ⌘/Ctrl + Enter
            </span>
            <button type="button" className="btn-cta" onClick={onRun} disabled={running || !value.trim()}>
              {running ? "Opening…" : "Open the room"}
              <span className="material-symbols-outlined">arrow_forward</span>
            </button>
          </div>
        </div>
      </main>

      <footer className="home-ask-footer">
        <button type="button" onClick={onOpenDeveloper}>
          <span className="material-symbols-outlined">terminal</span>
          Developer mode
        </button>
      </footer>
    </div>
  );
}
