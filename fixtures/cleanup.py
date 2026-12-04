from collections.abc import Iterator

import pytest

from tools.cleanup import CleanupManager


@pytest.fixture(scope="function")
def cleanup_manager() -> Iterator[CleanupManager]:
    """Предоставляет общий менеджер очистки для одного теста.

    При завершении теста запускает действия в обратном порядке регистрации,
    в том числе если одна из зависимых фикстур завершилась с ошибкой.

    Yields:
        Менеджер для регистрации действий очистки.

    Raises:
        ExceptionGroup: Если одно или несколько действий очистки завершились ошибкой.
    """
    manager = CleanupManager()
    yield manager
    manager.cleanup()
