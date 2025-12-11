"""
Safe expression evaluator for conditional edges.

This evaluator supports a limited set of operations for evaluating
conditions based on state values. It does NOT support arbitrary code
execution for security reasons.
"""

import ast
import operator
from typing import Any


class SafeEvaluator:
    """
    Safe expression evaluator that only allows:
    - State access (state['key'], state.get('key', default))
    - Comparisons (<, <=, >, >=, ==, !=)
    - Boolean operators (and, or, not)
    - Parentheses

    Security Note: This is a simplified evaluator. For production use
    with untrusted input, additional sandboxing should be implemented.
    """

    # Allowed operators
    _OPERATORS = {
        ast.Lt: operator.lt,
        ast.LtE: operator.le,
        ast.Gt: operator.gt,
        ast.GtE: operator.ge,
        ast.Eq: operator.eq,
        ast.NotEq: operator.ne,
        ast.And: lambda a, b: a and b,
        ast.Or: lambda a, b: a or b,
        ast.Not: operator.not_,
    }

    # Allowed functions/methods
    _ALLOWED_FUNCTIONS = {"get"}

    @classmethod
    def evaluate(cls, expr: str, state: dict[str, Any]) -> bool:
        """
        Evaluate a condition expression against state.

        Args:
            expr: Expression string (e.g., "state['x'] < 5")
            state: State dictionary

        Returns:
            Boolean result of evaluation

        Raises:
            ValueError: If expression is invalid or uses disallowed operations
        """
        try:
            tree = ast.parse(expr, mode="eval")
            return cls._eval_node(tree.body, state)
        except (SyntaxError, ValueError, KeyError, TypeError) as e:
            raise ValueError(f"Invalid expression: {expr}. Error: {e}") from e

    @classmethod
    def _eval_node(cls, node: ast.AST, state: dict[str, Any]) -> Any:
        """Recursively evaluate AST node."""
        if isinstance(node, ast.Constant):
            return node.value

        if isinstance(node, ast.Name):
            if node.id == "state":
                return state
            raise ValueError(f"Unknown name: {node.id}")

        if isinstance(node, ast.Subscript):
            value = cls._eval_node(node.value, state)
            if isinstance(node.slice, ast.Constant):
                key = node.slice.value
                return value[key]
            raise ValueError("Subscript key must be a constant")

        if isinstance(node, ast.Call):
            func = cls._eval_node(node.func, state)
            if isinstance(node.func, ast.Attribute):
                if node.func.attr in cls._ALLOWED_FUNCTIONS:
                    if node.func.attr == "get":
                        # Handle state.get('key', default)
                        if len(node.args) >= 1:
                            key = cls._eval_node(node.args[0], state)
                            default = (
                                cls._eval_node(node.args[1], state)
                                if len(node.args) > 1
                                else None
                            )
                            return func(key, default)
            raise ValueError(f"Function calls not allowed: {node.func}")

        if isinstance(node, ast.Attribute):
            value = cls._eval_node(node.value, state)
            return getattr(value, node.attr)

        if isinstance(node, ast.Compare):
            left = cls._eval_node(node.left, state)
            for op, comparator in zip(node.ops, node.comparators):
                right = cls._eval_node(comparator, state)
                op_func = cls._OPERATORS.get(type(op))
                if op_func is None:
                    raise ValueError(f"Unsupported operator: {type(op)}")
                result = op_func(left, right)
                left = right
            return result

        if isinstance(node, ast.BoolOp):
            op_func = cls._OPERATORS.get(type(node.op))
            if op_func is None:
                raise ValueError(f"Unsupported boolean operator: {type(node.op)}")
            values = [cls._eval_node(child, state) for child in node.values]
            result = values[0]
            for val in values[1:]:
                result = op_func(result, val)
            return result

        if isinstance(node, ast.UnaryOp):
            op_func = cls._OPERATORS.get(type(node.op))
            if op_func is None:
                raise ValueError(f"Unsupported unary operator: {type(node.op)}")
            operand = cls._eval_node(node.operand, state)
            return op_func(operand)

        raise ValueError(f"Unsupported AST node type: {type(node)}")


def safe_get(state: dict[str, Any], path: str, default: Any = None) -> Any:
    """
    Safely get nested value from state using dot notation.

    Args:
        state: State dictionary
        path: Dot-separated path (e.g., "user.score")
        default: Default value if path not found

    Returns:
        Value at path or default
    """
    keys = path.split(".")
    value = state
    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
            if value is None:
                return default
        else:
            return default
    return value

