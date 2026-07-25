const API_BASE = "http://localhost:8000";

export async function createSession(title = "") {
  const response = await fetch(`${API_BASE}/sessions`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ title }),
  });
  if (!response.ok) {
    throw new Error(`Session creation failed: ${response.status}`);
  }
  return response.json();
}

export async function postSessionMessage(sessionId, userInput) {
  const response = await fetch(`${API_BASE}/sessions/${sessionId}/messages`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_input: userInput }),
  });
  if (!response.ok) {
    throw new Error(`Message failed: ${response.status}`);
  }
  return response.json();
}

/** @deprecated Prefer createSession + postSessionMessage for chat continuity. */
export async function createTask(userInput) {
  const response = await fetch(`${API_BASE}/tasks`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ user_input: userInput }),
  });

  if (!response.ok) {
    throw new Error(`Task creation failed: ${response.status}`);
  }

  return response.json();
}

export function connectTaskSocket(taskId, onMessage, onClose) {
  const socket = new WebSocket(`ws://localhost:8000/ws/tasks/${taskId}`);
  socket.onmessage = (event) => onMessage(JSON.parse(event.data));
  socket.onclose = () => onClose?.();
  socket.onerror = () => onClose?.();
  socket.onopen = () => socket.send("subscribe");
  return socket;
}
