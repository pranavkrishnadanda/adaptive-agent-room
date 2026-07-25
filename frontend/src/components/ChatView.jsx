import AnswerView from "./AnswerView.jsx";
import RoomLive from "./RoomLive.jsx";

export default function ChatView({
  transcript,
  activeTurn,
  composerValue,
  onComposerChange,
  onSend,
  running,
  discussionOpen,
  onToggleDiscussion,
  sourcesOpen,
  onToggleSources,
}) {
  const lastAssistantId = [...transcript].reverse().find((turn) => turn.role === "assistant")?.id;

  return (
    <div className="chat-view">
      <div className="chat-transcript">
        {transcript.map((turn) => (
          <section key={turn.id} className={`chat-turn fade-in-up ${turn.role}`}>
            {turn.role === "user" ? (
              <div className="chat-user-bubble">
                <span className="chat-role">You</span>
                <p>{turn.content}</p>
              </div>
            ) : (
              <AnswerView
                answer={turn.content}
                userInput={turn.prompt || ""}
                timeline={turn.timeline || []}
                agentStatuses={turn.agentStatuses || {}}
                discussionOpen={discussionOpen && turn.id === lastAssistantId}
                onToggleDiscussion={turn.id === lastAssistantId ? onToggleDiscussion : undefined}
              />
            )}
          </section>
        ))}

        {running && activeTurn && (
          <section className="chat-turn room-active fade-in-up">
            <RoomLive
              interactionMode={activeTurn.interactionMode}
              agents={activeTurn.agents}
              agentStatuses={activeTurn.agentStatuses}
              timeline={activeTurn.timeline}
              sourcesOpen={sourcesOpen}
              onToggleSources={onToggleSources}
              queries={activeTurn.queries}
              searchResults={activeTurn.searchResults}
              evidenceItems={activeTurn.evidenceItems}
              running={running}
            />
          </section>
        )}
      </div>

      <form
        className="chat-composer"
        onSubmit={(event) => {
          event.preventDefault();
          onSend();
        }}
      >
        <input
          type="text"
          value={composerValue}
          onChange={(event) => onComposerChange(event.target.value)}
          placeholder={running ? "Agents are working…" : "Ask a follow-up…"}
          disabled={running}
          aria-label="Follow-up message"
        />
        <button type="submit" className="btn-primary" disabled={running || !composerValue.trim()}>
          <span className="material-symbols-outlined">send</span>
          Send
        </button>
      </form>
    </div>
  );
}
