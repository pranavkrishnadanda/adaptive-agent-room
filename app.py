from __future__ import annotations

import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from models import AppConfig
from task_runner import TaskRunner
from websocket_manager import WebSocketManager


def load_config() -> AppConfig:
    env_path = Path(__file__).with_name(".env")
    load_dotenv(env_path if env_path.exists() else None)
    default_user = os.getenv("USER", "postgres")
    return AppConfig(
        database_url=os.getenv("DATABASE_URL", ""),
        postgres_db=os.getenv("POSTGRES_DB", "dynamic_agent_room"),
        postgres_user=os.getenv("POSTGRES_USER", default_user),
        postgres_password=os.getenv("POSTGRES_PASSWORD", ""),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=int(os.getenv("POSTGRES_PORT", "5432")),
        searxng_base_url=os.getenv("SEARXNG_BASE_URL", "http://localhost:8080"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "gemma2:2b"),
        max_agents=int(os.getenv("MAX_AGENTS", "5")),
        max_rounds=int(os.getenv("MAX_ROUNDS", "3")),
        max_events_context=int(os.getenv("MAX_EVENTS_CONTEXT", "10")),
        max_memory_writes=int(os.getenv("MAX_MEMORY_WRITES", "3")),
        max_queries=int(os.getenv("MAX_QUERIES", "5")),
        max_results_per_query=int(os.getenv("MAX_RESULTS_PER_QUERY", "5")),
        max_pages_to_fetch=int(os.getenv("MAX_PAGES_TO_FETCH", "5")),
    )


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


@app.websocket("/ws/tasks/{task_id}")
async def task_websocket(websocket: WebSocket, task_id: str) -> None:
    await websocket_manager.connect(task_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect(task_id, websocket)
