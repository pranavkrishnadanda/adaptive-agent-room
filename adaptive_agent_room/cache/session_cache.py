from __future__ import annotations

import json
from typing import Any

from adaptive_agent_room.logging_utils import get_logger


logger = get_logger("session_cache")

DEFAULT_TTL_SECONDS = 60 * 60 * 24
MAX_CACHED_MESSAGES = 40


class SessionCache:
    """Valkey/Redis hot cache for active session transcripts. Degrades to no-op when unavailable."""

    def __init__(self, url: str = "") -> None:
        self.url = (url or "").strip()
        self._client = None
        self._unavailable = False
        if self.url:
            self._connect()

    def _connect(self) -> None:
        try:
            import redis

            client = redis.Redis.from_url(self.url, decode_responses=True, socket_connect_timeout=1.5)
            client.ping()
            self._client = client
            self._unavailable = False
            logger.info("Valkey connected url=%s", self.url)
        except Exception as exc:
            self._client = None
            self._unavailable = True
            logger.warning("Valkey unavailable — using Postgres only (%s)", exc)

    def get_messages(self, session_id: int) -> list[dict[str, Any]] | None:
        """Return cached messages, or None on miss/unavailable."""
        client = self._ensure_client()
        if client is None:
            return None
        key = self._messages_key(session_id)
        try:
            raw = client.get(key)
            if not raw:
                logger.debug("session_cache=miss session=%s", session_id)
                return None
            data = json.loads(raw)
            if not isinstance(data, list):
                return None
            client.expire(key, DEFAULT_TTL_SECONDS)
            logger.debug("session_cache=hit session=%s count=%s", session_id, len(data))
            return data
        except Exception as exc:
            logger.warning("session_cache get failed session=%s err=%s", session_id, exc)
            self._unavailable = True
            self._client = None
            return None

    def set_messages(self, session_id: int, messages: list[dict[str, Any]]) -> None:
        client = self._ensure_client()
        if client is None:
            return
        key = self._messages_key(session_id)
        payload = messages[-MAX_CACHED_MESSAGES:]
        try:
            client.set(key, json.dumps(payload, default=str), ex=DEFAULT_TTL_SECONDS)
            logger.debug("session_cache=set session=%s count=%s", session_id, len(payload))
        except Exception as exc:
            logger.warning("session_cache set failed session=%s err=%s", session_id, exc)
            self._unavailable = True
            self._client = None

    def clear(self, session_id: int) -> None:
        client = self._ensure_client()
        if client is None:
            return
        try:
            client.delete(self._messages_key(session_id), self._meta_key(session_id))
        except Exception:
            pass

    def set_turn_status(self, session_id: int, status: str, task_id: int | None = None) -> None:
        client = self._ensure_client()
        if client is None:
            return
        try:
            client.set(
                self._meta_key(session_id),
                json.dumps({"status": status, "task_id": task_id}),
                ex=DEFAULT_TTL_SECONDS,
            )
        except Exception:
            pass

    def _ensure_client(self):
        if self._client is not None:
            return self._client
        if self._unavailable or not self.url:
            return None
        self._connect()
        return self._client

    @staticmethod
    def _messages_key(session_id: int) -> str:
        return f"session:{session_id}:messages"

    @staticmethod
    def _meta_key(session_id: int) -> str:
        return f"session:{session_id}:meta"
