from functools import partial

import pytest

from tools.cleanup import CleanupManager

pytestmark = pytest.mark.unit


class TestCleanupManager:
    """Проверяет жизненный цикл зарегистрированных действий очистки."""

    def test_cleanup_without_registered_actions(self) -> None:
        """Очистка пустого менеджера завершается успешно."""
        CleanupManager().cleanup()

    def test_defers_single_action_until_cleanup_and_runs_it_once(self) -> None:
        """Регистрация откладывает действие до очистки, а повторная очистка его не запускает."""
        manager = CleanupManager()
        calls: list[str] = []
        manager.register(partial(calls.append, "file"))

        assert calls == []

        manager.cleanup()
        assert calls == ["file"]

        manager.cleanup()
        assert calls == ["file"]

    def test_runs_each_registration_in_reverse_order(self) -> None:
        """Выполняет partial и замыкание в порядке LIFO, учитывая каждую регистрацию."""
        manager = CleanupManager()
        calls: list[str] = []
        repeated_action = partial(calls.append, "file-1")
        course_id = "course-1"

        def clean_course() -> None:
            """Записывает ID курса, сохранённый в замыкании."""
            calls.append(course_id)

        manager.register(repeated_action)
        manager.register(partial(calls.append, "file-2"))
        manager.register(repeated_action)
        manager.register(clean_course)

        manager.cleanup()

        assert calls == ["course-1", "file-1", "file-2", "file-1"]

    def test_accepts_new_actions_after_cleanup(self) -> None:
        """Две последовательные очистки выполняют каждая свой набор действий."""
        manager = CleanupManager()
        calls: list[str] = []
        manager.register(partial(calls.append, "first"))
        manager.cleanup()
        assert calls == ["first"]

        manager.register(partial(calls.append, "second"))
        manager.cleanup()
        assert calls == ["first", "second"]

    @pytest.mark.parametrize(
        "errors",
        [
            pytest.param((ValueError("course cleanup failed"),), id="single-error"),
            pytest.param(
                (ValueError("course cleanup failed"), RuntimeError("cover cleanup failed")),
                id="multiple-errors",
            ),
        ],
    )
    def test_attempts_remaining_actions_and_groups_errors(self, errors: tuple[Exception, ...]) -> None:
        """Продолжает очистку после сбоя, сохраняет ошибки и освобождает очередь.

        Args:
            errors: Ошибки действий в ожидаемом порядке их выполнения.
        """
        manager = CleanupManager()
        calls: list[str] = []
        expected_errors = [(type(error), str(error)) for error in errors]
        expected_calls = ["start", *(message for _, message in expected_errors), "finish"]

        def fail_cleanup(error: Exception) -> None:
            """Записывает попытку очистки и выбрасывает заданную ошибку."""
            calls.append(str(error))
            raise error

        manager.register(partial(calls.append, "finish"))
        for error in reversed(errors):
            manager.register(partial(fail_cleanup, error))
        manager.register(partial(calls.append, "start"))

        with pytest.raises(ExceptionGroup) as failure:
            manager.cleanup()

        assert calls == expected_calls
        assert [(type(error), str(error)) for error in failure.value.exceptions] == expected_errors

        manager.cleanup()
        assert calls == expected_calls

    def test_keeps_registered_actions_isolated_between_instances(self) -> None:
        """Очистка одного менеджера оставляет зарегистрированные действия второго."""
        first_manager = CleanupManager()
        second_manager = CleanupManager()
        calls: list[str] = []
        first_manager.register(partial(calls.append, "first-file"))
        second_manager.register(partial(calls.append, "second-file"))
        first_manager.register(partial(calls.append, "first-course"))

        second_manager.cleanup()
        assert calls == ["second-file"]

        first_manager.cleanup()
        assert calls == ["second-file", "first-course", "first-file"]
