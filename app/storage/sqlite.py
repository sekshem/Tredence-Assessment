"""
SQLite storage implementation.
"""

import json
from datetime import datetime, timezone
from typing import Any

import aiosqlite

from app.config import settings
from app.storage.base import Storage


class SQLiteStorage(Storage):
    """SQLite-backed storage for graphs and runs."""

    def __init__(self, db_path: str | None = None):
        """
        Initialize SQLite storage.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path or settings.sqlite_url
        self._initialized = False

    async def _ensure_initialized(self) -> None:
        """Ensure database tables exist."""
        if self._initialized:
            return

        async with aiosqlite.connect(self.db_path) as db:
            # Create graphs table
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS graphs (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    definition TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

            # Create runs table
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS runs (
                    id TEXT PRIMARY KEY,
                    graph_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_node TEXT,
                    execution_log TEXT NOT NULL,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    iterations INTEGER DEFAULT 0
                )
                """
            )

            await db.commit()

        self._initialized = True

    def _serialize_for_db(self, data: Any) -> str:
        """Serialize data to JSON string for database storage."""
        return json.dumps(data, default=str)

    def _deserialize_from_db(self, data: str) -> Any:
        """Deserialize JSON string from database."""
        return json.loads(data)

    async def save_graph(self, graph_id: str, graph_data: dict[str, Any]) -> None:
        """Save a graph definition."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            definition_json = self._serialize_for_db(graph_data)
            created_at = graph_data.get("created_at", datetime.now(timezone.utc))

            await db.execute(
                """
                INSERT OR REPLACE INTO graphs (id, name, definition, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (graph_id, graph_data.get("name", ""), definition_json, created_at.isoformat()),
            )
            await db.commit()

    async def get_graph(self, graph_id: str) -> dict[str, Any] | None:
        """Get a graph definition."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT id, name, definition, created_at FROM graphs WHERE id = ?", (graph_id,)
            )
            row = await cursor.fetchone()
            if row:
                graph_data = self._deserialize_from_db(row["definition"])
                graph_data["graph_id"] = row["id"]
                graph_data["name"] = row["name"]
                graph_data["created_at"] = datetime.fromisoformat(row["created_at"])
                return graph_data
            return None

    async def list_graphs(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List graphs with pagination."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT id, name, definition, created_at FROM graphs ORDER BY created_at DESC LIMIT ? OFFSET ?",
                (limit, offset),
            )
            rows = await cursor.fetchall()
            graphs = []
            for row in rows:
                graph_data = self._deserialize_from_db(row["definition"])
                graph_data["graph_id"] = row["id"]
                graph_data["name"] = row["name"]
                graph_data["created_at"] = datetime.fromisoformat(row["created_at"])
                graphs.append(graph_data)
            return graphs

    async def save_run(self, run_data: dict[str, Any]) -> None:
        """Save a run record."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            run_id = run_data["run_id"]
            state_json = self._serialize_for_db(run_data.get("state", {}))
            execution_log_json = self._serialize_for_db(run_data.get("execution_log", []))
            created_at = run_data.get("created_at", datetime.now(timezone.utc))
            updated_at = run_data.get("updated_at", datetime.now(timezone.utc))

            await db.execute(
                """
                INSERT OR REPLACE INTO runs 
                (id, graph_id, state, status, current_node, execution_log, error, created_at, updated_at, iterations)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    run_id,
                    run_data.get("graph_id", ""),
                    state_json,
                    run_data.get("status", "pending"),
                    run_data.get("current_node"),
                    execution_log_json,
                    run_data.get("error"),
                    created_at.isoformat(),
                    updated_at.isoformat(),
                    run_data.get("iterations", 0),
                ),
            )
            await db.commit()

    async def get_run(self, run_id: str) -> dict[str, Any] | None:
        """Get a run record."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM runs WHERE id = ?", (run_id,)
            )
            row = await cursor.fetchone()
            if row:
                return {
                    "run_id": row["id"],
                    "graph_id": row["graph_id"],
                    "status": row["status"],
                    "state": self._deserialize_from_db(row["state"]),
                    "current_node": row["current_node"],
                    "execution_log": self._deserialize_from_db(row["execution_log"]),
                    "error": row["error"],
                    "created_at": datetime.fromisoformat(row["created_at"]),
                    "updated_at": datetime.fromisoformat(row["updated_at"]),
                    "iterations": row["iterations"] or 0,
                }
            return None

    async def list_runs(
        self, limit: int = 100, offset: int = 0, graph_id: str | None = None
    ) -> list[dict[str, Any]]:
        """List runs with pagination."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if graph_id:
                query = "SELECT * FROM runs WHERE graph_id = ? ORDER BY created_at DESC LIMIT ? OFFSET ?"
                params = (graph_id, limit, offset)
            else:
                query = "SELECT * FROM runs ORDER BY created_at DESC LIMIT ? OFFSET ?"
                params = (limit, offset)

            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            runs = []
            for row in rows:
                runs.append({
                    "run_id": row["id"],
                    "graph_id": row["graph_id"],
                    "status": row["status"],
                    "state": self._deserialize_from_db(row["state"]),
                    "current_node": row["current_node"],
                    "execution_log": self._deserialize_from_db(row["execution_log"]),
                    "error": row["error"],
                    "created_at": datetime.fromisoformat(row["created_at"]),
                    "updated_at": datetime.fromisoformat(row["updated_at"]),
                    "iterations": row["iterations"] or 0,
                })
            return runs

    async def delete_graph(self, graph_id: str) -> bool:
        """Delete a graph."""
        await self._ensure_initialized()

        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("DELETE FROM graphs WHERE id = ?", (graph_id,))
            await db.commit()
            return cursor.rowcount > 0

