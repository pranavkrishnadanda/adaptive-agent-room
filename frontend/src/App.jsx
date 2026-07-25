import { useMemo, useRef, useState } from "react";
import { connectTaskSocket, createTask } from "./api";
import HomeAsk from "./components/HomeAsk.jsx";
import TopBar from "./components/TopBar.jsx";
import RoomLive from "./components/RoomLive.jsx";
import AnswerView from "./components/AnswerView.jsx";
import ClarificationView from "./components/ClarificationView.jsx";
import DeveloperPanel from "./components/DeveloperPanel.jsx";
import "./app-layout.css";

const initialState = {
  taskId: "",
  running: false,
  developerMode: false,
  interactionMode: null,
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
  userInput: "",
  sourcesOpen: false,
};

export default function App() {
  const [state, setState] = useState(initialState);
  const [inputValue, setInputValue] = useState("");
  const [clarifyReply, setClarifyReply] = useState("");
  const socketRef = useRef(null);

  const view = useMemo(() => {
    if (state.developerMode) return "developer";
    if (!state.taskId && !state.running && !state.finalAnswer) return "home";
    if (state.interactionMode?.mode === "clarify" && state.finalAnswer) return "clarify";
    if (state.finalAnswer && !state.running) return "answer";
    return "room";
  }, [state]);

  async function startTask(prompt) {
    const trimmed = prompt.trim();
    if (!trimmed) return;

    socketRef.current?.close();
    setState((current) => ({
      ...initialState,
      running: true,
      developerMode: current.developerMode,
      userInput: trimmed,
      sourcesOpen: false,
    }));
    setClarifyReply("");

    try {
      const { task_id: taskId } = await createTask(trimmed);
      setState((current) => ({
        ...current,
        taskId,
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
        timeline: [
          ...current.timeline,
          makeSystemMessage("System", "Error", "error", error.message),
        ],
      }));
    }
  }

  function handleRun() {
    startTask(inputValue);
  }

  function handleNewQuestion() {
    socketRef.current?.close();
    setInputValue("");
    setClarifyReply("");
    setState((current) => ({ ...initialState, developerMode: current.developerMode }));
  }

  function handleFollowUp() {
    setInputValue("");
    setState((current) => ({
      ...initialState,
      developerMode: current.developerMode,
    }));
  }

  function handleClarifyContinue() {
    const combined = `${state.userInput}\n\nClarification: ${clarifyReply.trim()}`;
    setInputValue(combined);
    startTask(combined);
  }

  if (view === "developer") {
    return (
      <DeveloperPanel
        taskId={state.taskId}
        interactionMode={state.interactionMode}
        ambiguity={state.ambiguity}
        context={state.context}
        queries={state.queries}
        sources={state.searchResults}
        evidenceItems={state.evidenceItems}
        errors={state.errors}
        rawEvents={state.rawEvents}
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
        onNewQuestion={handleNewQuestion}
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

        {view === "room" && (
          <RoomLive
            interactionMode={state.interactionMode}
            agents={state.agents}
            agentStatuses={state.agentStatuses}
            timeline={state.timeline}
            sourcesOpen={state.sourcesOpen}
            onToggleSources={() => setState((current) => ({ ...current, sourcesOpen: !current.sourcesOpen }))}
            queries={state.queries}
            searchResults={state.searchResults}
            evidenceItems={state.evidenceItems}
            running={state.running}
          />
        )}

        {view === "answer" && (
          <AnswerView
            answer={state.finalAnswer}
            memories={state.memories}
            userInput={state.userInput}
            onFollowUp={handleFollowUp}
            onNewQuestion={handleNewQuestion}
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

  switch (type) {
    case "interaction_mode": {
      nextState.interactionMode = payload;
      const modeLabels = {
        direct: "Answering directly — no agent room needed.",
        clarify: "Need a bit more clarity before continuing.",
        think: "Thinking it through with a temporary agent room (no web search).",
        research: "Gathering evidence first, then opening an agent room.",
      };
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage(
          "Coordinator",
          "Interaction Mode",
          payload.mode || "mode",
          modeLabels[payload.mode] || payload.reason || "Choosing how to respond."
        ),
      ];
      if (payload.needs_web) nextState.sourcesOpen = false;
      return nextState;
    }
    case "clarification":
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage("Coordinator", "Clarification", "clarify", payload.question),
      ];
      return nextState;
    case "ambiguity_detection":
      nextState.ambiguity = payload;
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage(
          "Skeptic",
          "Ambiguity Checker",
          "clarification",
          payload.ambiguity_detected
            ? `Possible ambiguity detected. Most likely meaning: ${payload.likely_meaning}.`
            : `Meaning looks clear enough to proceed: ${payload.likely_meaning}.`
        ),
      ];
      return nextState;
    case "search_query":
      nextState.queries = [...state.queries, payload.query];
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage("Researcher", "Web Research", "research", `Searching the web for: ${payload.query}`),
      ];
      return nextState;
    case "search_result":
      nextState.searchResults = [...state.searchResults, payload];
      return nextState;
    case "evidence_item":
      nextState.evidenceItems = [...state.evidenceItems, payload];
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage("Researcher", "Evidence Reader", "research", payload.claim),
      ];
      return nextState;
    case "context_detected":
      nextState.context = payload;
      return nextState;
    case "agent_created": {
      nextState.agents = [...state.agents, payload];
      nextState.agentStatuses = { ...state.agentStatuses, [payload.agent_name]: "waiting" };
      return nextState;
    }
    case "agent_event": {
      nextState.agentStatuses = Object.fromEntries(
        state.agents.map((agent) => [
          agent.agent_name,
          agent.agent_name === payload.agent_name ? "speaking" : "waiting",
        ])
      );
      nextState.timeline = [
        ...nextState.timeline,
        {
          id: `${payload.agent_name}-${payload.round_number}-${state.timeline.length}`,
          speakerType: "agent",
          name: payload.agent_name,
          role: payload.agent_role,
          badge: payload.event_type,
          roundNumber: payload.round_number,
          content: payload.content,
        },
      ];
      return nextState;
    }
    case "memory_saved":
      nextState.memories = [...state.memories, payload];
      return nextState;
    case "final_answer": {
      nextState.finalAnswer = payload.answer;
      nextState.running = false;
      nextState.agentStatuses = Object.fromEntries(state.agents.map((agent) => [agent.agent_name, "done"]));
      return nextState;
    }
    case "error":
      nextState.errors = [...state.errors, payload];
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage("System", "Notice", "error", friendlyError(payload)),
      ];
      return nextState;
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
    return "Web research hit a problem, but the room will continue with what it can verify.";
  }
  if (payload.stage === "page_fetch") {
    return "Some source pages could not be opened, so the discussion may rely on fewer sources.";
  }
  if (payload.stage === "evidence_extraction") {
    return "The system found pages but could not extract enough evidence from some of them.";
  }
  return payload.message || "Something went wrong while running the agent room.";
}
