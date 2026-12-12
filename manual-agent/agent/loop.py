"""Оркестрація: цикл Observe -> Reason -> Validate -> Act -> Update -> Evaluate."""

import time
from collections.abc import Callable

from .environment import list_patterns_by_category, lookup_pattern
from .errors import ConfigError, DecisionError, LLMCallError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# MAX_STEPS = 6: найдовша очікувана траєкторія – запит типу C (3 lookup + finish = 4 кроки);
# ще 2 кроки – запас на одне відхилене рішення і один повтор після ERROR.
# Більше значення лише збільшує витрати при зацикленні, менше (4) не залишає права на помилку.
MAX_STEPS = 6
# MAX_LLM_CALLS = 8: бюджет звернень до моделі; більший за MAX_STEPS, бо збій виклику
# (HTTP 429/503) повторюється в межах того самого кроку і не просуває цикл.
MAX_LLM_CALLS = 8

# Функцію рішень передають параметром: у тестах її замінює сценарій без LLM
DecideFn = Callable[[str, list[str], int, int], dict]


def execute_action(decision: dict, state: AgentState) -> str | None:
    """Dispatcher: перетворює перевірене рішення на виклик Python-функції."""
    action = decision["action"]
    args = decision["arguments"]
    if action == "lookup_pattern":
        state.actions += 1
        return lookup_pattern(args["name"])
    if action == "list_patterns_by_category":
        state.actions += 1
        return list_patterns_by_category(args["category"])
    if action == "finish":
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    raise DecisionError(f"no handler for action {action!r}")


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    print(f"  ACTION:      {record['action']} {record['arguments'] or ''}")
    if record.get("decision_summary"):
        print(f"  DECISION:    {record['decision_summary']}")
    if record["observation"] is not None:
        print(f"  OBSERVATION: {record['observation']}")


def _stop(state: AgentState, reason: str, message: str) -> None:
    state.finished = True
    state.stop_reason = reason
    state.final_answer = message


def run_agent(goal: str, decide: DecideFn = get_decision, max_steps: int = MAX_STEPS,
              max_llm_calls: int = MAX_LLM_CALLS, verbose: bool = True) -> AgentState:
    state = AgentState(goal=goal)

    while not state.finished:
        # EVALUATE (бюджет): ліміти перевіряють до нового виклику LLM
        if state.step >= max_steps:
            _stop(state, "max_steps",
                  f"Агент зупинився: вичерпано ліміт кроків ({max_steps}) без фінальної відповіді.")
            break
        if state.llm_calls >= max_llm_calls:
            _stop(state, "max_llm_calls",
                  f"Агент зупинився: вичерпано ліміт викликів моделі ({max_llm_calls}).")
            break

        record: dict = {"step": state.step + 1}
        decision: dict | None = None
        started = time.perf_counter()
        try:
            state.llm_calls += 1                                  # OBSERVE + REASON
            decision = decide(state.goal, state.observations, state.step + 1, max_steps)
        except LLMCallError as exc:
            # Збій виклику: рішення немає, крок не зараховується, повтор у межах MAX_LLM_CALLS
            print(f"\nLLM CALL FAILED ({state.llm_calls}/{max_llm_calls}): {exc}")
            time.sleep(2)
            continue
        except ConfigError as exc:
            # Критична помилка: без ключа подальші кроки безглузді
            _stop(state, "config_error", f"Агент зупинився: {exc}")
            break
        except DecisionError as exc:
            decision = None
            observation = f"ERROR: {exc}"
            state.step += 1
            record.update(action="rejected", arguments=None, decision_summary="", rejected=None)
        else:
            state.step += 1
            try:
                validate_decision(decision)                      # VALIDATE
                observation = execute_action(decision, state)    # ACT
                record.update(action=decision["action"], arguments=decision["arguments"],
                              decision_summary=decision.get("decision_summary", ""))
            except DecisionError as exc:
                # Помилка стає спостереженням, і модель отримує шанс виправитися
                observation = f"ERROR: {exc}"
                record.update(action="rejected", arguments=None,
                              decision_summary="", rejected=decision)

        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)               # UPDATE STATE
        if verbose:
            print_step(record)

    return state
