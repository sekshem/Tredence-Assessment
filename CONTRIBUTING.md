# Contributing

Thank you for your interest in contributing to the Tredence Workflow Engine!

## Development Setup

1. **Clone the repository** (if applicable)

2. **Create a virtual environment:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
pip install -r dev-requirements.txt
```

4. **Set up environment variables:**
```bash
cp .env.example .env
# Edit .env as needed
```

## Coding Conventions

- **Formatting**: Use `black` for code formatting
- **Linting**: Use `ruff` for linting
- **Type Hints**: Use Python 3.11+ type hints throughout
- **Docstrings**: Include docstrings for all public functions and classes
- **Line Length**: Maximum 100 characters per line

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_graph_runner.py
```

## Code Quality Checks

```bash
# Format code
black app tests

# Lint code
ruff check app tests

# Type checking (optional)
mypy app
```

## Making Changes

1. Create a feature branch
2. Make your changes
3. Ensure tests pass
4. Run linting and formatting
5. Update documentation if needed
6. Submit for review

## Testing Guidelines

- Write unit tests for new functionality
- Include integration tests for API endpoints
- Aim for ~80% code coverage
- Test both success and error cases
- Use descriptive test names

## Commit Messages

Use clear, descriptive commit messages:
- Start with a verb (Add, Fix, Update, etc.)
- Be specific about what changed
- Reference issue numbers if applicable

Example:
```
Add support for conditional edges in graph execution
```

## Questions?

If you have questions about contributing, please refer to the README or open an issue.

