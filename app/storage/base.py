"""
Base storage interface.
"""

from abc import ABC, abstractmethod
from typing import Any


class Storage(ABC):
    """Abstract storage interface."""

    @abstractmethod
    async def save_graph(self, graph_id: str, graph_data: dict[str, Any]) -> None:
        """Save a graph definition."""
        pass

    @abstractmethod
    async def get_graph(self, graph_id: str) -> dict[str, Any] | None:
        """Get a graph definition."""
        pass

    @abstractmethod
    async def list_graphs(self, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """List graphs with pagination."""
        pass

    @abstractmethod
    async def save_run(self, run_data: dict[str, Any]) -> None:
        """Save a run record."""
        pass

    @abstractmethod
    async def get_run(self, run_id: str) -> dict[str, Any] | None:
        """Get a run record."""
        pass

    @abstractmethod
    async def list_runs(
        self, limit: int = 100, offset: int = 0, graph_id: str | None = None
    ) -> list[dict[str, Any]]:
        """List runs with pagination."""
        pass

    @abstractmethod
    async def delete_graph(self, graph_id: str) -> bool:
        """Delete a graph."""
        pass

