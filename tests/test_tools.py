"""
Unit tests for code analysis tools.
"""

import pytest

from app.tools.code_analysis import (
    calculate_quality_score,
    count_functions,
    detect_smells_simple,
    measure_complexity_simple,
    suggest_improvements_simple,
)


class TestCountFunctions:
    """Tests for count_functions tool."""

    def test_count_single_function(self):
        """Test counting a single function."""
        code = "def hello():\n    return 'world'"
        assert count_functions(code) == 1

    def test_count_multiple_functions(self):
        """Test counting multiple functions."""
        code = """
def func1():
    pass

def func2():
    pass
"""
        assert count_functions(code) == 2

    def test_count_no_functions(self):
        """Test code with no functions."""
        code = "x = 5\ny = 10"
        assert count_functions(code) == 0

    def test_invalid_syntax(self):
        """Test handling invalid syntax."""
        code = "def invalid("
        assert count_functions(code) == 0


class TestMeasureComplexity:
    """Tests for measure_complexity_simple tool."""

    def test_simple_function(self):
        """Test complexity of a simple function."""
        code = "def simple():\n    return 1"
        result = measure_complexity_simple(code)
        assert "complexity" in result
        assert "complexity_level" in result
        assert result["complexity_level"] in ["low", "medium", "high"]

    def test_complex_function(self):
        """Test complexity of a function with branching."""
        code = """
def complex_func(x):
    if x > 0:
        if x > 10:
            if x > 20:
                return x
            return x * 2
        return x * 3
    return 0
"""
        result = measure_complexity_simple(code)
        assert result["complexity"] > 0
        assert result["branch_count"] >= 3

    def test_invalid_syntax(self):
        """Test handling invalid syntax."""
        code = "def invalid("
        result = measure_complexity_simple(code)
        assert result["complexity"] == 0
        assert result["complexity_level"] == "low"


class TestDetectSmells:
    """Tests for detect_smells_simple tool."""

    def test_long_function(self):
        """Test detection of long functions."""
        # Create a function with many lines
        lines = ["def long_func():"] + [f"    x = {i}" for i in range(70)]
        code = "\n".join(lines)
        issues = detect_smells_simple(code, "long_func", 70)
        assert len(issues) > 0
        assert any(i["type"] == "long_function" for i in issues)

    def test_print_statement(self):
        """Test detection of print statements."""
        code = "def func():\n    print('debug')\n    return True"
        issues = detect_smells_simple(code, "func", 3)
        assert len(issues) > 0
        assert any(i["type"] == "print_statement" for i in issues)

    def test_todo_comment(self):
        """Test detection of TODO comments."""
        code = "def func():\n    # TODO: fix this\n    return True"
        issues = detect_smells_simple(code, "func", 3)
        assert len(issues) > 0
        assert any(i["type"] == "todo_comment" for i in issues)

    def test_deep_nesting(self):
        """Test detection of deep nesting."""
        code = """
def nested():
    if True:
        if True:
            if True:
                if True:
                    return 1
"""
        issues = detect_smells_simple(code, "nested", 7)
        assert len(issues) > 0
        assert any(i["type"] == "deep_nesting" for i in issues)

    def test_too_many_parameters(self):
        """Test detection of too many parameters."""
        code = "def func(a, b, c, d, e, f, g):\n    return a + b"
        issues = detect_smells_simple(code, "func", 2)
        assert len(issues) > 0
        assert any(i["type"] == "too_many_parameters" for i in issues)


class TestSuggestImprovements:
    """Tests for suggest_improvements_simple tool."""

    def test_suggestions_for_long_function(self):
        """Test suggestions for long function."""
        issues = [{"type": "long_function", "severity": "high"}]
        suggestions = suggest_improvements_simple(issues, "my_func")
        assert len(suggestions) > 0
        assert "Split function" in suggestions[0]

    def test_suggestions_for_print(self):
        """Test suggestions for print statements."""
        issues = [{"type": "print_statement", "severity": "medium"}]
        suggestions = suggest_improvements_simple(issues, "my_func")
        assert len(suggestions) > 0
        assert "print" in suggestions[0].lower()


class TestCalculateQualityScore:
    """Tests for calculate_quality_score tool."""

    def test_simple_quality_calculation(self):
        """Test quality score calculation."""
        functions = [{"name": "func1"}]
        complexity_scores = {"func1": {"complexity": 20}}
        issues = {}

        result = calculate_quality_score(functions, complexity_scores, issues)
        assert "quality_score" in result
        assert 0 <= result["quality_score"] <= 100

    def test_quality_with_issues(self):
        """Test quality score with issues."""
        functions = [{"name": "func1"}]
        complexity_scores = {"func1": {"complexity": 50}}
        issues = {"func1": [{"type": "print_statement", "severity": "high"}]}

        result = calculate_quality_score(functions, complexity_scores, issues)
        assert result["quality_score"] < 100

    def test_no_functions(self):
        """Test quality score with no functions."""
        result = calculate_quality_score([], {}, {})
        assert result["quality_score"] == 0

