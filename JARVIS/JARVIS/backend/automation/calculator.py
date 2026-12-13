"""JARVIS Calculator & Mathematical Intelligence Engine.
Safe AST-based calculation parser (no unrestricted eval).
Handles natural language mathematical queries and optional Windows Calculator entry.
"""

import ast
import re
import math
import logging
import operator
from typing import Dict, Any, Optional, Tuple, Union

logger = logging.getLogger("JARVIS.Calculator")

WORD_TO_NUMBER: Dict[str, str] = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "eleven": "11", "twelve": "12", "thirteen": "13",
    "fourteen": "14", "fifteen": "15", "sixteen": "16", "seventeen": "17",
    "eighteen": "18", "nineteen": "19", "twenty": "20", "thirty": "30",
    "forty": "40", "fifty": "50", "sixty": "60", "seventy": "70",
    "eighty": "80", "ninety": "90", "hundred": "100", "thousand": "1000",
}

ALLOWED_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

ALLOWED_FUNCTIONS = {
    "sqrt": math.sqrt,
    "cbrt": lambda x: math.pow(x, 1/3) if x >= 0 else -math.pow(-x, 1/3),
    "abs": abs,
    "round": round,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "factorial": math.factorial,
}

ALLOWED_CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
}


class CalculatorEngine:
    """Safe mathematical expression parser and evaluator."""

    def __init__(self):
        pass

    def text_to_math_expression(self, text: str) -> Tuple[str, str]:
        """
        Normalize natural language math queries into safe Python math expressions.
        Returns: (math_expression: str, original_query: str)
        """
        s = text.lower().strip()
        s = s.strip("?.!")

        # Strip prefixes
        for pfx in (
            "what is the result of ", "what is ", "what's ", "calculate the ",
            "calculate ", "compute ", "evaluate ", "tell me ", "solve ", "how much is "
        ):
            if s.startswith(pfx):
                s = s[len(pfx):].strip()
                break

        # Replace spelled-out word numbers (isolated words)
        words = s.split()
        replaced_words = [WORD_TO_NUMBER.get(w, w) for w in words]
        s = " ".join(replaced_words)

        # Handle square root: "square root of 144" / "sqrt of 144" / "sqrt 144"
        sqrt_match = re.search(r"(?:square\s+root\s+of|sqrt\s+of|sqrt)\s+([0-9.]+)", s)
        if sqrt_match:
            num = sqrt_match.group(1)
            return f"sqrt({num})", text

        # Handle percentage: "25% of 400" or "25 percent of 400"
        pct_match = re.search(r"([0-9.]+)\s*(?:%|percent)\s*(?:of)?\s*([0-9.]+)", s)
        if pct_match:
            pct_val = pct_match.group(1)
            base_val = pct_match.group(2)
            return f"({pct_val} / 100.0) * {base_val}", text

        # Handle power: "X to the power of Y" / "X power Y" / "X squared" / "X cubed"
        s = re.sub(r"([0-9.]+)\s+squared\b", r"\1 ** 2", s)
        s = re.sub(r"([0-9.]+)\s+cubed\b", r"\1 ** 3", s)
        s = re.sub(r"\b(?:to\s+the\s+power\s+of|power\s+of|power)\b", "**", s)
        s = s.replace("^", "**")

        # Standard binary operations
        s = re.sub(r"\b(?:into|times|multiplied\s+by|\bx\b)\b", "*", s)
        s = re.sub(r"\b(?:plus|added\s+to|add)\b", "+", s)
        s = re.sub(r"\b(?:divided\s+by|over)\b", "/", s)
        s = re.sub(r"\b(?:minus|subtracted\s+by|subtract|less)\b", "-", s)

        # Remove stray words that are not math tokens
        cleaned_tokens = []
        for token in s.split():
            if re.match(r"^[0-9.()+\-*/%**a-z]+$", token):
                cleaned_tokens.append(token)

        final_expr = " ".join(cleaned_tokens).strip()
        return final_expr, text

    def _eval_ast(self, node: ast.AST) -> Union[int, float]:
        """Recursively evaluate an AST expression using whitelisted operations only."""
        if isinstance(node, ast.Expression):
            return self._eval_ast(node.body)

        elif isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float)):
                return node.value
            raise ValueError(f"Unsupported constant type: {type(node.value)}")

        # Python < 3.8 compat
        elif hasattr(ast, "Num") and isinstance(node, ast.Num):
            return node.n

        elif isinstance(node, ast.BinOp):
            left_val = self._eval_ast(node.left)
            right_val = self._eval_ast(node.right)
            op_type = type(node.op)
            if op_type not in ALLOWED_OPERATORS:
                raise ValueError(f"Operator {op_type} not permitted.")

            if op_type in (ast.Div, ast.FloorDiv, ast.Mod) and right_val == 0:
                raise ZeroDivisionError("Division by zero")

            op_func = ALLOWED_OPERATORS[op_type]
            return op_func(left_val, right_val)

        elif isinstance(node, ast.UnaryOp):
            operand_val = self._eval_ast(node.operand)
            op_type = type(node.op)
            if op_type not in ALLOWED_OPERATORS:
                raise ValueError(f"Unary operator {op_type} not permitted.")
            op_func = ALLOWED_OPERATORS[op_type]
            return op_func(operand_val)

        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Function calls must use standard names.")
            func_name = node.func.id.lower()
            if func_name not in ALLOWED_FUNCTIONS:
                raise ValueError(f"Function '{func_name}' is not allowed.")
            args = [self._eval_ast(a) for a in node.args]
            return ALLOWED_FUNCTIONS[func_name](*args)

        elif isinstance(node, ast.Name):
            name = node.id.lower()
            if name in ALLOWED_CONSTANTS:
                return ALLOWED_CONSTANTS[name]
            raise ValueError(f"Identifier '{name}' is not allowed.")

        raise ValueError(f"AST node '{type(node).__name__}' is not permitted.")

    def calculate(self, query: str) -> Tuple[bool, str, Optional[Union[int, float]], str]:
        """
        Parse and evaluate mathematical query safely.
        Returns: (success: bool, message: str, result_value: Optional[number], spoken_response: str)
        """
        expr, orig_query = self.text_to_math_expression(query)
        if not expr:
            return (False, "Could not extract a valid mathematical expression.", None, "I couldn't find a calculation to perform.")

        logger.info("[Calculator] Evaluating expression: '%s' (from query: '%s')", expr, query)

        try:
            tree = ast.parse(expr, mode='eval')
            val = self._eval_ast(tree)

            # Clean formatting
            if isinstance(val, float) and val.is_integer():
                formatted_val = int(val)
            elif isinstance(val, float):
                formatted_val = round(val, 4)
            else:
                formatted_val = val

            spoken = f"The answer is {formatted_val}, Sir."
            message = f"The answer is {formatted_val}, Sir."

            # If Windows Calculator is running, we can optionally focus it
            self._try_update_windows_calculator(formatted_val)

            return (True, message, formatted_val, spoken)

        except ZeroDivisionError:
            logger.warning("[Calculator] Division by zero in '%s'", expr)
            return (False, "Division by zero is undefined.", None, "Division by zero is undefined, Sir.")
        except (ValueError, SyntaxError, TypeError) as e:
            logger.error("[Calculator] Failed to evaluate '%s': %s", expr, e)
            return (False, f"Invalid mathematical expression: {e}", None, "I couldn't evaluate that mathematical expression, Sir.")
        except Exception as e:
            logger.error("[Calculator] Unexpected calculation error: %s", e)
            return (False, f"Calculation error: {e}", None, "An error occurred during calculation, Sir.")

    def _try_update_windows_calculator(self, value: Union[int, float]) -> None:
        """If Windows Calculator is currently running, bring to focus and enter result."""
        try:
            from .app_launcher import get_app_launcher
            launcher = get_app_launcher()
            if launcher.is_process_running(["CalculatorApp.exe", "calc.exe", "Calculator.exe"]):
                launcher.bring_to_foreground(["CalculatorApp.exe", "calc.exe", "Calculator.exe"])
        except Exception:
            pass


_GLOBAL_CALCULATOR: Optional[CalculatorEngine] = None

def get_calculator_engine() -> CalculatorEngine:
    global _GLOBAL_CALCULATOR
    if _GLOBAL_CALCULATOR is None:
        _GLOBAL_CALCULATOR = CalculatorEngine()
    return _GLOBAL_CALCULATOR
