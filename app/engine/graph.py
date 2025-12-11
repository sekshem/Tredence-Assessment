"""
Graph structure and GraphRunner for executing workflows.
"""

import asyncio
import logging
import time
import traceback
import uuid
from datetime import datetime, timezone
from typing import Any

from app.constants import (
    EDGE_TYPE_CONDITIONAL,
    ERROR_MAX_ITERATIONS_EXCEEDED,
    ERROR_NODE_EXECUTION_ERROR,
    EVENT_TYPE_ERROR,
    EVENT_TYPE_FINISH,
    EVENT_TYPE_LOG,
    EVENT_TYPE_START,
    RUN_STATUS_CANCELLED,
    RUN_STATUS_COMPLETED,
    RUN_STATUS_FAILED,
    RUN_STATUS_PENDING,
    RUN_STATUS_RUNNING,
    STATE_KEY_STOP,
)
from app.engine.evaluator import SafeEvaluator
from app.engine.node import Node

logger = logging.getLogger(__name__)


class Graph:
    """
    Graph structure representing nodes and edges.

    Assignment requirement: Graph with nodes, edges, branching, and looping.
    """

    def __init__(
        self,
        graph_id: str,
        name: str,
        nodes: dict[str, Node],
        edges: dict[str, Any],
        start_node: str,
        max_iterations: int | None = None,
    ):
        """
        Initialize graph.

        Args:
            graph_id: Unique graph identifier
            name: Graph name
            nodes: Dictionary mapping node names to Node instances
            edges: Dictionary mapping node names to next nodes or conditional edges
            start_node: Name of the starting node
            max_iterations: Maximum loop iterations (None = use config default)
        """
        self.graph_id = graph_id
        self.name = name
        self.nodes = nodes
        self.edges = edges
        self.start_node = start_node
        self.max_iterations = max_iterations

    def validate(self) -> None:
        """
        Validate graph structure.

        Raises:
            ValueError: If graph is invalid
        """
        if self.start_node not in self.nodes:
            raise ValueError(f"Start node '{self.start_node}' not found in nodes")

        # Validate edges reference existing nodes
        for node_name, edge_target in self.edges.items():
            if node_name not in self.nodes and node_name != "end":
                raise ValueError(f"Edge from unknown node: {node_name}")

            if isinstance(edge_target, dict) and edge_target.get("type") == EDGE_TYPE_CONDITIONAL:
                cases = edge_target.get("cases", [])
                for case in cases:
                    next_node = case.get("next")
                    if next_node not in self.nodes and next_node != "end":
                        raise ValueError(
                            f"Conditional edge references unknown node: {next_node}"
                        )
            elif isinstance(edge_target, str):
                if edge_target not in self.nodes and edge_target != "end":
                    raise ValueError(f"Edge to unknown node: {edge_target}")

    def get_next_node(self, current_node: str, state: dict[str, Any]) -> str | None:
        """
        Get next node based on current node and state.

        Assignment requirement: Branching based on state conditions.

        Args:
            current_node: Current node name
            state: Current state dictionary

        Returns:
            Next node name or None if end
        """
        if current_node not in self.edges:
            return None

        edge_target = self.edges[current_node]

        # Unconditional edge
        if isinstance(edge_target, str):
            return edge_target if edge_target != "end" else None

        # Conditional edge
        if isinstance(edge_target, dict) and edge_target.get("type") == EDGE_TYPE_CONDITIONAL:
            cases = edge_target.get("cases", [])
            for case in cases:
                try:
                    condition = case.get("cond", "")
                    if SafeEvaluator.evaluate(condition, state):
                        next_node = case.get("next")
                        return next_node if next_node != "end" else None
                except Exception as e:
                    logger.warning(f"Error evaluating condition '{condition}': {e}")
                    continue

            # Default case
            default = edge_target.get("default")
            if default:
                return default if default != "end" else None

        return None


class GraphRunner:
    """
    Executes graphs with state management and logging.

    Assignment requirement: Async execution, background tasks, state tracking.
    """

    def __init__(self, tool_registry: Any, storage: Any, max_iterations: int = 5):
        """
        Initialize graph runner.

        Args:
            tool_registry: ToolRegistry instance
            storage: Storage instance for persisting runs
            max_iterations: Default max loop iterations
        """
        self.tool_registry = tool_registry
        self.storage = storage
        self.max_iterations = max_iterations
        self._running_tasks: dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    async def run(
        self,
        graph: Graph,
        initial_state: dict[str, Any],
        run_id: str | None = None,
        background: bool = False,
    ) -> dict[str, Any]:
        """
        Run a graph with initial state.

        Args:
            graph: Graph instance to run
            initial_state: Initial state dictionary
            run_id: Optional run ID (generated if not provided)
            background: If True, run in background and return immediately

        Returns:
            Run response with run_id and initial state
        """
        if run_id is None:
            run_id = str(uuid.uuid4())

        # Create run record
        run_record = {
            "run_id": run_id,
            "graph_id": graph.graph_id,
            "status": RUN_STATUS_PENDING,
            "state": initial_state.copy(),
            "current_node": None,
            "execution_log": [],
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "iterations": 0,
        }

        await self.storage.save_run(run_record)

        if background:
            # Start background task
            task = asyncio.create_task(self._execute_graph(graph, run_id))
            async with self._lock:
                self._running_tasks[run_id] = task

            return {
                "run_id": run_id,
                "graph_id": graph.graph_id,
                "status": RUN_STATUS_PENDING,
                "state": initial_state,
            }

        # Run synchronously
        try:
            result = await self._execute_graph(graph, run_id)
            return result
        except Exception as e:
            logger.error(f"Error running graph {graph.graph_id}: {e}")
            await self._update_run_status(run_id, RUN_STATUS_FAILED, error=str(e))
            raise

    async def _execute_graph(self, graph: Graph, run_id: str) -> dict[str, Any]:
        """
        Execute graph and update run record.

        Assignment requirement: Looping with max iteration protection.
        """
        max_iterations = graph.max_iterations or self.max_iterations
        iterations = 0
        node_visit_count: dict[str, int] = {}

        await self._update_run_status(run_id, RUN_STATUS_RUNNING)
        await self._log_event(run_id, None, EVENT_TYPE_LOG, message="Graph execution started")

        current_node_name = graph.start_node
        run_record = await self.storage.get_run(run_id)
        state = run_record["state"].copy()

        try:
            while current_node_name and iterations < max_iterations:
                # Check for stop marker
                if state.get(STATE_KEY_STOP):
                    await self._log_event(
                        run_id, current_node_name, EVENT_TYPE_LOG, message="Stop marker detected"
                    )
                    break

                # Check for cancellation
                if run_id in self._running_tasks:
                    task = self._running_tasks.get(run_id)
                    if task and task.cancelled():
                        await self._update_run_status(run_id, RUN_STATUS_CANCELLED)
                        return await self._get_run_response(run_id)

                node = graph.nodes.get(current_node_name)
                if not node:
                    raise ValueError(f"Node '{current_node_name}' not found")

                # Track node visits for loop detection
                node_visit_count[current_node_name] = node_visit_count.get(current_node_name, 0) + 1

                # Execute node
                start_time = time.time()
                await self._log_event(
                    run_id, current_node_name, EVENT_TYPE_START, message=f"Executing {current_node_name}"
                )

                try:
                    new_state = await node.execute(state, self.tool_registry)
                    state.update(new_state)

                    duration_ms = (time.time() - start_time) * 1000
                    await self._log_event(
                        run_id,
                        current_node_name,
                        EVENT_TYPE_FINISH,
                        duration_ms=duration_ms,
                        message=f"Completed {current_node_name}",
                    )

                except Exception as e:
                    duration_ms = (time.time() - start_time) * 1000
                    error_msg = f"Error in node {current_node_name}: {str(e)}"
                    error_trace = traceback.format_exc()

                    await self._log_event(
                        run_id,
                        current_node_name,
                        EVENT_TYPE_ERROR,
                        duration_ms=duration_ms,
                        message=error_msg,
                        error=error_trace,
                    )

                    await self._update_run_status(run_id, RUN_STATUS_FAILED, error=error_msg)
                    raise

                # Update run record with current state
                await self._update_run_state(run_id, state, current_node_name)

                # Get next node
                next_node = graph.get_next_node(current_node_name, state)

                if next_node is None:
                    # End of graph
                    break

                # Check if we're looping back
                if next_node == graph.start_node:
                    iterations += 1
                    await self._log_event(
                        run_id,
                        None,
                        EVENT_TYPE_LOG,
                        message=f"Loop iteration {iterations}/{max_iterations}",
                    )

                current_node_name = next_node

            if iterations >= max_iterations:
                error_msg = f"Maximum iterations ({max_iterations}) exceeded"
                await self._log_event(run_id, None, EVENT_TYPE_ERROR, message=error_msg)
                await self._update_run_status(run_id, RUN_STATUS_FAILED, error=error_msg)
                raise ValueError(ERROR_MAX_ITERATIONS_EXCEEDED)

            # Execution completed
            await self._update_run_status(run_id, RUN_STATUS_COMPLETED)
            await self._log_event(run_id, None, EVENT_TYPE_LOG, message="Graph execution completed")

            return await self._get_run_response(run_id)

        except Exception as e:
            await self._update_run_status(run_id, RUN_STATUS_FAILED, error=str(e))
            raise

        finally:
            # Clean up task reference
            async with self._lock:
                self._running_tasks.pop(run_id, None)

    async def get_state(self, run_id: str) -> dict[str, Any] | None:
        """Get current state of a run."""
        return await self._get_run_response(run_id)

    async def stop_run(self, run_id: str) -> bool:
        """
        Stop a running graph execution.

        Args:
            run_id: Run ID to stop

        Returns:
            True if run was stopped, False if not found or already finished
        """
        async with self._lock:
            task = self._running_tasks.get(run_id)
            if task and not task.done():
                task.cancel()
                await self._update_run_status(run_id, RUN_STATUS_CANCELLED)
                return True

        run_record = await self.storage.get_run(run_id)
        if run_record and run_record["status"] == RUN_STATUS_RUNNING:
            await self._update_run_status(run_id, RUN_STATUS_CANCELLED)
            return True

        return False

    async def _update_run_status(
        self, run_id: str, status: str, error: str | None = None
    ) -> None:
        """Update run status."""
        run_record = await self.storage.get_run(run_id)
        if run_record:
            run_record["status"] = status
            run_record["updated_at"] = datetime.now(timezone.utc)
            if error:
                run_record["error"] = error
            await self.storage.save_run(run_record)

    async def _update_run_state(
        self, run_id: str, state: dict[str, Any], current_node: str | None
    ) -> None:
        """Update run state and current node."""
        run_record = await self.storage.get_run(run_id)
        if run_record:
            run_record["state"] = state.copy()
            run_record["current_node"] = current_node
            run_record["updated_at"] = datetime.now(timezone.utc)
            await self.storage.save_run(run_record)

    async def _log_event(
        self,
        run_id: str,
        node: str | None,
        event_type: str,
        duration_ms: float | None = None,
        message: str | None = None,
        error: str | None = None,
    ) -> None:
        """Log execution event."""
        event = {
            "timestamp": datetime.now(timezone.utc),
            "run_id": run_id,
            "node": node,
            "event_type": event_type,
            "duration_ms": duration_ms,
            "message": message,
            "error": error,
        }

        run_record = await self.storage.get_run(run_id)
        if run_record:
            run_record["execution_log"].append(event)
            await self.storage.save_run(run_record)

        # Also log to application logger
        log_msg = f"[{run_id}] {event_type}"
        if node:
            log_msg += f" node={node}"
        if message:
            log_msg += f" {message}"
        if duration_ms:
            log_msg += f" duration={duration_ms:.2f}ms"

        logger.info(log_msg)

    async def _get_run_response(self, run_id: str) -> dict[str, Any]:
        """Get run response dictionary."""
        run_record = await self.storage.get_run(run_id)
        if not run_record:
            return None

        return {
            "run_id": run_record["run_id"],
            "graph_id": run_record["graph_id"],
            "status": run_record["status"],
            "current_node": run_record.get("current_node"),
            "state": run_record["state"],
            "execution_log": run_record.get("execution_log", []),
            "created_at": run_record["created_at"],
            "updated_at": run_record["updated_at"],
        }

