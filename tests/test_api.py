"""
Integration tests for FastAPI endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.storage.memory import MemoryStorage
from app.tools.registry import ToolRegistry

# Override dependencies for testing
from app.engine.graph import GraphRunner


@pytest.fixture
def storage():
    """Create test storage."""
    return MemoryStorage()


@pytest.fixture
def tool_registry():
    """Create test tool registry."""
    from app.tools.code_analysis import (
        calculate_quality_score,
        count_functions,
        detect_smells_simple,
        measure_complexity_simple,
        suggest_improvements_simple,
    )

    registry = ToolRegistry()
    registry.register("count_functions", count_functions)
    registry.register("measure_complexity_simple", measure_complexity_simple)
    registry.register("detect_smells_simple", detect_smells_simple)
    registry.register("suggest_improvements_simple", suggest_improvements_simple)
    registry.register("calculate_quality_score", calculate_quality_score)
    return registry


@pytest.fixture
def runner(tool_registry, storage):
    """Create test runner."""
    return GraphRunner(tool_registry, storage, max_iterations=5)


@pytest.fixture
def client(storage, runner):
    """Create test client with overridden dependencies."""
    from app.api.routers import get_graph_runner, get_storage

    def get_storage_dep():
        return storage

    def get_runner_dep():
        return runner

    app.dependency_overrides[get_storage] = get_storage_dep
    app.dependency_overrides[get_graph_runner] = get_runner_dep

    yield TestClient(app)

    app.dependency_overrides.clear()


def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "time" in data


def test_create_graph(client):
    """Test graph creation endpoint."""
    payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    response = client.post("/graph/create", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "ok"
    assert "graph_id" in data["data"]


def test_create_graph_invalid_handler(client):
    """Test graph creation with invalid handler."""
    payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "nonexistent_handler"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    response = client.post("/graph/create", json=payload)
    assert response.status_code == 400


def test_run_graph(client):
    """Test running a graph."""
    # First create a graph
    create_payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    create_response = client.post("/graph/create", json=create_payload)
    graph_id = create_response.json()["data"]["graph_id"]

    # Run the graph
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "code": "def hello():\n    return 'world'",
        },
        "background": False,
    }

    response = client.post("/graph/run", json=run_payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "run_id" in data["data"]


def test_get_run_state(client):
    """Test getting run state."""
    # Create and run a graph
    create_payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    create_response = client.post("/graph/create", json=create_payload)
    graph_id = create_response.json()["data"]["graph_id"]

    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "code": "def hello():\n    return 'world'",
        },
        "background": False,
    }

    run_response = client.post("/graph/run", json=run_payload)
    run_id = run_response.json()["data"]["run_id"]

    # Get run state
    response = client.get(f"/graph/state/{run_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "state" in data["data"]
    assert "execution_log" in data["data"]


def test_list_graphs(client):
    """Test listing graphs."""
    # Create a graph
    create_payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    client.post("/graph/create", json=create_payload)

    # List graphs
    response = client.get("/graphs")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert len(data["data"]) > 0


def test_get_nonexistent_graph(client):
    """Test getting a nonexistent graph."""
    response = client.get("/graph/nonexistent-id")
    assert response.status_code == 404


def test_get_nonexistent_run_state(client):
    """Test getting state of nonexistent run."""
    response = client.get("/graph/state/nonexistent-id")
    assert response.status_code == 404


def test_code_size_limit(client):
    """Test code size limit enforcement."""
    # Create a graph
    create_payload = {
        "name": "test_graph",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
        },
        "edges": {
            "extract": "end",
        },
        "start_node": "extract",
    }

    create_response = client.post("/graph/create", json=create_payload)
    graph_id = create_response.json()["data"]["graph_id"]

    # Try to run with oversized code
    large_code = "x" * 300000  # 300KB
    run_payload = {
        "graph_id": graph_id,
        "initial_state": {
            "code": large_code,
        },
        "background": False,
    }

    response = client.post("/graph/run", json=run_payload)
    assert response.status_code == 413  # Payload Too Large

