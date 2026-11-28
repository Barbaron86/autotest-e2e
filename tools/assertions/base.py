from collections.abc import Sized
from typing import Any

import allure


@allure.step("Check response status equals {expected}")
def assert_status_code(actual: int, expected: int) -> None:
    """Проверяет HTTP-статус и сообщает ожидаемое и фактическое значения."""
    assert actual == expected, f"Incorrect status code. Expected {expected}, got {actual}."


def assert_equal(actual: Any, expected: Any, name: str) -> None:
    """Проверяет равенство и показывает безопасные значения при расхождении.

    Args:
        actual: Фактическое значение без учётных данных.
        expected: Ожидаемое значение без учётных данных.
        name: Название поля для Allure.

    Raises:
        AssertionError: Если значения различаются. Для байтов выводит только размер.
    """
    with allure.step(f"Check {name}"):
        if actual == expected:
            return

        actual_display = f"{len(actual)} bytes" if isinstance(actual, bytes) else repr(actual)
        expected_display = f"{len(expected)} bytes" if isinstance(expected, bytes) else repr(expected)
        raise AssertionError(f"Incorrect value for {name}. Expected {expected_display}, got {actual_display}.")


def assert_is_true(actual: Any, name: str) -> None:
    """Проверяет истинность условия и указывает его безопасное имя при ошибке."""
    with allure.step("Check condition"):
        assert actual, f"Condition failed for {name}."


def assert_lens(actual: Sized, expected: Sized, name: str) -> None:
    """Проверяет равенство длин двух коллекций."""
    with allure.step("Check collection length"):
        assert len(actual) == len(expected), (
            f"Incorrect length for {name}. Expected {len(expected)}, got {len(actual)}."
        )
