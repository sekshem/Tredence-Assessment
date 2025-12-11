"""
Code analysis tools for code review workflow.

All tools are rule-based and deterministic (no ML models).
"""

import ast
import re
from typing import Any


def count_functions(code: str) -> int:
    """
    Count the number of top-level function definitions in code.

    Args:
        code: Python source code

    Returns:
        Number of functions
    """
    try:
        tree = ast.parse(code)
        return sum(1 for node in ast.walk(tree) if isinstance(node, ast.FunctionDef))
    except SyntaxError:
        return 0


def measure_complexity_simple(function_source: str) -> dict[str, Any]:
    """
    Measure function complexity using heuristics.

    Assignment requirement: Return numeric score based on statements and branching.

    Args:
        function_source: Function source code

    Returns:
        Dictionary with complexity score and level
    """
    try:
        tree = ast.parse(function_source)
        function_node = None
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                function_node = node
                break

        if not function_node:
            return {"complexity": 0, "complexity_level": "low"}

        # Count branching constructs
        branch_count = 0
        statement_count = 0
        max_nesting = 0

        def count_nodes(node: ast.AST, depth: int = 0) -> None:
            nonlocal branch_count, statement_count, max_nesting
            max_nesting = max(max_nesting, depth)

            if isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                branch_count += 1

            if isinstance(node, ast.stmt):
                statement_count += 1

            for child in ast.iter_child_nodes(node):
                count_nodes(child, depth + 1 if isinstance(node, (ast.If, ast.For, ast.While)) else depth)

        count_nodes(function_node)

        # Calculate complexity score
        # Base complexity + branching weight + statement weight
        base = 1
        branch_weight = 3
        statement_weight = 0.5
        complexity = base + (branch_weight * branch_count) + (statement_weight * statement_count)

        # Normalize to 0-100 scale (heuristic mapping)
        # Low: 0-20, Medium: 21-50, High: 51+
        if complexity <= 20:
            level = "low"
        elif complexity <= 50:
            level = "medium"
        else:
            level = "high"

        # Scale to 0-100
        normalized_complexity = min(100, int(complexity * 2))

        return {
            "complexity": normalized_complexity,
            "complexity_level": level,
            "branch_count": branch_count,
            "statement_count": statement_count,
            "max_nesting": max_nesting,
        }

    except SyntaxError:
        return {"complexity": 0, "complexity_level": "low"}


def detect_smells_simple(function_source: str, function_name: str, num_lines: int) -> list[dict[str, Any]]:
    """
    Detect code smells in a function.

    Assignment requirement: Detect TODO comments, print statements, long functions, deep nesting.

    Args:
        function_source: Function source code
        function_name: Function name
        num_lines: Number of lines in function

    Returns:
        List of detected issues
    """
    issues = []

    # Check for long functions (> 60 lines)
    if num_lines > 60:
        issues.append({
            "type": "long_function",
            "description": f"Function '{function_name}' is too long ({num_lines} lines). Consider splitting.",
            "severity": "high",
        })

    # Check for print statements
    if "print(" in function_source or "print " in function_source:
        issues.append({
            "type": "print_statement",
            "description": f"Function '{function_name}' contains print statements. Use logging instead.",
            "severity": "medium",
        })

    # Check for TODO/FIXME comments
    todo_pattern = re.compile(r"#\s*(TODO|FIXME|XXX|HACK)", re.IGNORECASE)
    if todo_pattern.search(function_source):
        issues.append({
            "type": "todo_comment",
            "description": f"Function '{function_name}' contains TODO/FIXME comments.",
            "severity": "low",
        })

    # Check for deep nesting
    try:
        tree = ast.parse(function_source)
        max_depth = 0

        def check_nesting(node: ast.AST, depth: int = 0) -> None:
            nonlocal max_depth
            max_depth = max(max_depth, depth)
            if isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                for child in ast.iter_child_nodes(node):
                    check_nesting(child, depth + 1)
            else:
                for child in ast.iter_child_nodes(node):
                    check_nesting(child, depth)

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                check_nesting(node)
                break

        if max_depth > 3:
            issues.append({
                "type": "deep_nesting",
                "description": f"Function '{function_name}' has deep nesting (depth {max_depth}). Consider refactoring.",
                "severity": "medium",
            })
    except SyntaxError:
        pass

    # Check for too many parameters
    try:
        tree = ast.parse(function_source)
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                param_count = len(node.args.args)
                if param_count > 6:
                    issues.append({
                        "type": "too_many_parameters",
                        "description": f"Function '{function_name}' has too many parameters ({param_count}). Consider using a data class.",
                        "severity": "medium",
                    })
                break
    except SyntaxError:
        pass

    return issues


def suggest_improvements_simple(issues: list[dict[str, Any]], function_name: str) -> list[str]:
    """
    Generate improvement suggestions based on detected issues.

    Assignment requirement: Produce concise textual suggestions.

    Args:
        issues: List of detected issues
        function_name: Function name

    Returns:
        List of suggestion strings
    """
    suggestions = []

    for issue in issues:
        issue_type = issue.get("type")
        severity = issue.get("severity", "medium")

        if issue_type == "long_function":
            suggestions.append(f"Split function '{function_name}' into smaller, focused functions")
        elif issue_type == "print_statement":
            suggestions.append(f"Remove debug print statements from '{function_name}' and use proper logging")
        elif issue_type == "deep_nesting":
            suggestions.append(f"Reduce nesting in '{function_name}' by using early returns or extracting helper functions")
        elif issue_type == "too_many_parameters":
            suggestions.append(f"Refactor '{function_name}' to use a data class or dictionary for parameters")
        elif issue_type == "todo_comment":
            suggestions.append(f"Address TODO/FIXME comments in '{function_name}'")

    # Add general suggestions if high severity issues exist
    high_severity = [i for i in issues if i.get("severity") == "high"]
    if high_severity:
        suggestions.append(f"Function '{function_name}' has critical issues that should be addressed")

    return suggestions


def calculate_quality_score(
    functions: list[dict[str, Any]], complexity_scores: dict[str, dict], issues: dict[str, list]
) -> dict[str, Any]:
    """
    Calculate overall quality score for code.

    Assignment requirement: Compute quality_score between 0-100.

    Args:
        functions: List of function dictionaries
        complexity_scores: Dictionary mapping function names to complexity scores
        issues: Dictionary mapping function names to issue lists

    Returns:
        Dictionary with quality_score and details
    """
    if not functions:
        return {"quality_score": 0, "details": {"reason": "No functions found"}}

    total_score = 0
    function_scores = {}

    for func in functions:
        func_name = func.get("name", "unknown")
        complexity = complexity_scores.get(func_name, {}).get("complexity", 50)
        func_issues = issues.get(func_name, [])

        # Start with complexity-based score (inverse: lower complexity = higher score)
        base_score = max(0, 100 - complexity)

        # Deduct points for issues
        issue_penalty = 0
        for issue in func_issues:
            severity = issue.get("severity", "medium")
            if severity == "high":
                issue_penalty += 15
            elif severity == "medium":
                issue_penalty += 8
            else:
                issue_penalty += 3

        func_score = max(0, base_score - issue_penalty)
        function_scores[func_name] = func_score
        total_score += func_score

    # Average score across functions
    quality_score = int(total_score / len(functions))

    return {
        "quality_score": quality_score,
        "details": {
            "function_count": len(functions),
            "function_scores": function_scores,
            "average_complexity": sum(
                complexity_scores.get(f.get("name", ""), {}).get("complexity", 0) for f in functions
            ) / len(functions) if functions else 0,
            "total_issues": sum(len(issues.get(f.get("name", ""), [])) for f in functions),
        },
    }

