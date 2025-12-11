#!/usr/bin/env python3
"""
Script to seed the default Code Review graph into the running server.
"""

import json
import sys
from pathlib import Path

import httpx


def main():
    """Seed the code review graph."""
    base_url = "http://localhost:8000"

    # Load graph definition
    graph_file = Path(__file__).parent.parent / "examples" / "graphs" / "code_review.json"
    with open(graph_file) as f:
        graph_def = json.load(f)

    # Create graph
    try:
        response = httpx.post(f"{base_url}/graph/create", json=graph_def, timeout=10.0)
        response.raise_for_status()
        data = response.json()
        graph_id = data["data"]["graph_id"]
        print(f"✓ Created graph: {graph_id}")
        print(f"  Name: {graph_def['name']}")
        return graph_id
    except httpx.HTTPError as e:
        print(f"✗ Error creating graph: {e}")
        if hasattr(e, "response") and e.response is not None:
            print(f"  Response: {e.response.text}")
        sys.exit(1)


if __name__ == "__main__":
    main()

