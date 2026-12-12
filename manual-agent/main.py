import argparse
import json
import time
from pathlib import Path

from agent.loop import MAX_LLM_CALLS, MAX_STEPS, run_agent


def save_trace(state, decider: str) -> Path:
    Path("traces").mkdir(exist_ok=True)
    path = Path("traces") / f"trace_{time.strftime('%Y%m%d_%H%M%S')}_{decider}.json"
    payload = {
        "goal": state.goal,
        "decider": decider,
        "stop_reason": state.stop_reason,
        "steps": state.step,
        "llm_calls": state.llm_calls,
        "actions": state.actions,
        "final_answer": state.final_answer,
        "trace": state.trace,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Мінімальний AI-агент (ЛР 1): патерни GoF")
    parser.add_argument("goal", help="мета агента в лапках")
    parser.add_argument("--mode", choices=["agent", "oneshot"], default="agent")
    parser.add_argument("--decider", choices=["gemini", "rules"], default="gemini",
                        help="gemini – LLM-політика (потрібен GEMINI_API_KEY); "
                             "rules – детермінована політика без LLM для офлайн-демонстрації циклу")
    parser.add_argument("--max-steps", type=int, default=MAX_STEPS)
    parser.add_argument("--max-llm-calls", type=int, default=MAX_LLM_CALLS)
    args = parser.parse_args()

    started = time.perf_counter()
    if args.mode == "oneshot":
        from baseline import one_shot_answer

        print(one_shot_answer(args.goal))
        print(f"\n[one-shot] LLM calls: 1, time: {time.perf_counter() - started:.2f} s")
        return

    if args.decider == "rules":
        from agent.rule_policy import rule_decide as decide
    else:
        from agent.reasoning import get_decision as decide

    state = run_agent(args.goal, decide=decide, max_steps=args.max_steps,
                      max_llm_calls=args.max_llm_calls)
    calls_label = "LLM calls" if args.decider == "gemini" else "policy calls (no LLM)"
    print("\nFINAL ANSWER:\n" + (state.final_answer or ""))
    print(f"\n[agent:{args.decider}] steps: {state.step}, {calls_label}: {state.llm_calls}, "
          f"actions: {state.actions}, stop: {state.stop_reason}, "
          f"time: {time.perf_counter() - started:.2f} s")
    print(f"trace saved: {save_trace(state, args.decider).as_posix()}")


if __name__ == "__main__":
    main()
