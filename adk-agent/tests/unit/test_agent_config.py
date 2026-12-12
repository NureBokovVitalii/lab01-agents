"""Модульні тести ADK-агента без звернень до моделі."""

from app.agent import INSTRUCTION, app, root_agent
from app.environment import NOT_FOUND, list_patterns_by_category, lookup_pattern


def test_tools_registered():
    names = {getattr(t, "__name__", getattr(t, "name", "")) for t in root_agent.tools}
    assert names == {"lookup_pattern", "list_patterns_by_category"}


def test_instruction_sections():
    for section in (
        "ROLE:",
        "PURPOSE:",
        "LANGUAGE:",
        "BEHAVIOR RULES:",
        "LIMITATIONS:",
    ):
        assert section in INSTRUCTION
    rules = [ln for ln in INSTRUCTION.splitlines() if ln[:2].rstrip(".").isdigit()]
    assert len(rules) >= 5


def test_app_name_matches_directory():
    assert app.name == "app"


def test_tool_docstrings_describe_usage():
    assert "Use it when" in (lookup_pattern.__doc__ or "")
    assert "Use it when" in (list_patterns_by_category.__doc__ or "")


def test_tools_are_deterministic():
    assert lookup_pattern("Observer") == lookup_pattern(" observer ")
    assert lookup_pattern("visitor").startswith(NOT_FOUND)
    assert (
        list_patterns_by_category("structural")
        == "structural (структурні): adapter, decorator"
    )
