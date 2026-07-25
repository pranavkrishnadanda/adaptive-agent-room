import { useMemo, useRef, useState } from "react";
import { connectTaskSocket, createSession, postSessionMessage } from "./api";
import HomeAsk from "./components/HomeAsk.jsx";
import TopBar from "./components/TopBar.jsx";
import ChatView from "./components/ChatView.jsx";
import ClarificationView from "./components/ClarificationView.jsx";
import DeveloperPanel from "./components/DeveloperPanel.jsx";
import "./app-layout.css";

const SESSION_KEY = "dar_session_id";

const emptyTurn = () => ({
  id: `turn-${Date.now()}`,
  taskId: "",
  prompt: "",
  interactionMode: null,
  roomPlan: null,
  ambiguity: null,
  context: null,
  queries: [],
  searchResults: [],
  evidenceItems: [],
  errors: [],
  agents: [],
  agentStatuses: {},
  timeline: [],
  memories: [],
  timings: [],
  rawEvents: [],
  sourcesOpen: false,
});

const initialState = {
  sessionId: "",
  taskId: "",
  running: false,
  developerMode: false,
  transcript: [],
  activeTurn: null,
  interactionMode: null,
  roomPlan: null,
  ambiguity: null,
  context: null,
  queries: [],
  searchResults: [],
  evidenceItems: [],
  errors: [],
  agents: [],
  agentStatuses: {},
  timeline: [],
  memories: [],
  finalAnswer: "",
  rawEvents: [],
  timings: [],
  userInput: "",
  sourcesOpen: false,
  discussionOpen: false,
};

export default function App() {
  const [state, setState] = useState(initialState);
  const [inputValue, setInputValue] = useState("");
  const [composerValue, setComposerValue] = useState("");
  const [clarifyReply, setClarifyReply] = useState("");
  const socketRef = useRef(null);

  const view = useMemo(() => {
    if (state.developerMode) return "developer";
    if (!state.sessionId && !state.running && state.transcript.length === 0) return "home";
    if (state.interactionMode?.mode === "clarify" && state.finalAnswer && !state.running) return "clarify";
    if (state.sessionId || state.running || state.transcript.length > 0) return "chat";
    return "home";
  }, [state]);

  async function ensureSession() {
    if (state.sessionId) return state.sessionId;
    const stored = localStorage.getItem(SESSION_KEY);
    if (stored) {
      setState((current) => ({ ...current, sessionId: stored }));
      return stored;
    }
    const created = await createSession();
    localStorage.setItem(SESSION_KEY, created.session_id);
    setState((current) => ({ ...current, sessionId: created.session_id }));
    return created.session_id;
  }

  async function sendMessage(prompt, { resetTranscript = false } = {}) {
    const trimmed = prompt.trim();
    if (!trimmed) return;

    socketRef.current?.close();
    setClarifyReply("");

    try {
      let sessionId = state.sessionId;
      if (resetTranscript || !sessionId) {
        const created = await createSession(trimmed.slice(0, 80));
        sessionId = created.session_id;
        localStorage.setItem(SESSION_KEY, sessionId);
      } else {
        sessionId = await ensureSession();
      }

      const turn = {
        ...emptyTurn(),
        prompt: trimmed,
        timeline: [
          {
            id: `system-${Date.now()}`,
            speakerType: "system",
            name: "Coordinator",
            role: "Room",
            badge: "opening",
            content: "Creating the right agent room for your question.",
          },
        ],
      };

      setState((current) => ({
        ...current,
        sessionId,
        running: true,
        finalAnswer: "",
        discussionOpen: false,
        userInput: trimmed,
        activeTurn: turn,
        transcript: resetTranscript
          ? [{ id: `user-${Date.now()}`, role: "user", content: trimmed }]
          : [...current.transcript, { id: `user-${Date.now()}`, role: "user", content: trimmed }],
        taskId: "",
        interactionMode: null,
        roomPlan: null,
        ambiguity: null,
        context: null,
        queries: [],
        searchResults: [],
        evidenceItems: [],
        errors: [],
        agents: [],
        agentStatuses: {},
        timeline: turn.timeline,
        memories: [],
        timings: [],
        rawEvents: [],
        sourcesOpen: false,
      }));

      const { task_id: taskId } = await postSessionMessage(sessionId, trimmed);
      setState((current) => ({
        ...current,
        taskId,
        activeTurn: current.activeTurn ? { ...current.activeTurn, taskId } : current.activeTurn,
      }));

      socketRef.current = connectTaskSocket(
        taskId,
        (message) => setState((current) => reduceMessage(current, message)),
        () => setState((current) => ({ ...current, running: false }))
      );
    } catch (error) {
      setState((current) => ({
        ...current,
        running: false,
        errors: [
          ...current.errors,
          { stage: "task_creation", level: "error", message: error.message, details: "" },
        ],
      }));
    }
  }

  function handleRun() {
    sendMessage(inputValue, { resetTranscript: true });
  }

  function handleSendFollowUp() {
    const value = composerValue;
    setComposerValue("");
    sendMessage(value);
  }

  function handleNewChat() {
    socketRef.current?.close();
    localStorage.removeItem(SESSION_KEY);
    setInputValue("");
    setComposerValue("");
    setClarifyReply("");
    setState((current) => ({ ...initialState, developerMode: current.developerMode }));
  }

  function handleClarifyContinue() {
    const combined = `${state.userInput}\n\nClarification: ${clarifyReply.trim()}`;
    setComposerValue("");
    sendMessage(combined);
  }

  if (view === "developer") {
    return (
      <DeveloperPanel
        taskId={state.taskId}
        interactionMode={state.interactionMode}
        roomPlan={state.roomPlan}
        ambiguity={state.ambiguity}
        context={state.context}
        queries={state.queries}
        sources={state.searchResults}
        evidenceItems={state.evidenceItems}
        errors={state.errors}
        rawEvents={state.rawEvents}
        timings={state.timings}
        onReturn={() => setState((current) => ({ ...current, developerMode: false }))}
      />
    );
  }

  if (view === "home") {
    return (
      <HomeAsk
        value={inputValue}
        onChange={setInputValue}
        onRun={handleRun}
        running={state.running}
        onOpenDeveloper={() => setState((current) => ({ ...current, developerMode: true }))}
      />
    );
  }

  return (
    <div className="workspace atmospheric">
      <TopBar
        onNewQuestion={handleNewChat}
        developerMode={state.developerMode}
        onToggleDeveloper={() => setState((current) => ({ ...current, developerMode: !current.developerMode }))}
      />

      <main className="workspace-main">
        {view === "clarify" && (
          <ClarificationView
            question={state.finalAnswer}
            value={clarifyReply}
            onChange={setClarifyReply}
            onContinue={handleClarifyContinue}
            running={state.running}
          />
        )}

        {view === "chat" && (
          <ChatView
            transcript={state.transcript}
            activeTurn={state.activeTurn}
            composerValue={composerValue}
            onComposerChange={setComposerValue}
            onSend={handleSendFollowUp}
            running={state.running}
            discussionOpen={state.discussionOpen}
            onToggleDiscussion={() => setState((current) => ({ ...current, discussionOpen: !current.discussionOpen }))}
            sourcesOpen={state.sourcesOpen}
            onToggleSources={() => setState((current) => ({ ...current, sourcesOpen: !current.sourcesOpen }))}
          />
        )}
      </main>
    </div>
  );
}

function reduceMessage(state, message) {
  const nextState = {
    ...state,
    rawEvents: [...state.rawEvents, message],
  };
  const { type, payload } = message;
  const patchActive = (patch) => {
    if (!nextState.activeTurn) return;
    nextState.activeTurn = { ...nextState.activeTurn, ...patch };
  };

  switch (type) {
    case "interaction_mode": {
      nextState.interactionMode = payload;
      const modeLabels = {
        direct: "Answering directly — no agent room needed.",
        clarify: "Need a bit more clarity before continuing.",
        think: "Thinking it through with a temporary agent room (no web search).",
        research: "Gathering evidence first, then opening an agent room.",
      };
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage(
          "Coordinator",
          "Interaction Mode",
          payload.mode || "mode",
          modeLabels[payload.mode] || payload.reason || "Choosing how to respond."
        ),
      ];
      nextState.timeline = timeline;
      patchActive({ interactionMode: payload, timeline });
      if (payload.needs_web) nextState.sourcesOpen = false;
      return nextState;
    }
    case "clarification": {
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage("Coordinator", "Clarification", "clarify", payload.question),
      ];
      nextState.timeline = timeline;
      patchActive({ timeline });
      return nextState;
    }
    case "ambiguity_detection": {
      nextState.ambiguity = payload;
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage(
          "Skeptic",
          "Ambiguity Checker",
          "clarification",
          payload.ambiguity_detected
            ? `Possible ambiguity detected. Most likely meaning: ${payload.likely_meaning}.`
            : `Meaning looks clear enough to proceed: ${payload.likely_meaning}.`
        ),
      ];
      nextState.timeline = timeline;
      patchActive({ ambiguity: payload, timeline });
      return nextState;
    }
    case "search_query": {
      const queries = [...(nextState.activeTurn?.queries || nextState.queries), payload.query];
      nextState.queries = queries;
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage("Researcher", "Web Research", "research", `Searching the web for: ${payload.query}`),
      ];
      nextState.timeline = timeline;
      patchActive({ queries, timeline });
      return nextState;
    }
    case "search_result": {
      const searchResults = [...(nextState.activeTurn?.searchResults || nextState.searchResults), payload];
      nextState.searchResults = searchResults;
      patchActive({ searchResults });
      return nextState;
    }
    case "evidence_item": {
      const evidenceItems = [...(nextState.activeTurn?.evidenceItems || nextState.evidenceItems), payload];
      nextState.evidenceItems = evidenceItems;
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage("Researcher", "Evidence Reader", "research", payload.claim),
      ];
      nextState.timeline = timeline;
      patchActive({ evidenceItems, timeline });
      return nextState;
    }
    case "context_detected":
      nextState.context = payload;
      patchActive({ context: payload });
      return nextState;
    case "room_plan": {
      nextState.roomPlan = payload;
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage(
          "Coordinator",
          "Room Plan",
          "plan",
          `Opening ${payload.agent_count} agents · ${payload.proposal_rounds} proposal round` +
            (payload.reactive_rounds
              ? ` · ${payload.reactive_rounds} reactive (${payload.reactive_speakers} speakers)`
              : " · no reactive rounds")
        ),
      ];
      nextState.timeline = timeline;
      patchActive({ roomPlan: payload, timeline });
      return nextState;
    }
    case "stage_timing":
      nextState.timings = [...state.timings, payload];
      return nextState;
    case "agent_created": {
      const agents = [...(nextState.activeTurn?.agents || nextState.agents), payload];
      const agentStatuses = {
        ...(nextState.activeTurn?.agentStatuses || nextState.agentStatuses),
        [payload.agent_name]: "waiting",
      };
      nextState.agents = agents;
      nextState.agentStatuses = agentStatuses;
      patchActive({ agents, agentStatuses });
      return nextState;
    }
    case "agent_event": {
      const agents = nextState.activeTurn?.agents || nextState.agents;
      const agentStatuses = Object.fromEntries(
        agents.map((agent) => [
          agent.agent_name,
          agent.agent_name === payload.agent_name ? "speaking" : "waiting",
        ])
      );
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        {
          id: `${payload.agent_name}-${payload.round_number}-${(nextState.activeTurn?.timeline || nextState.timeline).length}`,
          speakerType: "agent",
          name: payload.agent_name,
          role: payload.agent_role,
          badge: payload.event_type,
          roundNumber: payload.round_number,
          content: payload.content,
        },
      ];
      nextState.agentStatuses = agentStatuses;
      nextState.timeline = timeline;
      patchActive({ agentStatuses, timeline });
      return nextState;
    }
    case "memory_saved":
      // Persist in developer rawEvents only — do not surface lessons in the user chat UI.
      return nextState;
    case "final_answer": {
      const timeline = nextState.activeTurn?.timeline || nextState.timeline;
      const agentStatuses = Object.fromEntries(
        (nextState.activeTurn?.agents || nextState.agents).map((agent) => [agent.agent_name, "done"])
      );
      nextState.finalAnswer = payload.answer;
      nextState.running = false;
      nextState.agentStatuses = agentStatuses;
      nextState.timeline = timeline;
      nextState.transcript = [
        ...nextState.transcript,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: payload.answer,
          prompt: nextState.activeTurn?.prompt || nextState.userInput,
          timeline,
          agentStatuses,
        },
      ];
      nextState.activeTurn = null;
      return nextState;
    }
    case "error": {
      nextState.errors = [...state.errors, payload];
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage("System", "Notice", "error", friendlyError(payload)),
      ];
      nextState.timeline = timeline;
      patchActive({ timeline, errors: nextState.errors });
      return nextState;
    }
    case "research_notice": {
      const timeline = [
        ...(nextState.activeTurn?.timeline || nextState.timeline),
        makeSystemMessage("System", "Research", "notice", friendlyNotice(payload)),
      ];
      nextState.timeline = timeline;
      patchActive({ timeline });
      return nextState;
    }
    default:
      return nextState;
  }
}

function makeSystemMessage(name, role, badge, content) {
  return {
    id: `${name}-${badge}-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`,
    speakerType: "system",
    name,
    role,
    badge,
    content,
  };
}

function friendlyError(payload) {
  if (payload.stage === "web_search") {
    const detail = payload.details ? ` (${payload.details})` : "";
    return `Web research: ${payload.message || "hit a problem"}${detail}`;
  }
  if (payload.stage === "page_fetch") {
    return "Some source pages could not be opened, so the discussion may rely on fewer sources.";
  }
  if (payload.stage === "evidence_extraction") {
    return payload.message || "The system found pages but could not extract enough evidence from some of them.";
  }
  return payload.message || "Something went wrong while running the agent room.";
}

function friendlyNotice(payload) {
  if (payload.stage === "web_search") {
    return payload.message || "Using an alternate search path.";
  }
  if (payload.stage === "evidence_extraction") {
    return payload.message || "Using search snippets as supporting evidence.";
  }
  return payload.message || "Research note.";
}
