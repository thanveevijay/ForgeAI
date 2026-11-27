"""Simple safe calculator used by the ForgeAI factory.

Supports basic arithmetic (+, -, *, /, **), parentheses, and a few math functions.
The implementation is deliberately restrictive to avoid code‑injection.
"""

import math
from typing import Any, Dict


class Calculator:
    """Evaluate a mathematical expression safely.

    Only a whitelist of characters and functions is allowed.
    """

    _SAFE_GLOBALS: Dict[str, Any] = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "pow": pow,
        "sqrt": math.sqrt,
        "log": math.log,
        "exp": math.exp,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "pi": math.pi,
        "e": math.e,
    }

    @classmethod
    def evaluate(cls, expr: str) -> float:
        """Safely evaluate *expr*.

        Raises
        ------
        ValueError
            If the expression contains disallowed characters.
        """
        allowed = "0123456789.+-*/()%^ " + "".join(cls._SAFE_GLOBALS.keys())
        if any(ch not in allowed for ch in expr):
            raise ValueError("Unsafe characters in expression")
        return eval(expr, {"__builtins__": {}}, cls._SAFE_GLOBALS)  # noqa: S307
