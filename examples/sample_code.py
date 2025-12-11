"""
Sample Python code for testing the Code Review workflow.

This file contains multiple functions with various code quality issues
to exercise the code review heuristics.
"""


def simple_function():
    """A simple, clean function."""
    return 42


def function_with_print():
    """Function with print statement (code smell)."""
    print("Debug: Starting function")
    result = 10 + 20
    print(f"Result: {result}")
    return result


def function_with_todo():
    """Function with TODO comment."""
    # TODO: Implement proper error handling
    x = 5
    return x * 2


def long_function():
    """A function that is too long (code smell)."""
    # This function has many lines to trigger the long_function detection
    step1 = 1
    step2 = 2
    step3 = 3
    step4 = 4
    step5 = 5
    step6 = 6
    step7 = 7
    step8 = 8
    step9 = 9
    step10 = 10
    step11 = 11
    step12 = 12
    step13 = 13
    step14 = 14
    step15 = 15
    step16 = 16
    step17 = 17
    step18 = 18
    step19 = 19
    step20 = 20
    step21 = 21
    step22 = 22
    step23 = 23
    step24 = 24
    step25 = 25
    step26 = 26
    step27 = 27
    step28 = 28
    step29 = 29
    step30 = 30
    step31 = 31
    step32 = 32
    step33 = 33
    step34 = 34
    step35 = 35
    step36 = 36
    step37 = 37
    step38 = 38
    step39 = 39
    step40 = 40
    step41 = 41
    step42 = 42
    step43 = 43
    step44 = 44
    step45 = 45
    step46 = 46
    step47 = 47
    step48 = 48
    step49 = 49
    step50 = 50
    step51 = 51
    step52 = 52
    step53 = 53
    step54 = 54
    step55 = 55
    step56 = 56
    step57 = 57
    step58 = 58
    step59 = 59
    step60 = 60
    step61 = 61
    return step1 + step61


def deeply_nested_function(x):
    """Function with deep nesting (code smell)."""
    if x > 0:
        if x > 10:
            if x > 20:
                if x > 30:
                    if x > 40:
                        return x
                    return x * 2
                return x * 3
            return x * 4
        return x * 5
    return 0


def function_with_many_parameters(a, b, c, d, e, f, g, h):
    """Function with too many parameters (code smell)."""
    return a + b + c + d + e + f + g + h


def complex_function(x, y):
    """Function with high complexity."""
    result = 0
    if x > 0:
        if y > 0:
            for i in range(x):
                if i % 2 == 0:
                    for j in range(y):
                        if j % 3 == 0:
                            result += i * j
                        else:
                            result += i
                else:
                    result += i
        else:
            result = x * y
    else:
        if y < 0:
            result = x - y
        else:
            result = x + y
    return result

