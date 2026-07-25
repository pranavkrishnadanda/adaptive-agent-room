import { useRef, useState } from "react";
import { connectTaskSocket, createTask } from "./api";
import Header from "./components/Header.jsx";
import ChatInput from "./components/ChatInput.jsx";
import AgentStatusBar from "./components/AgentStatusBar.jsx";
import AgentTimeline from "./components/AgentTimeline.jsx";
import FinalAnswer from "./components/FinalAnswer.jsx";
import ResearchStatus from "./components/ResearchStatus.jsx";
import MemoryNotice from "./components/MemoryNotice.jsx";
import DeveloperPanel from "./components/DeveloperPanel.jsx";

const initialState = {
  taskId: "",
  running: false,
  developerMode: false,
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
};

export default function App() {
  const [state, setState] = useState(initialState);
  const [inputValue, setInputValue] = useState("");
  const socketRef = useRef(null);

  async function handleRun() {
    const trimmed = inputValue.trim();
    if (!trimmed) return;

    socketRef.current?.close();
    setState({ ...initialState, running: true, developerMode: state.developerMode, userInput: trimmed });

    try {
      const { task_id: taskId } = await createTask(trimmed);
      setState((current) => ({
        ...current,
        taskId,
        timeline: [
          {
            id: `system-${Date.now()}`,
            speakerType: "system",
            name: "System",
            role: "Room Coordinator",
            badge: "room",
            content: "Creating the right agent room for your question.",
          },
        ],
      }));

      socketRef.current = connectTaskSocket(
        taskId,
        (message) => {
          setState((current) => reduceMessage(current, message));
        },
        () => {
          setState((current) => ({ ...current, running: false }));
        }
      );
    } catch (error) {
      setState((current) => ({
        ...current,
        running: false,
        errors: [
          ...current.errors,
          {
            stage: "task_creation",
            level: "error",
            message: error.message,
            details: "",
          },
        ],
      }));
    }
  }

  function toggleDeveloperMode() {
    setState((current) => ({ ...current, developerMode: !current.developerMode }));
  }

  return (
    <div style={styles.page}>
      <div style={styles.shell}>
        <Header developerMode={state.developerMode} onToggleDeveloperMode={toggleDeveloperMode} />

        <div style={styles.mainColumn}>
          <ChatInput value={inputValue} onChange={setInputValue} onRun={handleRun} running={state.running} />

          <ResearchStatus
            running={state.running}
            searchResults={state.searchResults}
            evidenceItems={state.evidenceItems}
            queries={state.queries}
            errors={state.errors}
          />

          <AgentStatusBar agents={state.agents} statuses={state.agentStatuses} running={state.running} />

          <AgentTimeline timeline={state.timeline} running={state.running} />

          <MemoryNotice memories={state.memories} />

          <FinalAnswer answer={state.finalAnswer} running={state.running} />

          {state.developerMode && (
            <DeveloperPanel
              taskId={state.taskId}
              ambiguity={state.ambiguity}
              context={state.context}
              queries={state.queries}
              sources={state.searchResults}
              evidenceItems={state.evidenceItems}
              errors={state.errors}
              rawEvents={state.rawEvents}
            />
          )}
        </div>

      </div>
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
      const agents = [...state.agents, payload];
      const statuses = { ...state.agentStatuses, [payload.agent_name]: "waiting" };
      nextState.agents = agents;
      nextState.agentStatuses = statuses;
      return nextState;
    }
    case "agent_event": {
      const statuses = Object.fromEntries(
        state.agents.map((agent) => [agent.agent_name, agent.agent_name === payload.agent_name ? "speaking" : "waiting"])
      );
      nextState.agentStatuses = statuses;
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
      const doneStatuses = Object.fromEntries(state.agents.map((agent) => [agent.agent_name, "done"]));
      nextState.finalAnswer = payload.answer;
      nextState.running = false;
      nextState.agentStatuses = doneStatuses;
      return nextState;
    }
    case "error":
      nextState.errors = [...state.errors, payload];
      nextState.timeline = [
        ...nextState.timeline,
        makeSystemMessage("System", "Friendly Error", "error", friendlyError(payload)),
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

const styles = {
  page: {
    minHeight: "100vh",
    background: "linear-gradient(180deg, #08111f 0%, #0d1426 100%)",
    color: "#edf3ff",
    fontFamily: "Inter, system-ui, sans-serif",
  },
  shell: {
    maxWidth: 980,
    margin: "0 auto",
    padding: "24px 16px 140px",
  },
  mainColumn: {
    display: "flex",
    flexDirection: "column",
    gap: 16,
  },
};
