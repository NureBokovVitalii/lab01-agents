"""Компонент прийняття рішень: LLM як політика policy(state) -> action.

Робочий режим – Gemini API (google-genai, ключ GEMINI_API_KEY з .env).
Модуль імпортується без ключа і без мережі: клієнт створюється ліниво,
тому тести циклу працюють зі сценарієм замість моделі.
"""

import json
import os

from dotenv import load_dotenv

from .errors import ConfigError, DecisionError, LLMCallError

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

AGENT_INSTRUCTION = """
You are the decision component of a small educational AI agent about GoF design
patterns. You do not chat. On every call you choose exactly one action.

Available actions:
1. lookup_pattern
   Use it when verified information about one specific design pattern is needed.
   Arguments: {"name": string}   e.g. "observer", "factory-method", "strategy"
2. list_patterns_by_category
   Use it when the goal mentions a whole category (creational / structural /
   behavioral, породжувальні / структурні / поведінкові) instead of naming patterns.
   Arguments: {"category": string}   "creational" | "structural" | "behavioral"
3. finish
   Use it when the verified observations are enough to reach the goal,
   when the environment reported that the information does not exist,
   or when the goal is a general question that needs no lookup.
   Arguments: {"answer": string}   final answer in Ukrainian

Return valid JSON only:
{"action": "lookup_pattern | list_patterns_by_category | finish",
 "arguments": {...},
 "decision_summary": "one short sentence: why this action"}

Rules:
- Look up every pattern named in the goal separately, one per step.
- Use only facts from VERIFIED OBSERVATIONS when you describe specific patterns.
- If an observation starts with NOT_FOUND, say the information is missing; do not invent it.
- If an observation starts with ERROR, fix your previous decision.
- Do not repeat a lookup that is already present in the observations.
- decision_summary is one sentence; do not reveal hidden chain-of-thought.
"""

AVAILABLE_ACTIONS = "lookup_pattern, list_patterns_by_category, finish"

_client = None


def get_client():
    """Лінива ініціалізація клієнта google-genai (читає GEMINI_API_KEY з оточення)."""
    global _client
    if _client is None:
        if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
            raise ConfigError("GEMINI_API_KEY is not set: create .env from .env.example")
        from google import genai  # імпорт тут, щоб тести не залежали від SDK

        _client = genai.Client()
    return _client


def build_observation(goal: str, observations: list[str], step: int, max_steps: int) -> str:
    """OBSERVE: формує те, що бачить модель на поточному кроці."""
    known = "\n".join(f"- {item}" for item in observations) or "None yet."
    return (
        f"GOAL:\n{goal}\n\n"
        f"CURRENT STEP: {step} of {max_steps}\n\n"
        f"VERIFIED OBSERVATIONS:\n{known}\n\n"
        f"AVAILABLE ACTIONS: {AVAILABLE_ACTIONS}\n"
        "Choose the next action."
    )


def parse_decision(text: str | None) -> dict:
    """Перетворює текст відповіді моделі на словник або піднімає DecisionError."""
    try:
        decision = json.loads(text)  # type: ignore[arg-type]
    except (json.JSONDecodeError, TypeError) as exc:
        raise DecisionError(f"invalid JSON from model: {exc}") from exc
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")
    return decision


def get_decision(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    """REASON: один виклик LLM повертає одне структуроване рішення."""
    from google.genai import errors as genai_errors
    from google.genai import types

    prompt = build_observation(goal, observations, step, max_steps)
    try:
        response = get_client().models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=AGENT_INSTRUCTION,
                response_mime_type="application/json",
            ),
        )
    except genai_errors.APIError as exc:  # 429, 5xx, 404 моделі тощо
        raise LLMCallError(f"Gemini API error {getattr(exc, 'code', '')}: {exc}") from exc
    return parse_decision(response.text)
