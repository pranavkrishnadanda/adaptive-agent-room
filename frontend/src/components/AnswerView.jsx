export default function AnswerView({ answer, memories, userInput, onFollowUp, onNewQuestion }) {
  return (
    <div className="answer-view">
      <div className="answer-header fade-in-up">
        <div className="status-chip">
          <span className="material-symbols-outlined">check_circle</span>
          <span>Synthesis complete</span>
        </div>
        {userInput ? <h1>{userInput}</h1> : <h1>Final answer</h1>}
      </div>

      <article className="answer-card glass ghost-border fade-in-up delay-1">
        <div className="answer-glow" aria-hidden />
        <div className="answer-content">{answer}</div>
      </article>

      {memories.length > 0 && (
        <section className="memory-card glass ghost-border fade-in-up delay-2">
          <div className="memory-icon">
            <span className="material-symbols-outlined">psychology</span>
          </div>
          <div className="memory-body">
            <h4>Lessons remembered</h4>
            <ul>
              {memories.map((memory) => (
                <li key={`${memory.lesson}-${memory.trigger}`}>{memory.lesson}</li>
              ))}
            </ul>
          </div>
        </section>
      )}

      <div className="answer-actions fade-in-up delay-3">
        <button type="button" className="btn-primary" onClick={onFollowUp}>
          <span className="material-symbols-outlined">chat</span>
          Ask a follow-up
        </button>
        <button type="button" className="btn-secondary" onClick={onNewQuestion}>
          <span className="material-symbols-outlined">add</span>
          New question
        </button>
      </div>
    </div>
  );
}
