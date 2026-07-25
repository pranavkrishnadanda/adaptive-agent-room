export default function ClarificationView({ question, value, onChange, onContinue, running }) {
  return (
    <div className="clarify-view fade-in-up">
      <div className="status-chip">
        <span className="material-symbols-outlined">help</span>
        <span>Clarification needed</span>
      </div>
      <h2>Before the room opens</h2>
      <p className="clarify-question">{question}</p>
      <div className="ask-shell is-active">
        <textarea
          value={value}
          onChange={(event) => onChange(event.target.value)}
          placeholder="Add the missing detail…"
          rows={4}
          disabled={running}
        />
        <div className="ask-actions">
          <span className="ask-hint">Your clarification continues the same thread</span>
          <button type="button" className="btn-cta" onClick={onContinue} disabled={running || !value.trim()}>
            Continue
            <span className="material-symbols-outlined">arrow_forward</span>
          </button>
        </div>
      </div>
    </div>
  );
}
