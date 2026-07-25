from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from adaptive_agent_room.config import load_config
from adaptive_agent_room.runtime.task_runner import TaskRunner
from adaptive_agent_room.runtime.websocket_manager import WebSocketManager


class TaskRequest(BaseModel):
    user_input: str


config = load_config()
task_runner = TaskRunner(config)
websocket_manager = WebSocketManager()
app = FastAPI(title="Dynamic Agent Room")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/tasks")
async def create_task(request: TaskRequest) -> dict[str, str]:
    user_input = request.user_input.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="user_input is required")
    task_id = await task_runner.create_task(user_input)
    asyncio.create_task(task_runner.run_task(task_id, user_input, websocket_manager.broadcast))
    return {"task_id": str(task_id)}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.websocket("/ws/tasks/{task_id}")
async def task_websocket(websocket: WebSocket, task_id: str) -> None:
    await websocket_manager.connect(task_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect(task_id, websocket)
