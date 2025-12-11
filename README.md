# Tredence Workflow Engine

A minimal workflow/graph engine built with FastAPI for executing Python-based node graphs with shared state, branching, and looping capabilities.

## Project Overview

This project implements a complete workflow engine that allows you to:
- Define graphs with nodes (Python functions) and edges (conditional/unconditional)
- Execute workflows with shared state across nodes
- Support branching decisions and looping with max iteration limits
- Register and call tools from within nodes
- Run workflows synchronously or asynchronously with background execution
- Persist graphs and runs to SQLite or use in-memory storage

### Assignment Requirements Mapping

✅ **Core Engine Features:**
- Nodes (Python functions) with async/sync support
- Shared state dictionary
- Edges (unconditional and conditional)
- Branching based on state conditions
- Looping with max iteration protection
- Tool Registry for node-to-tool calls

✅ **FastAPI Endpoints:**
- `POST /graph/create` - Create graph from JSON definition
- `POST /graph/run` - Execute graph with initial state
- `GET /graph/state/{run_id}` - Get run state and execution logs
- `GET /health` - Health check
- `GET /graphs` - List all graphs
- `GET /graph/{graph_id}` - Get graph definition
- `GET /runs` - List recent runs

✅ **Code Review Mini-Agent (Option A):**
- `extract_functions` - Parse Python code and extract functions
- `check_complexity` - Measure function complexity
- `detect_issues` - Detect code smells and issues
- `suggest_improvements` - Generate improvement suggestions
- `calculate_quality` - Compute quality score
- `loop_until_quality_threshold` - Loop until quality meets threshold

✅ **Storage:**
- In-memory store (default)
- SQLite persistence (optional)

✅ **Testing:**
- Unit tests for core engine logic
- Integration tests for API endpoints
- pytest with ~80% coverage target

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        FastAPI App                           │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │   API Routes │  │  GraphRunner │  │   Storage    │       │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘       │
│         │                 │                 │                │
│         └─────────────────┼─────────────────┘                │
│                           │                                    │
│                  ┌────────▼────────┐                          │
│                  │  Graph Engine   │                          │
│                  │  - Nodes        │                          │
│                  │  - Edges        │                          │
│                  │  - State        │                          │
│                  │  - ToolRegistry │                          │
│                  └─────────────────┘                          │
└─────────────────────────────────────────────────────────────┘
```

### Directory Structure

```
.
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app entry point
│   ├── config.py            # Configuration management
│   ├── constants.py         # Common constants
│   ├── models.py            # Pydantic request/response models
│   ├── api/
│   │   ├── __init__.py
│   │   └── routers.py       # FastAPI route handlers
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── graph.py         # Graph and GraphRunner
│   │   ├── node.py          # Node wrapper
│   │   └── evaluator.py     # Safe expression evaluator
│   ├── workflows/
│   │   ├── __init__.py
│   │   └── code_review.py   # Code review workflow nodes
│   ├── tools/
│   │   ├── __init__.py
│   │   └── code_analysis.py # Code analysis tools
│   └── storage/
│       ├── __init__.py
│       ├── base.py          # Storage interface
│       ├── memory.py        # In-memory storage
│       └── sqlite.py        # SQLite storage
├── tests/
│   ├── __init__.py
│   ├── test_graph_runner.py
│   ├── test_tools.py
│   └── test_api.py
├── examples/
│   ├── sample_code.py
│   ├── graphs/
│   │   └── code_review.json
│   └── run_code_review.sh
├── scripts/
│   ├── seed_graph.py
│   └── run_example.py
├── docs/
│   └── USAGE.md
├── pyproject.toml
├── requirements.txt
├── dev-requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── Makefile
└── README.md
```

## Quick Start

### Local Development

1. **Create virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
pip install -r dev-requirements.txt
```

3. **Set up environment:**
```bash
cp .env.example .env
# Edit .env if needed (defaults work for local dev)
```

4. **Run the server:**
```bash
uvicorn app.main:app --reload
```

Or using the Makefile:
```bash
make install
make run
```

5. **Run tests:**
```bash
pytest
# or
make test
```

### Docker

```bash
# Build and run
docker-compose up --build

# Or just the app
docker build -t workflow-engine .
docker run -p 8000:8000 workflow-engine
```

## API Usage

### 1. Create a Graph

```bash
curl -X POST http://localhost:8000/graph/create \
  -H "Content-Type: application/json" \
  -d '{
    "name": "code_review_v1",
    "nodes": {
      "extract": {"type": "node", "handler": "extract_functions"},
      "complexity": {"type": "node", "handler": "check_complexity"},
      "issues": {"type": "node", "handler": "detect_issues"},
      "suggest": {"type": "node", "handler": "suggest_improvements"},
      "score": {"type": "node", "handler": "calculate_quality"}
    },
    "edges": {
      "extract": "complexity",
      "complexity": "issues",
      "issues": "suggest",
      "suggest": "score",
      "score": {
        "type": "conditional",
        "cases": [
          {"cond": "state['quality_score'] < state.get('threshold', 80)", "next": "extract"},
          {"cond": "state['quality_score'] >= state.get('threshold', 80)", "next": "end"}
        ]
      }
    },
    "start_node": "extract",
    "max_iterations": 5
  }'
```

### 2. Run a Graph

```bash
curl -X POST http://localhost:8000/graph/run \
  -H "Content-Type: application/json" \
  -d '{
    "graph_id": "<graph_id_from_create>",
    "initial_state": {
      "code": "def hello():\n    print(\"Hello\")\n    return True",
      "threshold": 80
    },
    "background": false
  }'
```

### 3. Check Run State

```bash
curl http://localhost:8000/graph/state/<run_id>
```

### 4. Use the Example Script

```bash
python scripts/run_example.py
```

Or use the shell script:
```bash
bash examples/run_code_review.sh
```

## Graph Definition Schema

### Nodes

Each node has:
- `type`: "node"
- `handler`: Function name registered in the workflow module

### Edges

Edges can be:
- **Simple**: `"node_a": "node_b"` (unconditional)
- **Conditional**: 
```json
{
  "type": "conditional",
  "cases": [
    {"cond": "state['x'] < 5", "next": "node_a"},
    {"cond": "state['x'] >= 5", "next": "node_b"}
  ],
  "default": "node_c"  // optional fallback
}
```

### Conditional Expression Syntax

The safe evaluator supports:
- State access: `state['key']`, `state.get('key', 0)`
- Comparisons: `<`, `<=`, `>`, `>=`, `==`, `!=`
- Boolean operators: `and`, `or`, `not`
- Parentheses for grouping

**Security Note:** The evaluator is limited and should not be used with untrusted user input in production without additional sandboxing.

## Code Review Workflow

The sample Code Review workflow analyzes Python code and:
1. Extracts function definitions
2. Measures complexity per function
3. Detects code smells (long functions, prints, TODOs, deep nesting)
4. Suggests improvements
5. Calculates an overall quality score
6. Loops until quality meets threshold or max iterations reached

### Example Output

```json
{
  "status": "completed",
  "state": {
    "quality_score": 85,
    "functions": [...],
    "suggestions": {
      "function_name": ["Split function into smaller functions", ...]
    }
  },
  "execution_log": [...]
}
```

## Configuration

Environment variables (see `.env.example`):

- `GRAPH_STORE`: `memory` or `sqlite` (default: `memory`)
- `SQLITE_URL`: SQLite database path (default: `./data.db`)
- `MAX_LOOP`: Default max loop iterations (default: `5`)
- `RUN_TTL_HOURS`: TTL for in-memory runs (default: `24`)
- `API_KEY`: Optional API key for write endpoints
- `LOG_LEVEL`: `INFO` or `DEBUG` (default: `INFO`)
- `MAX_CODE_SIZE`: Max code size in bytes (default: `204800`)

## Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=app --cov-report=html

# Specific test file
pytest tests/test_graph_runner.py

# Run linting
ruff check app tests
black --check app tests
```

## Development

### Adding New Tools

1. Create tool function in `app/tools/`:
```python
async def my_tool(state: dict, tools: ToolRegistry) -> dict:
    # Tool logic
    return {"result": "..."}
```

2. Register in `app/workflows/code_review.py` or via API

### Adding New Workflow Nodes

1. Create node function:
```python
async def my_node(state: dict, tools: ToolRegistry) -> dict:
    # Node logic
    return state
```

2. Register in workflow module
3. Reference in graph definition

## Improvements with More Time

1. **Scalability:**
   - Redis for distributed state
   - Celery/RQ for task queue
   - Horizontal scaling with load balancer

2. **Features:**
   - WebSocket streaming for logs (partially implemented)
   - Graph visualization UI
   - Version control for graphs
   - Scheduled workflow execution
   - More complex DAG constructs (parallel execution, joins)

3. **Security:**
   - RBAC (Role-Based Access Control)
   - OAuth2/JWT authentication
   - Input sanitization and sandboxing
   - Rate limiting per user

4. **Observability:**
   - Prometheus metrics
   - Distributed tracing (OpenTelemetry)
   - Structured logging with correlation IDs
   - Performance profiling

5. **Code Quality:**
   - More comprehensive test coverage
   - Property-based testing
   - Performance benchmarks
   - Security audit

## License

MIT License - see LICENSE file

## Contributors

- Automated Generator (Initial implementation)

