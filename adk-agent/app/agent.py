# ruff: noqa
"""ADK-агент ЛР 1: патерни проєктування GoF з власними інструментами.

Той самий environment.py, що й у manual-agent: різниця між агентами лише в
способі керування циклом (власний код проти Google ADK).
"""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from .environment import list_patterns_by_category, lookup_pattern

load_dotenv()  # ключ і GEMINI_MODEL з .env потрібні й поза сервером (тести, Runner)
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

INSTRUCTION = """
ROLE: навчальний агент із патернів проєктування GoF для студентів-програмістів.

PURPOSE: відповідати на питання про конкретні патерни GoF і їхні категорії лише на
основі перевірених даних, які повертають інструменти lookup_pattern і
list_patterns_by_category.

LANGUAGE: українська, якщо користувач не попросив іншу мову; назви патернів
подавати англійською з українським відповідником (Observer – Спостерігач).

BEHAVIOR RULES:
1. Перед відповіддю про конкретний патерн виклич lookup_pattern для кожного
   згаданого патерна окремо, по одному виклику на патерн.
2. Якщо користувач питає про категорію (породжувальні, структурні, поведінкові),
   спершу виклич list_patterns_by_category, а потім lookup_pattern для патернів,
   про які треба розповісти.
3. Якщо результат починається з NOT_FOUND, прямо скажи, що перевірених даних немає,
   і не добудовуй відповідь із власних знань.
4. У відповіді про конкретні патерни використовуй лише факти з результатів
   інструментів; порівняння будуй за призначенням і категорією з цих результатів.
5. На загальні питання (що таке патерн проєктування взагалі, навіщо патерни)
   відповідай коротко без інструментів.
6. Не викликай інструмент повторно з тим самим аргументом.
7. Не пиши код реалізації патерна, якщо користувач прямо не попросив.

LIMITATIONS: не виконуй дій, для яких немає інструментів; не вигадуй джерел,
книжок і сторінок; не відповідай про патерни поза середовищем як про перевірені.
"""

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml
    name="adk_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=INSTRUCTION,
    tools=[lookup_pattern, list_patterns_by_category],
)

app = App(
    root_agent=root_agent,
    name="app",  # має збігатися з назвою каталогу агента
)
