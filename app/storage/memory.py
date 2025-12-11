"""
In-memory storage implementation.
"""

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any

from app.config import settings
from app.storage.base import Storage


class MemoryStorage(Storage):
    """
    In-memory storage for graphs and runs.

    Includes TTL-based cleanup for old runs.
    """

    def __init__(self):
        """Initialize in-memory storage."""
        self._graphs: dict[str, dict[str, Any]] = {}
        self._runs: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()
        self._cleanup_task: asyncio.Task | None = None

    async def start_cleanup_task(self) -> None:
        """Start background cleanup task."""
        if self._cleanup_task is None or self._cleanup_task.done():
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop_cleanup_task(self) -> None:
        """Stop background cleanup task."""
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

    async def _cleanup_loop(self) -> None:
        """Periodically clean up old runs."""
        ttl_hours = settings.run_ttl_hours
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                await self._cleanup_old_runs(ttl_hours)
            except asyncio.CancelledError:
                break
            except Exception:
                # Continue on error
                pass

    async def _cleanup_old_runs(self, ttl_hours: int) -> None:
        """Remove runs older than TTL."""
        cutoff = datetime.now(timezone.utc) - timedelta(hours=ttl_hours)
        async with self._lock:
            to_remove = [
                run_id
                for run_id, run_data in self._runs.items()
                if run_data.get("created_at", datetime.now(timezone.utc)) < cutoff
            ]
            for run_id in to_remove:
                self._runs.pop(run_id, None)

    async def save_graph(self, graph_id: str, graph_data: dict[str, Any]) -> None:
        """Save a graph definition."""
        async with self._lock:
            self._graphs[graph_id] = graph_data.copy()

    async def get_graph(self, graph_id: str) -> dict[str, Any] | None:
        """Get a graph definition."""
        async with self._lock:
            return self._graphs.get(graph_id)

    async def list_graphs(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List graphs with pagination."""
        async with self._lock:
            graphs = list(self._graphs.values())
            # Sort by created_at descending
            graphs.sort(key=lambda g: g.get("created_at", datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
            return graphs[offset : offset + limit]

    async def save_run(self, run_data: dict[str, Any]) -> None:
        """Save a run record."""
        async with self._lock:
            run_id = run_data["run_id"]
            self._runs[run_id] = run_data.copy()

    async def get_run(self, run_id: str) -> dict[str, Any] | None:
        """Get a run record."""
        async with self._lock:
            return self._runs.get(run_id)

    async def list_runs(
        self, limit: int = 100, offset: int = 0, graph_id: str | None = None
    ) -> list[dict[str, Any]]:
        """List runs with pagination."""
        async with self._lock:
            runs = list(self._runs.values())
            if graph_id:
                runs = [r for r in runs if r.get("graph_id") == graph_id]
            # Sort by created_at descending
            runs.sort(key=lambda r: r.get("created_at", datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
            return runs[offset : offset + limit]

    async def delete_graph(self, graph_id: str) -> bool:
        """Delete a graph."""
        async with self._lock:
            if graph_id in self._graphs:
                del self._graphs[graph_id]
                return True
            return False

