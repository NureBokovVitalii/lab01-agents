from agent.environment import NOT_FOUND, list_patterns_by_category, lookup_pattern


def test_existing_pattern():
    assert lookup_pattern("observer").startswith("observer [behavioral]:")


def test_name_is_normalized():
    assert lookup_pattern("  Factory_Method ").startswith("factory-method [creational]:")


def test_ukrainian_alias():
    assert lookup_pattern("Декоратор").startswith("decorator [structural]:")


def test_unknown_pattern():
    assert lookup_pattern("visitor").startswith(NOT_FOUND)


def test_list_by_category():
    assert list_patterns_by_category("behavioral") == "behavioral (поведінкові): observer, strategy"


def test_list_by_ukrainian_category():
    assert list_patterns_by_category("Породжувальні").startswith("creational (породжувальні): abstract-factory")


def test_unknown_category():
    assert list_patterns_by_category("concurrency").startswith(NOT_FOUND)
