"""Guardrail: модель пропонує, програма вирішує."""

from .errors import DecisionError

# Білий список дій і обов'язкових аргументів (action space)
ALLOWED_ACTIONS: dict[str, set[str]] = {
    "lookup_pattern": {"name"},
    "list_patterns_by_category": {"category"},
    "finish": {"answer"},
}

MAX_ARGUMENT_CHARS = 4000   # захист від надмірно довгих аргументів


def validate_decision(decision: dict) -> None:
    """Перевіряє рішення моделі до виконання; у разі порушення піднімає DecisionError."""
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")

    action = decision.get("action")
    if action not in ALLOWED_ACTIONS:
        raise DecisionError(f"unknown action: {action!r}")

    arguments = decision.get("arguments")
    if not isinstance(arguments, dict):
        raise DecisionError("arguments must be a JSON object")

    required = ALLOWED_ACTIONS[action]
    missing = required - arguments.keys()
    if missing:
        raise DecisionError(f"missing arguments for {action}: {sorted(missing)}")
    extra = arguments.keys() - required
    if extra:
        raise DecisionError(f"unexpected arguments for {action}: {sorted(extra)}")

    for key in required:
        value = arguments[key]
        if not isinstance(value, str) or not value.strip():
            raise DecisionError(f"argument {key!r} must be a non-empty string")
        if len(value) > MAX_ARGUMENT_CHARS:
            raise DecisionError(f"argument {key!r} is longer than {MAX_ARGUMENT_CHARS} characters")
