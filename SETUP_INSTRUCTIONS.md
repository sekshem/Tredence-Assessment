# Setup and Run Instructions

## Quick Start

### 1. Create Virtual Environment

```bash
python -m venv venv
```

**Windows:**
```cmd
venv\Scripts\activate
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
pip install -r dev-requirements.txt
```

### 3. Set Up Environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local dev)
```

### 4. Run the Server

```bash
uvicorn app.main:app --reload
```

Or using Makefile:
```bash
make run
```

The server will start at `http://localhost:8000`

### 5. Run Tests

```bash
pytest
```

Or:
```bash
make test
```

### 6. Run Example

```bash
python scripts/run_example.py
```

## Docker Setup

### Build and Run

```bash
docker-compose up --build
```

Or:
```bash
make docker-build
make docker-up
```

## Verify Installation

1. Check health endpoint:
```bash
curl http://localhost:8000/health
```

2. View API docs:
Open `http://localhost:8000/docs` in your browser

3. Run the Code Review example:
```bash
python scripts/run_example.py
```

## Project Structure

```
.
├── app/                    # Main application code
│   ├── api/               # FastAPI routes
│   ├── engine/            # Graph engine core
│   ├── workflows/         # Workflow node implementations
│   ├── tools/             # Tool registry and code analysis tools
│   ├── storage/           # Storage backends (memory, SQLite)
│   └── main.py            # FastAPI app entry point
├── tests/                 # Test suite
├── examples/              # Example code and graphs
├── scripts/               # Helper scripts
└── docs/                  # Documentation

```

## Next Steps

1. Read `README.md` for project overview
2. Check `docs/USAGE.md` for detailed usage guide
3. Review `examples/` for sample code
4. Run `python scripts/run_example.py` to see the Code Review workflow in action

## Troubleshooting

- **Port already in use**: Change port in `.env` or use `--port 8001`
- **Import errors**: Ensure virtual environment is activated
- **Tests failing**: Run `pip install -r dev-requirements.txt`
- **Database errors**: Ensure SQLite file path is writable (if using SQLite storage)

