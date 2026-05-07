from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Condition, Lock
from typing import Any


@dataclass(frozen=True, slots=True)
class BrokerEvent:
    event_id: int
    created_at: str
    topic: str
    payload: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": int(self.event_id),
            "created_at": str(self.created_at),
            "topic": str(self.topic),
            "payload": dict(self.payload),
        }


class EventBroker:
    """Thread-safe event broker with replayable in-memory history."""

    def __init__(self, *, history_limit: int = 512) -> None:
        self._events: deque[BrokerEvent] = deque(maxlen=max(32, int(history_limit)))
        self._lock = Lock()
        self._condition = Condition(self._lock)
        self._next_event_id = 1

    def publish(self, topic: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        normalized_payload = dict(payload or {})
        with self._condition:
            event = BrokerEvent(
                event_id=int(self._next_event_id),
                created_at=datetime.now(timezone.utc).isoformat(),
                topic=str(topic or "").strip() or "service.event",
                payload=normalized_payload,
            )
            self._next_event_id += 1
            self._events.append(event)
            self._condition.notify_all()
            return event.to_dict()

    def list_since(self, after_event_id: int = 0, *, limit: int = 200) -> list[dict[str, Any]]:
        normalized_after = max(0, int(after_event_id))
        normalized_limit = max(1, int(limit))
        with self._lock:
            matched = [item.to_dict() for item in self._events if int(item.event_id) > normalized_after]
        if len(matched) > normalized_limit:
            return matched[-normalized_limit:]
        return matched

    def wait_for_next(self, after_event_id: int = 0, timeout: float = 1.0) -> dict[str, Any] | None:
        normalized_after = max(0, int(after_event_id))
        normalized_timeout = max(0.05, float(timeout))
        with self._condition:
            ready = next((item for item in self._events if int(item.event_id) > normalized_after), None)
            if ready is not None:
                return ready.to_dict()
            self._condition.wait(timeout=normalized_timeout)
            ready = next((item for item in self._events if int(item.event_id) > normalized_after), None)
            return ready.to_dict() if ready is not None else None
