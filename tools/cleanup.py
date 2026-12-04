from collections.abc import Callable


class CleanupManager:
    """Хранит действия очистки теста и выполняет их в обратном порядке."""

    def __init__(self) -> None:
        """Создаёт менеджер с пустым списком действий."""
        self._actions: list[Callable[[], None]] = []

    def register(self, action: Callable[[], None]) -> None:
        """Добавляет действие для последующей очистки.

        Args:
            action: Функция без аргументов, выполняющая одно действие очистки.
        """
        self._actions.append(action)

    def cleanup(self) -> None:
        """Выполняет действия в обратном порядке регистрации.

        Перед вызовом каждое действие извлекается из списка. При ошибке
        отдельного действия очистка продолжает выполнение остальных.

        Raises:
            ExceptionGroup: Если одно или несколько действий завершились ошибкой.
        """
        exceptions = []

        while self._actions:
            action = self._actions.pop()

            try:
                action()

            except Exception as error:
                exceptions.append(error)

        if exceptions:
            raise ExceptionGroup("Failed to clean up test entities", exceptions)
