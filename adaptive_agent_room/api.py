from __future__ import annotations

import asyncio

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from adaptive_agent_room.config import load_config
from adaptive_agent_room.logging_utils import clip, get_logger, setup_logging
from adaptive_agent_room.runtime.task_runner import TaskRunner
from adaptive_agent_room.runtime.websocket_manager import WebSocketManager


class TaskRequest(BaseModel):
    user_input: str


class SessionCreateRequest(BaseModel):
    title: str = ""


class SessionMessageRequest(BaseModel):
    user_input: str = Field(min_length=1)


setup_logging()
logger = get_logger("api")

config = load_config()
task_runner = TaskRunner(config)
websocket_manager = WebSocketManager()
app = FastAPI(title="Dynamic Agent Room")

logger.info(
    "Backend ready provider=%s model=%s max_agents=%s max_rounds=%s valkey=%s",
    config.llm_provider,
    config.llm_model,
    config.max_agents,
    config.max_rounds,
    "configured" if config.valkey_url else "off",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/sessions")
async def create_session(request: SessionCreateRequest | None = None) -> dict:
    title = (request.title if request else "") or ""
    session = await asyncio.to_thread(task_runner.db.create_session, title)
    logger.info("session=%s created", session["id"])
    return {
        "session_id": str(session["id"]),
        "title": session.get("title") or "",
    }


@app.get("/sessions/{session_id}/messages")
async def get_session_messages(session_id: int) -> dict:
    if not await asyncio.to_thread(task_runner.db.session_exists, session_id):
        raise HTTPException(status_code=404, detail="session not found")
    messages = await asyncio.to_thread(task_runner.load_prior_messages, session_id)
    return {"session_id": str(session_id), "messages": messages}


@app.post("/sessions/{session_id}/messages")
async def post_session_message(session_id: int, request: SessionMessageRequest) -> dict:
    user_input = request.user_input.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="user_input is required")
    if not await asyncio.to_thread(task_runner.db.session_exists, session_id):
        raise HTTPException(status_code=404, detail="session not found")

    prior_messages = await asyncio.to_thread(task_runner.load_prior_messages, session_id)
    task_id = await task_runner.create_task(user_input, session_id=session_id)
    await asyncio.to_thread(
        task_runner.persist_session_message,
        session_id,
        "user",
        user_input,
        task_id,
    )
    # Title from first user message.
    if not prior_messages:
        await asyncio.to_thread(task_runner.db.touch_session, session_id, user_input)

    logger.info(
        "session=%s task=%s message input=%r prior_turns=%s",
        session_id,
        task_id,
        clip(user_input, 120),
        len(prior_messages),
    )
    asyncio.create_task(
        task_runner.run_task(
            task_id,
            user_input,
            websocket_manager.broadcast,
            session_id=session_id,
            prior_messages=prior_messages,
        )
    )
    return {
        "session_id": str(session_id),
        "task_id": str(task_id),
    }


@app.post("/tasks")
async def create_task(request: TaskRequest) -> dict[str, str]:
    """CLI/dev compatibility: one-shot task without requiring a session."""
    user_input = request.user_input.strip()
    if not user_input:
        raise HTTPException(status_code=400, detail="user_input is required")
    session = await asyncio.to_thread(task_runner.db.create_session, user_input[:80])
    session_id = int(session["id"])
    task_id = await task_runner.create_task(user_input, session_id=session_id)
    await asyncio.to_thread(
        task_runner.persist_session_message, session_id, "user", user_input, task_id
    )
    logger.info("task=%s created session=%s input=%r", task_id, session_id, clip(user_input, 120))
    asyncio.create_task(
        task_runner.run_task(
            task_id,
            user_input,
            websocket_manager.broadcast,
            session_id=session_id,
            prior_messages=[],
        )
    )
    return {"task_id": str(task_id), "session_id": str(session_id)}


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.websocket("/ws/tasks/{task_id}")
async def task_websocket(websocket: WebSocket, task_id: str) -> None:
    await websocket_manager.connect(task_id, websocket)
    logger.debug("ws connected task=%s", task_id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        websocket_manager.disconnect(task_id, websocket)
        logger.debug("ws disconnected task=%s", task_id)
