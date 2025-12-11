"""
FastAPI route handlers.

Assignment requirement: POST /graph/create, POST /graph/run, GET /graph/state/{run_id}
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from app.constants import (
    ERROR_CODE_TOO_LARGE,
    ERROR_GRAPH_NOT_FOUND,
    ERROR_INVALID_GRAPH_DEFINITION,
    ERROR_RUN_NOT_FOUND,
    RUN_STATUS_COMPLETED,
)
from app.config import settings
from app.engine.graph import Graph, GraphRunner
from app.engine.node import Node
from app.models import (
    ErrorResponse,
    GraphCreateRequest,
    GraphCreateResponse,
    GraphsListResponse,
    HealthResponse,
    RunRequest,
    RunResponse,
    RunStateResponse,
    RunsListResponse,
)
from app.storage.base import Storage
from app.workflows.code_review import (
    calculate_quality,
    check_complexity,
    detect_issues,
    extract_functions,
    suggest_improvements,
)

logger = logging.getLogger(__name__)

router = APIRouter()

# Node handler registry
NODE_HANDLERS: dict[str, Any] = {
    "extract_functions": extract_functions,
    "check_complexity": check_complexity,
    "detect_issues": detect_issues,
    "suggest_improvements": suggest_improvements,
    "calculate_quality": calculate_quality,
}


def get_graph_runner(
    storage: Storage = Depends(lambda: None),  # Will be injected by app
) -> GraphRunner:
    """Dependency to get GraphRunner instance."""
    # This will be overridden in main.py
    raise NotImplementedError("GraphRunner must be injected")


def get_storage() -> Storage:
    """Dependency to get Storage instance."""
    # This will be overridden in main.py
    raise NotImplementedError("Storage must be injected")


def check_api_key(request: Request) -> None:
    """Optional API key validation."""
    if settings.disable_auth or not settings.api_key:
        return

    api_key = request.headers.get("X-API-Key")
    if api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Health check endpoint."""
    return HealthResponse(
        status="ok",
        time=datetime.now(timezone.utc).isoformat(),
    )


@router.post("/graph/create", response_model=GraphCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_graph(
    request: GraphCreateRequest,
    storage: Storage = Depends(get_storage),
    _: None = Depends(check_api_key),
) -> GraphCreateResponse:
    """
    Create a new graph from definition.

    Assignment requirement: Accept JSON describing nodes + edges, return graph_id.
    """
    try:
        # Build graph structure
        nodes = {}
        for node_name, node_def in request.nodes.items():
            handler_name = node_def.handler
            if handler_name not in NODE_HANDLERS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unknown handler: {handler_name}",
                )
            handler = NODE_HANDLERS[handler_name]

            nodes[node_name] = Node(
                name=node_name,
                handler=handler,
            )

        # Create graph
        graph_id = str(uuid.uuid4())
        graph = Graph(
            graph_id=graph_id,
            name=request.name,
            nodes=nodes,
            edges=request.edges,
            start_node=request.start_node,
            max_iterations=request.max_iterations,
        )

        # Validate graph
        try:
            graph.validate()
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid graph definition: {str(e)}",
            )

        # Save graph
        graph_data = {
            "graph_id": graph_id,
            "name": request.name,
            "nodes": {name: {"type": "node", "handler": node.handler.__name__} for name, node in nodes.items()},
            "edges": request.edges,
            "start_node": request.start_node,
            "max_iterations": request.max_iterations,
            "created_at": datetime.now(timezone.utc),
        }

        await storage.save_graph(graph_id, graph_data)

        return GraphCreateResponse(
            status="ok",
            data={
                "graph_id": graph_id,
                "name": request.name,
                "created_at": graph_data["created_at"].isoformat(),
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating graph: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating graph: {str(e)}",
        )


@router.get("/graphs", response_model=GraphsListResponse)
async def list_graphs(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    storage: Storage = Depends(get_storage),
) -> GraphsListResponse:
    """List all graphs."""
    graphs = await storage.list_graphs(limit=limit, offset=offset)
    return GraphsListResponse(
        status="ok",
        data=[
            {
                "graph_id": g["graph_id"],
                "name": g["name"],
                "created_at": g["created_at"],
            }
            for g in graphs
        ],
        total=len(graphs),
    )


@router.get("/graph/{graph_id}")
async def get_graph(
    graph_id: str,
    storage: Storage = Depends(get_storage),
) -> dict[str, Any]:
    """Get graph definition."""
    graph = await storage.get_graph(graph_id)
    if not graph:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_GRAPH_NOT_FOUND,
        )

    return {"status": "ok", "data": graph}


@router.post("/graph/run", response_model=RunResponse)
async def run_graph(
    request: RunRequest,
    runner: GraphRunner = Depends(get_graph_runner),
    storage: Storage = Depends(get_storage),
    _: None = Depends(check_api_key),
) -> RunResponse:
    """
    Run a graph with initial state.

    Assignment requirement: Accept graph_id + initial state, return run_id.
    """
    # Validate code size
    code = request.initial_state.get("code", "")
    if isinstance(code, str) and len(code.encode("utf-8")) > settings.max_code_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=ERROR_CODE_TOO_LARGE,
        )

    # Get graph
    graph_data = await storage.get_graph(request.graph_id)
    if not graph_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_GRAPH_NOT_FOUND,
        )

    # Rebuild graph
    try:
        nodes = {}
        for node_name, node_def in graph_data["nodes"].items():
            if isinstance(node_def, dict):
                handler_name = node_def.get("handler")
            elif isinstance(node_def, str):
                handler_name = node_def
            else:
                handler_name = str(node_def)
            
            if handler_name not in NODE_HANDLERS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unknown handler: {handler_name}",
                )
            handler = NODE_HANDLERS[handler_name]
            nodes[node_name] = Node(name=node_name, handler=handler)

        graph = Graph(
            graph_id=graph_data["graph_id"],
            name=graph_data["name"],
            nodes=nodes,
            edges=graph_data["edges"],
            start_node=graph_data["start_node"],
            max_iterations=graph_data.get("max_iterations"),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error building graph: {str(e)}",
        )

    # Run graph
    try:
        result = await runner.run(
            graph=graph,
            initial_state=request.initial_state,
            background=request.background,
        )

        # If synchronous and completed, return full result
        if not request.background and result.get("status") == RUN_STATUS_COMPLETED:
            return RunResponse(
                status="ok",
                data=result,
            )

        # Otherwise return initial response
        return RunResponse(
            status="ok",
            data={
                "run_id": result["run_id"],
                "graph_id": result["graph_id"],
                "status": result.get("status", "running"),
            },
        )

    except Exception as e:
        logger.error(f"Error running graph: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error running graph: {str(e)}",
        )


@router.get("/graph/state/{run_id}", response_model=RunStateResponse)
async def get_run_state(
    run_id: str,
    runner: GraphRunner = Depends(get_graph_runner),
) -> RunStateResponse:
    """
    Get current state of a run.

    Assignment requirement: Return current state and logs for the run.
    """
    state = await runner.get_state(run_id)
    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_RUN_NOT_FOUND,
        )

    return RunStateResponse(status="ok", data=state)


@router.get("/runs", response_model=RunsListResponse)
async def list_runs(
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    graph_id: str | None = Query(default=None),
    storage: Storage = Depends(get_storage),
) -> RunsListResponse:
    """List recent runs."""
    runs = await storage.list_runs(limit=limit, offset=offset, graph_id=graph_id)
    return RunsListResponse(
        status="ok",
        data=runs,
        total=len(runs),
    )


@router.post("/graph/{run_id}/cancel")
async def cancel_run(
    run_id: str,
    runner: GraphRunner = Depends(get_graph_runner),
    _: None = Depends(check_api_key),
) -> dict[str, Any]:
    """Cancel a running graph execution."""
    success = await runner.stop_run(run_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_RUN_NOT_FOUND,
        )

    return {"status": "ok", "message": "Run cancelled"}


@router.delete("/graph/{graph_id}")
async def delete_graph(
    graph_id: str,
    storage: Storage = Depends(get_storage),
    _: None = Depends(check_api_key),
) -> dict[str, Any]:
    """Delete a graph (dev mode only)."""
    if not settings.debug:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Graph deletion only available in debug mode",
        )

    success = await storage.delete_graph(graph_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ERROR_GRAPH_NOT_FOUND,
        )

    return {"status": "ok", "message": "Graph deleted"}

