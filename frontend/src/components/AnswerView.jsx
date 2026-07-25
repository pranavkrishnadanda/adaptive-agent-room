import { useState } from "react";
import DiscussionThread from "./DiscussionThread.jsx";

export default function AnswerView({
  answer,
  userInput,
  timeline = [],
  agentStatuses = {},
  discussionOpen = false,
  onToggleDiscussion,
}) {
  const [localOpen, setLocalOpen] = useState(false);
  const open = typeof onToggleDiscussion === "function" ? discussionOpen : localOpen;
  const toggle = typeof onToggleDiscussion === "function" ? onToggleDiscussion : () => setLocalOpen((v) => !v);
  const eventCount = timeline.length;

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

      {eventCount > 0 && (
        <section className="discussion-panel fade-in-up delay-2">
          <button type="button" className="sources-toggle" onClick={toggle}>
            <span className="material-symbols-outlined">forum</span>
            <span>Agent discussion</span>
            <span className="sources-count">{eventCount}</span>
            <span className="material-symbols-outlined">{open ? "expand_less" : "expand_more"}</span>
          </button>
          {open && (
            <div className="discussion-body">
              <DiscussionThread timeline={timeline} agentStatuses={agentStatuses} compact />
            </div>
          )}
        </section>
      )}
    </div>
  );
}
