"""In-process pub/sub for slot status changes (used by SSE stream)."""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any, Dict, Set


class EventBus:
    """Minimal asyncio fan-out broker keyed by lot_id.

    Producers call publish(lot_id, payload). Consumers obtain a queue via
    subscribe(lot_id) inside an async context manager. Designed for a single
    process; for multi-worker deployments use Redis pub/sub instead.
    """

    def __init__(self) -> None:
        self._subscribers: Dict[int, Set[asyncio.Queue]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def subscribe(self, lot_id: int) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=100)
        async with self._lock:
            self._subscribers[lot_id].add(queue)
        return queue

    async def unsubscribe(self, lot_id: int, queue: asyncio.Queue) -> None:
        async with self._lock:
            subs = self._subscribers.get(lot_id)
            if subs and queue in subs:
                subs.discard(queue)
                if not subs:
                    self._subscribers.pop(lot_id, None)

    async def publish(self, lot_id: int, payload: Dict[str, Any]) -> None:
        async with self._lock:
            subs = list(self._subscribers.get(lot_id, set()))
        for queue in subs:
            try:
                queue.put_nowait(payload)
            except asyncio.QueueFull:
                # Drop the oldest message and try again to keep the stream live.
                try:
                    queue.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    queue.put_nowait(payload)
                except asyncio.QueueFull:
                    continue

    def publish_threadsafe(self, lot_id: int, payload: Dict[str, Any]) -> None:
        """Schedule a publish from sync code (e.g. inside a sync FastAPI handler).

        Falls back silently if no running loop is available (e.g. during tests
        without SSE consumers).
        """
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(self.publish(lot_id, payload))


# Module-level singleton bus.
bus = EventBus()
