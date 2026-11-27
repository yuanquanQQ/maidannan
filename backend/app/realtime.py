from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from app.schemas import StageStateOut


def format_sse(event: str, data: dict[str, Any], event_id: int | None = None) -> str:
    lines: list[str] = []
    if event_id is not None:
        lines.append(f"id: {event_id}")
    lines.append(f"event: {event}")
    lines.append(f"data: {json.dumps(data, ensure_ascii=False, separators=(',', ':'))}")
    lines.append("")
    lines.append("")
    return "\n".join(lines)


class StageBroker:
    def __init__(self) -> None:
        self._subscribers: set[asyncio.Queue[str | None]] = set()
        self._version = 0
        self._lock = asyncio.Lock()

    @property
    def version(self) -> int:
        return self._version

    async def publish(self, state: StageStateOut | dict[str, Any]) -> None:
        payload = state.model_dump() if isinstance(state, StageStateOut) else dict(state)
        async with self._lock:
            self._version += 1
            payload["version"] = self._version
            message = format_sse("stage.updated", payload, event_id=self._version)
            for queue in list(self._subscribers):
                try:
                    queue.put_nowait(message)
                except asyncio.QueueFull:
                    self._subscribers.discard(queue)
                    try:
                        queue.get_nowait()
                    except asyncio.QueueEmpty:
                        pass
                    queue.put_nowait(None)

    async def subscribe(self) -> AsyncIterator[str]:
        queue: asyncio.Queue[str | None] = asyncio.Queue(maxsize=100)
        self._subscribers.add(queue)
        try:
            while True:
                try:
                    message = await asyncio.wait_for(queue.get(), timeout=20)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                if message is None:
                    break
                yield message
        finally:
            self._subscribers.discard(queue)


broker = StageBroker()