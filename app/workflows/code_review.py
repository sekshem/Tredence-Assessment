"""
Code Review workflow nodes.

Assignment requirement: Code Review Mini-Agent (Option A) workflow.
"""

import ast
from typing import Any

from app.constants import DEFAULT_THRESHOLD
from app.tools.code_analysis import (
    calculate_quality_score,
    detect_smells_simple,
    measure_complexity_simple,
    suggest_improvements_simple,
)


async def extract_functions(state: dict[str, Any], tools: Any) -> dict[str, Any]:
    """
    Extract function definitions from Python code.

    Assignment requirement: Parse Python source and extract functions with name & lines.

    Args:
        state: State dictionary containing "code" key
        tools: ToolRegistry (unused in this node)

    Returns:
        Updated state with "functions" list
    """
    code = state.get("code", "")
    if not code:
        return {"functions": []}

    functions = []

    try:
        tree = ast.parse(code)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                # Get function source lines
                start_line = node.lineno
                end_line = node.end_lineno or start_line

                # Extract function body source using line-based extraction
                lines = code.split("\n")
                source = "\n".join(lines[start_line - 1 : end_line])

                num_lines = end_line - start_line + 1

                functions.append({
                    "name": node.name,
                    "start_line": start_line,
                    "end_line": end_line,
                    "source": source or "",
                    "num_lines": num_lines,
                })
    except SyntaxError as e:
        return {
            "functions": [],
            "error": f"Failed to parse code: {str(e)}",
        }

    return {"functions": functions}


async def check_complexity(state: dict[str, Any], tools: Any) -> dict[str, Any]:
    """
    Check complexity of each function.

    Assignment requirement: Run measure_complexity_simple on each function.

    Args:
        state: State dictionary containing "functions" list
        tools: ToolRegistry (unused, using direct import)

    Returns:
        Updated state with "complexity_scores" dictionary
    """
    functions = state.get("functions", [])
    complexity_scores = {}

    for func in functions:
        func_name = func.get("name")
        func_source = func.get("source", "")

        if func_name and func_source:
            complexity = measure_complexity_simple(func_source)
            complexity_scores[func_name] = complexity

    return {"complexity_scores": complexity_scores}


async def detect_issues(state: dict[str, Any], tools: Any) -> dict[str, Any]:
    """
    Detect code smells and issues in functions.

    Assignment requirement: Run detect_smells_simple on each function.

    Args:
        state: State dictionary containing "functions" list
        tools: ToolRegistry (unused, using direct import)

    Returns:
        Updated state with "issues" dictionary
    """
    functions = state.get("functions", [])
    issues = {}

    for func in functions:
        func_name = func.get("name")
        func_source = func.get("source", "")
        num_lines = func.get("num_lines", 0)

        if func_name and func_source:
            func_issues = detect_smells_simple(func_source, func_name, num_lines)
            if func_issues:
                issues[func_name] = func_issues

    return {"issues": issues}


async def suggest_improvements(state: dict[str, Any], tools: Any) -> dict[str, Any]:
    """
    Generate improvement suggestions for functions with issues.

    Assignment requirement: Call suggest_improvements_simple to produce suggestions.

    Args:
        state: State dictionary containing "functions" and "issues"
        tools: ToolRegistry (unused, using direct import)

    Returns:
        Updated state with "suggestions" dictionary
    """
    functions = state.get("functions", [])
    issues = state.get("issues", {})
    suggestions = {}

    for func in functions:
        func_name = func.get("name")
        func_issues = issues.get(func_name, [])

        if func_issues:
            func_suggestions = suggest_improvements_simple(func_issues, func_name)
            if func_suggestions:
                suggestions[func_name] = func_suggestions

    return {"suggestions": suggestions}


async def calculate_quality(state: dict[str, Any], tools: Any) -> dict[str, Any]:
    """
    Calculate overall quality score.

    Assignment requirement: Aggregate metrics to create quality_score.

    Args:
        state: State dictionary containing "functions", "complexity_scores", "issues"
        tools: ToolRegistry (unused, using direct import)

    Returns:
        Updated state with "quality_score" and "quality_details"
    """
    functions = state.get("functions", [])
    complexity_scores = state.get("complexity_scores", {})
    issues = state.get("issues", {})

    quality_result = calculate_quality_score(functions, complexity_scores, issues)

    return {
        "quality_score": quality_result["quality_score"],
        "quality_details": quality_result["details"],
    }


def get_code_review_graph_definition() -> dict[str, Any]:
    """
    Get the default Code Review graph definition.

    Assignment requirement: Sample workflow with all required nodes and looping.

    Returns:
        Graph definition dictionary
    """
    return {
        "name": "code_review_v1",
        "nodes": {
            "extract": {"type": "node", "handler": "extract_functions"},
            "complexity": {"type": "node", "handler": "check_complexity"},
            "issues": {"type": "node", "handler": "detect_issues"},
            "suggest": {"type": "node", "handler": "suggest_improvements"},
            "score": {"type": "node", "handler": "calculate_quality"},
        },
        "edges": {
            "extract": "complexity",
            "complexity": "issues",
            "issues": "suggest",
            "suggest": "score",
            "score": {
                "type": "conditional",
                "cases": [
                    {
                        "cond": "state.get('quality_score', 0) < state.get('threshold', 80)",
                        "next": "extract",
                    },
                    {
                        "cond": "state.get('quality_score', 0) >= state.get('threshold', 80)",
                        "next": "end",
                    },
                ],
            },
        },
        "start_node": "extract",
        "max_iterations": 5,
    }

