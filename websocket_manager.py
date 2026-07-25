from __future__ import annotations

from collections import defaultdict

from fastapi import WebSocket


class WebSocketManager:
    def __init__(self) -> None:
        self.connections: dict[str, list[WebSocket]] = defaultdict(list)
        self.history: dict[str, list[dict]] = defaultdict(list)

    async def connect(self, task_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections[task_id].append(websocket)
        for message in self.history.get(task_id, []):
            await websocket.send_json(message)

    def disconnect(self, task_id: str, websocket: WebSocket) -> None:
        if task_id in self.connections and websocket in self.connections[task_id]:
            self.connections[task_id].remove(websocket)
            if not self.connections[task_id]:
                self.connections.pop(task_id, None)

    async def broadcast(self, message: dict) -> None:
        task_id = str(message["task_id"])
        self.history[task_id].append(message)
        stale: list[WebSocket] = []
        for websocket in self.connections.get(task_id, []):
            try:
                await websocket.send_json(message)
            except Exception:
                stale.append(websocket)
        for websocket in stale:
            self.disconnect(task_id, websocket)
