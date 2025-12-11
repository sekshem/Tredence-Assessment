# Usage Guide

This guide provides detailed instructions for using the Tredence Workflow Engine.

## Quick Start

### 1. Start the Server

```bash
# Using uvicorn directly
uvicorn app.main:app --reload

# Using Makefile
make run

# Using Docker
docker-compose up
```

The server will start at `http://localhost:8000`.

### 2. Create a Graph

Use the `/graph/create` endpoint to define a workflow:

```bash
curl -X POST http://localhost:8000/graph/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "my_workflow",
    "nodes": {
      "start": {"type": "node", "handler": "extract_functions"}
    },
    "edges": {
      "start": "end"
    },
    "start_node": "start"
  }'
```

### 3. Run a Graph

Execute the graph with initial state:

```bash
curl -X POST http://localhost:8000/graph/run \
  -H "Content-Type: application/json" \
  -d '{
    "graph_id": "<graph_id>",
    "initial_state": {
      "code": "def hello(): return 'world'"
    },
    "background": false
  }'
```

### 4. Check Run Status

Poll the run state:

```bash
curl http://localhost:8000/graph/state/<run_id>
```

## Code Review Workflow Example

### Step 1: Create the Graph

The Code Review graph is defined in `examples/graphs/code_review.json`. You can create it using:

```bash
python scripts/seed_graph.py
```

Or manually:

```bash
curl -X POST http://localhost:8000/graph/create \
  -H "Content-Type: application/json" \
  -d @examples/graphs/code_review.json
```

### Step 2: Run with Sample Code

```bash
python scripts/run_example.py
```

This script:
1. Creates the graph
2. Loads sample code from `examples/sample_code.py`
3. Runs the workflow
4. Polls for completion
5. Prints results

### Step 3: Interpret Results

The workflow returns:
- `quality_score`: Overall code quality (0-100)
- `functions`: List of extracted functions
- `complexity_scores`: Complexity metrics per function
- `issues`: Detected code smells
- `suggestions`: Improvement recommendations

## Graph Definition

### Nodes

Each node must reference a registered handler:

```json
{
  "node_name": {
    "type": "node",
    "handler": "extract_functions"
  }
}
```

Available handlers:
- `extract_functions`
- `check_complexity`
- `detect_issues`
- `suggest_improvements`
- `calculate_quality`

### Edges

**Unconditional edge:**
```json
{
  "node_a": "node_b"
}
```

**Conditional edge:**
```json
{
  "node_a": {
    "type": "conditional",
    "cases": [
      {
        "cond": "state['x'] < 5",
        "next": "node_b"
      },
      {
        "cond": "state['x'] >= 5",
        "next": "node_c"
      }
    ],
    "default": "node_d"
  }
}
```

### Conditional Expressions

Supported operations:
- State access: `state['key']`, `state.get('key', default)`
- Comparisons: `<`, `<=`, `>`, `>=`, `==`, `!=`
- Boolean: `and`, `or`, `not`
- Parentheses for grouping

Examples:
- `state['quality_score'] < 80`
- `state.get('threshold', 80) >= 75`
- `state['x'] > 0 and state['y'] < 10`

## API Reference

### POST /graph/create

Create a new graph definition.

**Request Body:**
```json
{
  "name": "graph_name",
  "nodes": {...},
  "edges": {...},
  "start_node": "start",
  "max_iterations": 5
}
```

**Response:**
```json
{
  "status": "ok",
  "data": {
    "graph_id": "uuid",
    "name": "graph_name",
    "created_at": "2024-01-01T00:00:00Z"
  }
}
```

### POST /graph/run

Execute a graph.

**Request Body:**
```json
{
  "graph_id": "uuid",
  "initial_state": {
    "code": "...",
    "threshold": 80
  },
  "background": false
}
```

**Response:**
```json
{
  "status": "ok",
  "data": {
    "run_id": "uuid",
    "graph_id": "uuid",
    "status": "completed"
  }
}
```

### GET /graph/state/{run_id}

Get current state of a run.

**Response:**
```json
{
  "status": "ok",
  "data": {
    "run_id": "uuid",
    "status": "completed",
    "state": {...},
    "execution_log": [...]
  }
}
```

## Advanced Usage

### Background Execution

Run long workflows in the background:

```json
{
  "graph_id": "uuid",
  "initial_state": {...},
  "background": true
}
```

Then poll `/graph/state/{run_id}` for updates.

### Cancelling Runs

```bash
curl -X POST http://localhost:8000/graph/{run_id}/cancel
```

### Using SQLite Storage

Set environment variable:
```bash
export GRAPH_STORE=sqlite
export SQLITE_URL=./data/workflow.db
```

### API Key Authentication

Set API key:
```bash
export API_KEY=your-secret-key
```

Include in requests:
```bash
curl -H "X-API-Key: your-secret-key" ...
```

## Troubleshooting

### Server Not Starting

- Check if port 8000 is available
- Verify Python version (3.11+)
- Check dependencies are installed

### Graph Execution Fails

- Verify all node handlers are registered
- Check state keys are correct
- Review execution logs in response

### Tests Failing

- Ensure all dependencies are installed
- Check Python version compatibility
- Run `pytest -v` for detailed output

## Next Steps

- Explore the example workflows
- Create custom node handlers
- Extend the tool registry
- Review the architecture documentation

