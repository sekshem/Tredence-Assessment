"""
Pydantic models for API request/response validation.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# Graph Definition Models
class NodeDefinition(BaseModel):
    """Node definition in graph."""

    type: str = "node"
    handler: str


class ConditionalCase(BaseModel):
    """Conditional edge case."""

    cond: str = Field(..., description="Condition expression")
    next: str = Field(..., description="Next node name")


class ConditionalEdge(BaseModel):
    """Conditional edge definition."""

    type: str = "conditional"
    cases: list[ConditionalCase]
    default: str | None = None


# Request Models
class GraphCreateRequest(BaseModel):
    """Request to create a graph."""

    name: str
    nodes: dict[str, NodeDefinition]
    edges: dict[str, str | ConditionalEdge]
    start_node: str
    max_iterations: int | None = Field(default=None, ge=1, le=100)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "code_review_v1",
                "nodes": {
                    "extract": {"type": "node", "handler": "extract_functions"},
                    "complexity": {"type": "node", "handler": "check_complexity"},
                },
                "edges": {
                    "extract": "complexity",
                    "complexity": {"type": "conditional", "cases": []},
                },
                "start_node": "extract",
                "max_iterations": 5,
            }
        }


class RunRequest(BaseModel):
    """Request to run a graph."""

    graph_id: str
    initial_state: dict[str, Any]
    background: bool = False

    class Config:
        json_schema_extra = {
            "example": {
                "graph_id": "abc-123",
                "initial_state": {"code": "def hello(): pass", "threshold": 80},
                "background": False,
            }
        }


# Response Models
class GraphCreateResponse(BaseModel):
    """Response from graph creation."""

    status: str = "ok"
    data: dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok",
                "data": {
                    "graph_id": "abc-123",
                    "name": "code_review_v1",
                    "created_at": "2024-01-01T00:00:00Z",
                }
            }
        }


class RunResponse(BaseModel):
    """Response from graph run."""

    status: str = "ok"
    data: dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok",
                "data": {
                    "run_id": "run-123",
                    "graph_id": "abc-123",
                    "status": "running",
                    "state": {},
                }
            }
        }


class ExecutionLogEvent(BaseModel):
    """Single execution log event."""

    timestamp: datetime
    run_id: str
    node: str | None
    event_type: str
    duration_ms: float | None = None
    message: str | None = None
    error: str | None = None


class RunStateResponse(BaseModel):
    """Response with run state."""

    status: str = "ok"
    data: dict[str, Any]

    class Config:
        json_schema_extra = {
            "example": {
                "status": "ok",
                "data": {
                    "run_id": "run-123",
                    "graph_id": "abc-123",
                    "status": "completed",
                    "current_node": None,
                    "state": {"quality_score": 85},
                    "execution_log": [],
                    "created_at": "2024-01-01T00:00:00Z",
                    "updated_at": "2024-01-01T00:00:01Z",
                }
            }
        }


class ErrorResponse(BaseModel):
    """Error response format."""

    status: str = "error"
    error: dict[str, str]

    class Config:
        json_schema_extra = {
            "example": {
                "status": "error",
                "error": {"code": "GRAPH_NOT_FOUND", "message": "Graph not found"},
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    time: str


class GraphListItem(BaseModel):
    """Graph list item."""

    graph_id: str
    name: str
    created_at: datetime


class GraphsListResponse(BaseModel):
    """Response listing graphs."""

    status: str = "ok"
    data: list[GraphListItem]
    total: int


class RunsListResponse(BaseModel):
    """Response listing runs."""

    status: str = "ok"
    data: list[dict[str, Any]]
    total: int

