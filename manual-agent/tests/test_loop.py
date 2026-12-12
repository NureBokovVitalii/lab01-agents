"""Тести циклу без звернень до API: рішення моделі підміняє сценарій."""

from agent.errors import ConfigError, DecisionError, LLMCallError
from agent.loop import run_agent
from agent.rule_policy import rule_decide


def scripted(decisions):
    queue = iter(decisions)

    def decide(goal, observations, step, max_steps):
        item = next(queue)
        if isinstance(item, Exception):
            raise item
        return item

    return decide


def test_lookup_then_finish():
    decide = scripted([
        {"action": "lookup_pattern", "arguments": {"name": "strategy"},
         "decision_summary": "Потрібні дані про Strategy."},
        {"action": "finish", "arguments": {"answer": "Strategy інкапсулює алгоритми."},
         "decision_summary": "Даних достатньо."},
    ])
    state = run_agent("Що таке Strategy?", decide=decide, verbose=False)
    assert state.stop_reason == "finish"
    assert state.llm_calls == 2
    assert state.actions == 1
    assert state.observations[0].startswith("strategy [behavioral]:")


def test_stops_at_max_steps():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_pattern", "arguments": {"name": "observer"}}

    state = run_agent("Зациклитися", decide=endless, max_steps=3, verbose=False)
    assert state.stop_reason == "max_steps"
    assert state.step == 3
    assert len(state.trace) == 3


def test_invalid_action_becomes_observation():
    decide = scripted([
        {"action": "rm_rf", "arguments": {}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run_agent("Тест", decide=decide, verbose=False)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert state.trace[0]["action"] == "rejected"
    assert state.stop_reason == "finish"


def test_invalid_json_becomes_observation():
    decide = scripted([DecisionError("invalid JSON from model: x"),
                       {"action": "finish", "arguments": {"answer": "ok"}}])
    state = run_agent("Тест", decide=decide, verbose=False)
    assert state.observations[0].startswith("ERROR: invalid JSON")
    assert state.stop_reason == "finish"


def test_llm_call_failures_stop_at_max_llm_calls(monkeypatch):
    monkeypatch.setattr("agent.loop.time.sleep", lambda s: None)

    def failing(goal, observations, step, max_steps):
        raise LLMCallError("429 RESOURCE_EXHAUSTED")

    state = run_agent("Тест", decide=failing, max_llm_calls=3, verbose=False)
    assert state.stop_reason == "max_llm_calls"
    assert state.llm_calls == 3
    assert state.step == 0


def test_missing_key_is_critical_stop():
    decide = scripted([ConfigError("GEMINI_API_KEY is not set")])
    state = run_agent("Тест", decide=decide, verbose=False)
    assert state.stop_reason == "config_error"
    assert state.llm_calls == 1


def test_rule_policy_uses_both_actions():
    state = run_agent("Які поведінкові патерни є і чим Observer відрізняється від Decorator?",
                      decide=rule_decide, verbose=False)
    actions = [r["action"] for r in state.trace]
    assert actions == ["list_patterns_by_category", "lookup_pattern", "lookup_pattern", "finish"]
    assert state.stop_reason == "finish"


def test_rule_policy_unknown_pattern_not_found():
    state = run_agent("Опиши патерн Visitor", decide=rule_decide, verbose=False)
    assert state.observations[0].startswith("NOT_FOUND")
    assert "немає" in state.final_answer
    assert state.step == 2
