"""Середовище агента: перевірені відомості про патерни проєктування GoF.

Детермінований код без LLM: на однаковий вхід функції завжди повертають
однаковий результат.

Джерела фактів (призначення, категорія й альтернативні назви кожного патерна):
1. Gamma E., Helm R., Johnson R., Vlissides J. Design Patterns: Elements of
   Reusable Object-Oriented Software. Reading, MA: Addison-Wesley, 1994.
   Розділи 3 (Creational Patterns), 4 (Structural Patterns), 5 (Behavioral
   Patterns): підрозділи Intent і Also Known As кожного патерна.
2. Freeman E., Robson E. Head First Design Patterns. 2nd ed. Sebastopol:
   O'Reilly Media, 2020 (визначення патернів наприкінці розділів).

Описи подано власними словами українською мовою; класифікація на три
категорії (породжувальні, структурні, поведінкові) відповідає таблиці 1.1
книги [1].
"""

# Категорії GoF: ідентифікатор -> українська назва
CATEGORIES: dict[str, str] = {
    "creational": "породжувальні",
    "structural": "структурні",
    "behavioral": "поведінкові",
}

# Ідентифікатор патерна -> (категорія, опис із 1-3 речень)
PATTERNS: dict[str, tuple[str, str]] = {
    "singleton": (
        "creational",
        "Singleton (Одинак): гарантує, що клас має лише один екземпляр, і надає "
        "глобальну точку доступу до нього.",
    ),
    "factory-method": (
        "creational",
        "Factory Method (Фабричний метод): визначає інтерфейс створення об'єкта, "
        "але рішення про те, екземпляр якого класу створити, залишає підкласам. "
        "Інша назва в GoF — Virtual Constructor.",
    ),
    "abstract-factory": (
        "creational",
        "Abstract Factory (Абстрактна фабрика): надає інтерфейс для створення "
        "сімейств пов'язаних або залежних об'єктів без зазначення їхніх "
        "конкретних класів. Інша назва в GoF — Kit.",
    ),
    "adapter": (
        "structural",
        "Adapter (Адаптер): перетворює інтерфейс класу на інший інтерфейс, якого "
        "очікують клієнти, і дає змогу працювати разом класам з несумісними "
        "інтерфейсами. Інша назва в GoF — Wrapper.",
    ),
    "decorator": (
        "structural",
        "Decorator (Декоратор): динамічно додає об'єкту нові обов'язки і є гнучкою "
        "альтернативою породженню підкласів для розширення функціональності. "
        "Інша назва в GoF — Wrapper.",
    ),
    "observer": (
        "behavioral",
        "Observer (Спостерігач): визначає залежність «один до багатьох» між "
        "об'єктами: коли стан одного об'єкта змінюється, усі залежні від нього "
        "об'єкти автоматично сповіщаються й оновлюються. Інші назви в GoF — "
        "Dependents, Publish-Subscribe.",
    ),
    "strategy": (
        "behavioral",
        "Strategy (Стратегія): визначає сімейство алгоритмів, інкапсулює кожен із "
        "них і робить їх взаємозамінними, тож алгоритм можна змінювати незалежно "
        "від клієнтів, які ним користуються. Інша назва в GoF — Policy.",
    ),
}

# Українські назви, якими модель або користувач можуть позначити об'єкт
ALIASES: dict[str, str] = {
    "одинак": "singleton",
    "фабричний-метод": "factory-method",
    "абстрактна-фабрика": "abstract-factory",
    "адаптер": "adapter",
    "декоратор": "decorator",
    "спостерігач": "observer",
    "стратегія": "strategy",
    "породжувальні": "creational",
    "твірні": "creational",
    "структурні": "structural",
    "поведінкові": "behavioral",
    "behavioural": "behavioral",
}

NOT_FOUND = "NOT_FOUND"


def normalize_name(name: str) -> str:
    """Зводить 'Factory Method', 'factory_method', ' Фабричний метод ' до 'factory-method'."""
    key = "-".join(name.strip().lower().replace("_", " ").replace("-", " ").split())
    return ALIASES.get(key, key)


def lookup_pattern(name: str) -> str:
    """Return verified information about one GoF design pattern.

    Use it when the user asks about a specific design pattern such as
    singleton, factory-method, abstract-factory, adapter, decorator,
    observer or strategy. Call it once per pattern.

    Args:
        name: identifier of the pattern, for example "observer" or "factory-method".

    Returns:
        "<id> [<category>]: <description>" or a line starting with NOT_FOUND.
    """
    key = normalize_name(name)
    if key not in PATTERNS:
        return f"{NOT_FOUND}: no verified information about pattern '{name}'."
    category, description = PATTERNS[key]
    return f"{key} [{category}]: {description}"


def list_patterns_by_category(category: str) -> str:
    """Return identifiers of all known GoF patterns of one category.

    Use it when the user asks which patterns belong to a category or asks
    about a whole category instead of naming patterns.

    Args:
        category: "creational", "structural" or "behavioral"
            (Ukrainian names породжувальні, структурні, поведінкові are accepted).

    Returns:
        "<category> (<українська назва>): id1, id2, ..." or a line starting
        with NOT_FOUND that lists the valid categories.
    """
    key = normalize_name(category)
    if key not in CATEGORIES:
        valid = ", ".join(CATEGORIES)
        return f"{NOT_FOUND}: unknown category '{category}'. Valid categories: {valid}."
    ids = sorted(pid for pid, (cat, _) in PATTERNS.items() if cat == key)
    return f"{key} ({CATEGORIES[key]}): {', '.join(ids)}"


def list_patterns() -> str:
    """Return identifiers of all patterns known to the environment."""
    return ", ".join(sorted(PATTERNS))
