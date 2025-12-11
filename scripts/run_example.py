#!/usr/bin/env python3
"""
Example script demonstrating the Code Review workflow.

This script:
1. Creates the Code Review graph
2. Runs it with sample code
3. Polls for completion
4. Prints the final results
"""

import json
import time
from pathlib import Path

import httpx


def read_sample_code() -> str:
    """Read sample code from examples directory."""
    code_file = Path(__file__).parent.parent / "examples" / "sample_code.py"
    with open(code_file) as f:
        return f.read()


def create_graph(client: httpx.Client, base_url: str) -> str:
    """Create the Code Review graph."""
    graph_file = Path(__file__).parent.parent / "examples" / "graphs" / "code_review.json"
    with open(graph_file) as f:
        graph_def = json.load(f)

    response = client.post(f"{base_url}/graph/create", json=graph_def)
    response.raise_for_status()
    data = response.json()
    graph_id = data["data"]["graph_id"]
    print(f"[OK] Created graph: {graph_id}")
    return graph_id


def run_graph(client: httpx.Client, base_url: str, graph_id: str, code: str) -> str:
    """Run the graph with sample code."""
    payload = {
        "graph_id": graph_id,
        "initial_state": {
            "code": code,
            "threshold": 80,
        },
        "background": False,
    }

    response = client.post(f"{base_url}/graph/run", json=payload)
    response.raise_for_status()
    data = response.json()
    run_id = data["data"]["run_id"]
    print(f"[OK] Started run: {run_id}")
    return run_id


def poll_run_state(client: httpx.Client, base_url: str, run_id: str, max_wait: int = 60) -> dict:
    """Poll run state until completion."""
    print("Polling run state...")
    start_time = time.time()

    while time.time() - start_time < max_wait:
        response = client.get(f"{base_url}/graph/state/{run_id}")
        response.raise_for_status()
        data = response.json()["data"]

        status = data["status"]
        print(f"  Status: {status}")

        if status in ["completed", "failed", "cancelled"]:
            return data

        time.sleep(1)

    raise TimeoutError(f"Run did not complete within {max_wait} seconds")


def print_results(run_state: dict):
    """Print final results."""
    print("\n" + "=" * 60)
    print("FINAL RESULTS")
    print("=" * 60)

    state = run_state["state"]
    quality_score = state.get("quality_score", 0)
    print(f"\nQuality Score: {quality_score}/100")

    if "functions" in state:
        print(f"\nFunctions Found: {len(state['functions'])}")
        for func in state["functions"]:
            print(f"  - {func['name']} ({func['num_lines']} lines)")

    if "complexity_scores" in state:
        print("\nComplexity Scores:")
        for name, score in state["complexity_scores"].items():
            print(f"  - {name}: {score.get('complexity', 0)} ({score.get('complexity_level', 'unknown')})")

    if "issues" in state:
        total_issues = sum(len(issues) for issues in state["issues"].values())
        print(f"\nIssues Detected: {total_issues}")
        for name, issues in state["issues"].items():
            if issues:
                print(f"  - {name}:")
                for issue in issues:
                    print(f"    * {issue.get('type')}: {issue.get('description')}")

    if "suggestions" in state:
        print("\nSuggestions:")
        for name, suggestions in state["suggestions"].items():
            if suggestions:
                print(f"  - {name}:")
                for suggestion in suggestions:
                    print(f"    * {suggestion}")

    print("\n" + "=" * 60)


def main():
    """Main execution."""
    base_url = "http://localhost:8000"

    print("Code Review Workflow Example")
    print("=" * 60)

    # Check if server is running
    try:
        response = httpx.get(f"{base_url}/health", timeout=5.0)
        response.raise_for_status()
    except httpx.HTTPError:
        print("[ERROR] Server is not running. Please start the server first:")
        print("  uvicorn app.main:app --reload")
        return

    with httpx.Client(timeout=30.0) as client:
        # Step 1: Create graph
        graph_id = create_graph(client, base_url)

        # Step 2: Read sample code
        code = read_sample_code()
        print(f"[OK] Loaded sample code ({len(code)} characters)")

        # Step 3: Run graph
        run_id = run_graph(client, base_url, graph_id, code)

        # Step 4: Poll for completion
        run_state = poll_run_state(client, base_url, run_id)

        # Step 5: Print results
        print_results(run_state)


if __name__ == "__main__":
    main()

