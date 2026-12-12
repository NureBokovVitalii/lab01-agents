"""Детермінована політика без LLM для офлайн-демонстрації циклу (--decider rules).

Це НЕ модель і не імітація відповідей Gemini: політика за простими правилами
знаходить у меті назви патернів і категорій, по черзі запитує їх у середовища,
а фінальну відповідь складає дослівно зі спостережень. Вона потрібна, щоб
показати роботу циклу, валідатора, диспетчера, лімітів і трасування без ключа API.
Порівняльний експеримент виконують лише з Gemini (scripts/run_real.py).
"""

import re

from .environment import ALIASES, CATEGORIES, PATTERNS, normalize_name

_WORD = re.compile(r"[\w'’-]+", re.UNICODE)
# «патерн Visitor», «pattern Visitor»: невідома назва після слова «патерн» теж іде в lookup
_AFTER_PATTERN = re.compile(r"(?:патерн\w*|pattern)\s+([A-Za-z][\w-]*)", re.IGNORECASE)


def _mentioned(goal: str) -> list[tuple[str, str]]:
    """Повертає згадані в меті об'єкти у порядку появи: ("pattern"|"category", id)."""
    words = [w.lower() for w in _WORD.findall(goal)]
    found: list[tuple[str, str]] = []
    i = 0
    while i < len(words):
        for size in (2, 1):                      # «factory method», «абстрактна фабрика»
            chunk = normalize_name(" ".join(words[i:i + size]))
            stem = chunk.rstrip("иіуаяюо")       # грубе відкидання закінчень
            key = chunk if chunk in PATTERNS or chunk in CATEGORIES else ALIASES.get(stem, stem)
            if key in PATTERNS or key in CATEGORIES:
                kind = "pattern" if key in PATTERNS else "category"
                if (kind, key) not in found:
                    found.append((kind, key))
                i += size
                break
        else:
            i += 1
    for m in _AFTER_PATTERN.finditer(goal):
        key = normalize_name(m.group(1))
        if key not in PATTERNS and ("unknown", key) not in found:
            found.append(("unknown", key))
    return found


def rule_decide(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    """policy(state) -> action без LLM: lookup для кожного згаданого об'єкта, потім finish."""
    done = " ".join(observations)
    for kind, key in _mentioned(goal):
        if kind == "pattern" and not any(o.startswith(f"{key} [") for o in observations):
            return {"action": "lookup_pattern", "arguments": {"name": key},
                    "decision_summary": f"Rule: pattern '{key}' is mentioned but not observed yet."}
        if kind == "unknown" and f"'{key}'" not in done:
            return {"action": "lookup_pattern", "arguments": {"name": key},
                    "decision_summary": f"Rule: '{key}' is named as a pattern; check the environment."}
        if kind == "category" and f"{key} (" not in done:
            return {"action": "list_patterns_by_category", "arguments": {"category": key},
                    "decision_summary": f"Rule: category '{key}' is mentioned but not observed yet."}
    if observations and all(o.startswith("NOT_FOUND") for o in observations):
        answer = ("Перевірених даних про запитаний патерн у середовищі немає (NOT_FOUND), "
                  "тому опис не наводиться.")
    elif not observations:
        answer = ("Перевірених даних для цього запиту в середовищі немає: "
                  "у меті не названо жодного відомого патерна чи категорії.")
    else:
        answer = "Перевірені спостереження:\n" + "\n".join(f"- {o}" for o in observations)
    return {"action": "finish", "arguments": {"answer": answer},
            "decision_summary": "Rule: every mentioned object has been observed."}
