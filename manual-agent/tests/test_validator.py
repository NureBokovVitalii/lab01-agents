import pytest

from agent.errors import DecisionError
from agent.reasoning import parse_decision
from agent.validator import validate_decision


def test_valid_lookup():
    validate_decision({"action": "lookup_pattern", "arguments": {"name": "observer"}})


def test_valid_list():
    validate_decision({"action": "list_patterns_by_category", "arguments": {"category": "structural"}})


@pytest.mark.parametrize("decision", [
    {"action": "delete_files", "arguments": {}},                        # дії немає у whitelist
    {"action": "lookup_pattern", "arguments": {}},                      # бракує аргументу
    {"action": "lookup_pattern", "arguments": {"name": 42}},            # хибний тип
    {"action": "lookup_pattern", "arguments": {"name": "  "}},          # порожній рядок
    {"action": "lookup_pattern", "arguments": {"name": "x", "y": "z"}},  # зайвий аргумент
    {"action": "finish"},                                               # немає arguments
    ["finish"],                                                         # не об'єкт
])
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)


def test_parse_invalid_json():
    with pytest.raises(DecisionError):
        parse_decision("Мабуть, варто пошукати Observer...")
