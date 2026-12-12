# lab01-agents

ЛР 1 «Побудова AI-агента: власний цикл Observe, Reason, Act, Evaluate і реалізація на Google ADK»,
варіант 1 – «Патерни проєктування GoF» (дії `lookup_pattern`, `list_patterns_by_category`).

| Каталог | Що це |
|---|---|
| `manual-agent/` | власний агент без фреймворку: стан, контракт рішення JSON, валідатор, диспетчер, цикл з MAX_STEPS і MAX_LLM_CALLS, трасування `traces/*.json`, тести без API |
| `adk-agent/` | той самий агент на Google ADK 2.x (створено `agents-cli create adk-agent --prototype --yes`), спільний `app/environment.py` |
| `scripts/run_real.py`, `scripts/run_real.cmd` | експеримент «one-shot / власний агент / ADK-агент» на 6 типах запитів (A–F) однією командою (потрібен ключ Gemini) |
| `AGENT-CARD.md` | паспорт агента |

## Запуск

```bash
cd manual-agent
cp .env.example .env            # вписати GEMINI_API_KEY (значення не комітити)
uv run pytest -q                # тести без звернень до API
uv run python main.py "Порівняй Observer, Strategy і Decorator"            # LLM-політика Gemini
uv run python main.py "Порівняй Observer, Strategy і Decorator" --mode oneshot
uv run python main.py "Порівняй Observer, Strategy і Decorator" --decider rules  # детермінована політика без LLM

cd ../adk-agent
agents-cli lint
uv run pytest tests/unit
agents-cli playground            # http://localhost:8080
agents-cli run "Порівняй Observer, Strategy і Decorator"
```

Режим `--decider rules` – не модель: це правило «lookup для кожного згаданого патерна, потім finish»
для офлайн-демонстрації циклу, валідатора, лімітів і трасування.
