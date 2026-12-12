"""Експеримент ЛР 1 однією командою: 6 запитів (A–F) × 3 системи × N повторів.

Системи: one-shot (один виклик Gemini), власний агент (manual-agent, --decider gemini),
ADK-агент (adk-agent, Runner + InMemorySessionService).

Потрібен ключ GEMINI_API_KEY у manual-agent/.env та adk-agent/.env (або в оточенні).
Без ключа скрипт нічого не імітує: повідомляє про відсутність ключа і завершується з кодом 2.

Запуск із кореня репозиторію:
    uv run --project manual-agent python scripts/run_real.py            # 1 повтор
    uv run --project manual-agent python scripts/run_real.py --repeat 3 # відтворюваність
ADK-частину скрипт запускає окремим процесом у середовищі adk-agent (uv run --project adk-agent).

Результати: results/experiment.csv (метрики), results/answers/*.md (відповіді),
manual-agent/traces/*.json (трасування власного агента), results/adk_events/*.json (події ADK).
Колонки «Правильність», «Обґрунтованість», «Галюцинація» заповнює людина за таблицею 8.2 МВ.
"""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"

QUERIES = [
    ("A", "Розкажи про патерн Singleton"),
    ("B", "Порівняй Adapter і Decorator"),
    ("C", "Порівняй Observer, Strategy і Decorator"),
    ("D", "Опиши патерн Visitor"),
    ("E", "Що таке патерн проєктування?"),
    ("F", "Які поведінкові патерни є в середовищі і чим вони відрізняються?"),  # обидві дії (просунуто)
]


def load_env(path: Path) -> None:
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


def have_key() -> bool:
    return bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))


def with_retry(call, attempts: int = 6):
    """Повтор при 429/5xx. Повертає відповідь і час лише успішного виклику."""
    from google.genai import errors

    for i in range(attempts):
        t0 = time.perf_counter()
        try:
            return call(), time.perf_counter() - t0
        except errors.APIError as exc:
            if i == attempts - 1 or exc.code not in (429, 500, 503):
                raise
            print(f"  one-shot, повтор {i + 1}: HTTP {exc.code}")
            time.sleep(15)


def save_rows(rows: list[dict]) -> None:
    with open(RESULTS / "experiment.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def run_manual(goal: str) -> dict:
    sys.path.insert(0, str(ROOT / "manual-agent"))
    os.chdir(ROOT / "manual-agent")
    from agent.loop import run_agent  # noqa: E402
    from baseline import one_shot_answer  # noqa: E402
    from main import save_trace  # noqa: E402

    one, t_one = with_retry(lambda: one_shot_answer(goal))

    t0 = time.perf_counter()
    state = run_agent(goal, verbose=False)
    t_agent = time.perf_counter() - t0
    trace = save_trace(state, "gemini")
    return {"oneshot": {"answer": one, "llm_calls": 1, "actions": 0, "seconds": round(t_one, 2)},
            "manual": {"answer": state.final_answer, "llm_calls": state.llm_calls, "actions": state.actions,
                       "seconds": round(t_agent, 2), "stop": state.stop_reason, "trace": str(trace)}}


ADK_SNIPPET = r"""
import json, sys, time
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from app.agent import root_agent
goal = sys.argv[1]
svc = InMemorySessionService()
s = svc.create_session_sync(user_id="u", app_name="app")
runner = Runner(agent=root_agent, session_service=svc, app_name="app")
t0 = time.perf_counter()
events = list(runner.run(new_message=types.Content(role="user", parts=[types.Part.from_text(text=goal)]),
                         user_id="u", session_id=s.id))
dt = time.perf_counter() - t0
calls, llm, answer, log = 0, 0, "", []
for e in events:
    parts = (e.content.parts if e.content else None) or []
    fc = [p.function_call for p in parts if getattr(p, "function_call", None)]
    fr = [p.function_response for p in parts if getattr(p, "function_response", None)]
    if e.author != "user" and not fr:
        llm += 1
    calls += len(fc)
    text = "".join(p.text for p in parts if getattr(p, "text", None) and not getattr(p, "thought", False))
    if text and e.author != "user":
        answer = text  # остання текстова подія цілком: відповідь може складатися з кількох частин
    log.append({"author": e.author,
                "function_calls": [{"name": c.name, "args": dict(c.args or {})} for c in fc],
                "function_responses": [{"name": r.name, "response": r.response} for r in fr]})
print(json.dumps({"answer": answer, "llm_calls": llm, "actions": calls, "seconds": round(dt, 2), "events": log},
                 ensure_ascii=False))
"""


def run_adk(goal: str) -> dict:
    out = subprocess.run(["uv", "run", "--project", str(ROOT / "adk-agent"), "python", "-c", ADK_SNIPPET, goal],
                         cwd=ROOT / "adk-agent", capture_output=True, text=True, encoding="utf-8", timeout=600)
    if out.returncode != 0:
        return {"answer": "", "llm_calls": None, "actions": None, "seconds": None, "error": out.stderr[-2000:]}
    return json.loads(out.stdout.strip().splitlines()[-1])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=1)
    args = ap.parse_args()
    load_env(ROOT / "manual-agent" / ".env")
    load_env(ROOT / "adk-agent" / ".env")
    if not have_key():
        print("GEMINI_API_KEY не задано: створіть manual-agent/.env і adk-agent/.env за .env.example. "
              "Експеримент не виконано, жодних даних не записано.")
        return 2
    (RESULTS / "answers").mkdir(parents=True, exist_ok=True)
    (RESULTS / "adk_events").mkdir(parents=True, exist_ok=True)
    rows = []
    for rep in range(1, args.repeat + 1):
        for qtype, goal in QUERIES:
            res = run_manual(goal)
            for attempt in range(1, 5):
                res["adk"] = run_adk(goal)
                if not res["adk"].get("error"):
                    break
                print(f"  ADK, невдала спроба {attempt}: {res['adk']['error'].strip().splitlines()[-1][:120]}")
                time.sleep(20)
            ev = res["adk"].pop("events", [])
            (RESULTS / "adk_events" / f"{qtype}_r{rep}.json").write_text(
                json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
            for system in ("oneshot", "manual", "adk"):
                d = res[system]
                (RESULTS / "answers" / f"{qtype}_{system}_r{rep}.md").write_text(d.get("answer") or "", encoding="utf-8")
                rows.append({"repeat": rep, "type": qtype, "query": goal, "system": system,
                             "llm_calls": d.get("llm_calls"), "actions": d.get("actions"), "seconds": d.get("seconds"),
                             "stop": d.get("stop", ""), "error": d.get("error", ""),
                             "correctness_0_2": "", "grounded": "", "hallucination": ""})
            save_rows(rows)
            print(f"[{rep}] {qtype}: done")
            time.sleep(35)  # пауза проти HTTP 429: 15 запитів на хвилину на безкоштовному рівні
    print(f"saved {RESULTS / 'experiment.csv'} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
