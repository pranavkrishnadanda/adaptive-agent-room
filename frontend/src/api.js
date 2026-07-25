const API_BASE = "http://localhost:8000";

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
